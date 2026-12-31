"""Sign-in with a username or email and password, and administrators' emailed code."""
import secrets
from datetime import timedelta

from fastapi import APIRouter, Depends, HTTPException, Request, Response
from pydantic import BaseModel, Field
from sqlalchemy import func, select
from sqlalchemy.orm import Session

from ... import models as m
from ...core.config import get_settings
from ...core.db import get_db
from ...core.messaging import try_send
from ...core.security import audit, check_password, client_ip, digest, make_token, read_token
from .codes import issue, six_digits
from .lockout import is_locked, record_failure
from .sessions import _school, start_session

router = APIRouter(prefix="/auth", tags=["sign-in"])


WRONG = "Wrong username, email or password, or the account is temporarily locked."


class Login(BaseModel):
    username: str = Field(max_length=200)  # or the account's email address
    password: str = Field(max_length=200)


def _find_user(db, login) -> m.User | None:
    """The account with this username, or else the only one with this email address.

    Families can share an address, so one that fits several accounts finds none: they use their usernames.
    Active accounts come first, so registering with someone else's address can't stop them signing in.
    """
    U, who = m.User, login.strip().lower()
    user = db.scalar(select(U).where(U.username == who).with_for_update())
    if user or "@" not in who:
        return user
    found = db.execute(select(U.id, U.status).where(func.lower(U.email) == who)).all()
    ids = [i for i, status in found if status == "active"] or [i for i, _ in found]
    return db.scalar(select(U).where(U.id == ids[0]).with_for_update()) if len(ids) == 1 else None


@router.post("/login")
def login(body: Login, request: Request, response: Response, db: Session = Depends(get_db)):
    ip = client_ip(request)
    user = _find_user(db, body.username)
    ok = check_password(user.password_hash if user else None, body.password)
    if user is None:
        audit(db, None, "sign-in failed", ip, changes={"username": body.username[:60]})
        db.commit()
        raise HTTPException(401, WRONG)
    if is_locked(user):
        raise HTTPException(401, WRONG)
    if not ok:
        record_failure(db, user, ip)
        raise HTTPException(401, WRONG)
    if user.status == "pending":
        raise HTTPException(403, "The school hasn't activated this account yet.")
    school = _school(db, user)
    if user.status != "active" or (school and not school.is_active):
        raise HTTPException(403, "This account isn't active. Contact the school.")
    if needs_code(user):
        return send_login_code(db, user)
    return start_session(db, user, request, response)


CODE_TRIES, CODE_MINUTES, RESEND_SECONDS = 3, 10, 60
START_AGAIN = "Please sign in again with your username and password."


def needs_code(user) -> bool:
    """Without an address or an email service no code could arrive, so the password is enough then."""
    cfg = get_settings()
    return bool(user.role in ("super_admin", "school_admin") and cfg.admin_login_codes
                and cfg.channels["email"] and user.email)


def _login_code(db, user) -> m.OneTimeCode | None:
    C = m.OneTimeCode
    return db.scalar(select(C).where(C.user_id == user.id, C.purpose == "login", C.used_at.is_(None),
                                     C.expires_at > m.now()).order_by(C.id.desc()).limit(1))


def send_login_code(db, user) -> dict:
    """Email a code, at most once a minute. A new code keeps the wrong tries already made."""
    old = _login_code(db, user)
    age = (m.now() - old.created_at).total_seconds() if old else RESEND_SECONDS
    if age < RESEND_SECONDS and old.target == user.email:
        wait = int(RESEND_SECONDS - age) + 1
    else:
        code, tries = six_digits(), old.attempts if old else 0
        row = issue(db, "login", digest(code), CODE_MINUTES, user, user.email, hourly=10)
        row.attempts = tries
        db.commit()  # don't hold the account locked while the email service answers
        if try_send("email", user.email, "Your EduSphere sign-in code",
                    f"Hello {user.full_name},\n\n{code} is your sign-in code. It works for {CODE_MINUTES} minutes.\n\n"
                    "If you didn't try to sign in, someone knows your password. Change it now."):
            row.created_at = m.now() - timedelta(seconds=RESEND_SECONDS)  # nothing arrived, so allow another try now
            db.commit()
            raise HTTPException(502, "We couldn't email your sign-in code. Try again shortly.")
        wait = RESEND_SECONDS
    name, _, domain = user.email.partition("@")
    # Tied to the current password, so changing it cancels a half-finished sign-in.
    token = make_token("login-code", 30, uid=user.id, pw=digest(user.password_hash))
    return {"step": "code", "token": token, "email": f"{name[:2]}***@{domain}", "wait": wait}


def _half_signed_in(db, token) -> m.User:
    claims = read_token(token, "login-code")
    user = db.scalar(select(m.User).where(m.User.id == claims["uid"]).with_for_update()) if claims else None
    school = _school(db, user) if user else None
    if (user is None or user.status != "active" or (school and not school.is_active) or is_locked(user)
            or not secrets.compare_digest(claims["pw"], digest(user.password_hash or ""))):
        raise HTTPException(401, START_AGAIN)
    return user


class LoginToken(BaseModel):
    token: str = Field(max_length=1000)


class LoginCode(LoginToken):
    code: str = Field(max_length=12)


@router.post("/login/resend")
def resend_login_code(body: LoginToken, db: Session = Depends(get_db)):
    return send_login_code(db, _half_signed_in(db, body.token))


@router.post("/login/verify")
def verify_login_code(body: LoginCode, request: Request, response: Response, db: Session = Depends(get_db)):
    user = _half_signed_in(db, body.token)
    row = _login_code(db, user)
    if row is None or row.target != user.email:
        raise HTTPException(400, "That code has expired. Ask for a new one.")
    if not secrets.compare_digest(row.secret, digest(body.code.strip())):
        row.attempts += 1
        left = CODE_TRIES - row.attempts
        if left <= 0:
            row.used_at = m.now()
            user.failed_attempts = max(user.failed_attempts, CODE_TRIES)
            user.locked_until = m.now() + timedelta(minutes=60)
        audit(db, user, "sign-in code failed", client_ip(request))
        db.commit()
        if left <= 0:
            raise HTTPException(429, "Wrong code 3 times. Wait 60 minutes, then sign in again.")
        raise HTTPException(400, f"That code is wrong. You have {left} {'try' if left == 1 else 'tries'} left.")
    row.used_at = m.now()
    user.email_verified_at = user.email_verified_at or m.now()
    return start_session(db, user, request, response)
