"""Sign-in with a username and password, registration, recovery, contact checks and sessions."""
import secrets
from datetime import timedelta
from typing import Literal

from fastapi import APIRouter, BackgroundTasks, Depends, HTTPException, Request, Response
from pydantic import BaseModel, Field
from sqlalchemy import func, or_, select, update

from . import models as m
from .config import get_settings
from .db import Session, get_db
from .messaging import try_send
from .security import (COOKIE, Ctx, audit, check_password, client_ip, digest, get_ctx, hash_password, make_token,
                       read_token)

router = APIRouter(prefix="/auth", tags=["sign-in"])
WRONG = "Wrong username or password, or the account is temporarily locked."
Password = Field(min_length=10, max_length=200)


class Login(BaseModel):
    username: str = Field(max_length=200)
    password: str = Field(max_length=200)


class Register(BaseModel):
    school_code: str = Field(max_length=20)
    full_name: str = Field(min_length=2, max_length=120)
    username: str = Field(min_length=3, max_length=60, pattern=r"^[A-Za-z0-9._@-]+$")
    email: str = Field("", max_length=200)
    phone: str = Field("", max_length=20)
    password: str = Password
    role: Literal["student", "parent", "teacher"]
    class_id: int | None = None
    student_no: str = Field("", max_length=30)


class ChildCheck(BaseModel):
    school_code: str = Field(max_length=20)
    class_id: int
    student_no: str = Field(max_length=30)


class NewPassword(BaseModel):
    token: str
    password: str = Password


class Profile(BaseModel):
    full_name: str = Field(min_length=2, max_length=120)
    username: str = Field(min_length=3, max_length=60, pattern=r"^[A-Za-z0-9._@-]+$")
    email: str | None = Field(None, max_length=200, pattern=r"^[^@\s]+@[^@\s]+\.[^@\s]+$")
    phone: str | None = Field(None, max_length=20, pattern=r"^\+?[0-9 ()-]{6,20}$")
    current_password: str | None = Field(None, max_length=200)


class ChangePassword(BaseModel):
    current: str = Field(max_length=200)
    password: str = Password


# --- Failed sign-ins ------------------------------------------------------------------------------
def is_locked(user) -> bool:
    return bool(user.locked_until and user.locked_until > m.now())


def record_failure(db, user, ip, action="sign-in failed"):
    """Three misses pause the account for 30 seconds; five or more lock it for 15 minutes."""
    user.failed_attempts += 1
    if user.failed_attempts >= 3:
        user.locked_until = m.now() + (timedelta(minutes=15) if user.failed_attempts >= 5 else timedelta(seconds=30))
    audit(db, user, action, ip)
    db.commit()


# --- One-time codes -------------------------------------------------------------------------------
def issue(db, purpose, secret, minutes, user=None, target=None, hourly=5) -> m.OneTimeCode:
    C = m.OneTimeCode
    if user is not None:
        recent = db.scalar(select(func.count()).where(C.user_id == user.id, C.purpose == purpose,
                                                      C.created_at > m.now() - timedelta(hours=1)))
        if recent >= hourly:
            raise HTTPException(429, "Too many codes requested. Try again in an hour.")
        db.execute(update(C).where(C.user_id == user.id, C.purpose == purpose, C.used_at.is_(None))
                   .values(used_at=m.now()))
    row = C(user_id=user.id if user else None, purpose=purpose, secret=secret, target=target,
            expires_at=m.now() + timedelta(minutes=minutes))
    db.add(row)
    db.flush()
    return row


def six_digits() -> str:
    return f"{secrets.randbelow(10**6):06d}"


def use_code(db, user, purpose, code) -> m.OneTimeCode | None:
    C = m.OneTimeCode
    row = db.scalar(select(C).where(C.user_id == user.id, C.purpose == purpose, C.used_at.is_(None),
                                    C.expires_at > m.now()).order_by(C.id.desc()).limit(1).with_for_update())
    if row is None or row.attempts >= 5:
        return None
    row.attempts += 1
    if not secrets.compare_digest(row.secret, digest(code.strip())):
        db.commit()
        return None
    row.used_at = m.now()
    return row


# --- Sessions -------------------------------------------------------------------------------------
def start_session(db, user, request: Request, response: Response) -> dict:
    cfg = get_settings()
    now = m.now()
    session = m.LoginSession(user_id=user.id, level=1, ip=client_ip(request), last_seen_at=now,
                             device=request.headers.get("user-agent", "")[:300],
                             expires_at=now + timedelta(hours=cfg.session_hours))
    db.add(session)
    user.failed_attempts, user.locked_until, user.last_login_at = 0, None, now
    audit(db, user, "sign-in", client_ip(request))
    db.commit()
    response.set_cookie(COOKIE, make_token("session", cfg.session_hours * 60, sid=session.id), httponly=True,
                        secure=cfg.secure_cookies, samesite="lax", max_age=cfg.session_hours * 3600, path="/api")
    return {"step": "done"}


def end_sessions(db, user_id, keep=None):
    S = m.LoginSession
    db.execute(update(S).where(S.user_id == user_id, S.revoked_at.is_(None), S.id != (keep or 0))
               .values(revoked_at=m.now()))


def _school(db, user):
    return db.get(m.School, user.school_id) if user.school_id else None


# --- Sign-in --------------------------------------------------------------------------------------
@router.post("/login")
def login(body: Login, request: Request, response: Response, db: Session = Depends(get_db)):
    ip = client_ip(request)
    user = db.scalar(select(m.User).where(m.User.username == body.username.strip().lower()).with_for_update())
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


# --- Administrators' second step: a code by email ---------------------------------------------------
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
            user.locked_until = m.now() + timedelta(minutes=15)
        audit(db, user, "sign-in code failed", client_ip(request))
        db.commit()
        if left <= 0:
            raise HTTPException(429, "Wrong code 3 times. Wait 15 minutes, then sign in again.")
        raise HTTPException(400, f"That code is wrong. You have {left} {'try' if left == 1 else 'tries'} left.")
    row.used_at = m.now()
    user.email_verified_at = user.email_verified_at or m.now()
    return start_session(db, user, request, response)


# --- Registration and recovery --------------------------------------------------------------------
CHILD_TRIES = 10  # wrong grade and student ID pairs from one address in an hour


def _school_by_code(db, code) -> m.School:
    school = db.scalar(select(m.School).where(func.lower(m.School.code) == code.strip().lower(), m.School.is_active))
    if school is None:
        raise HTTPException(422, "No school uses that code.")
    return school


def _find_child(db, school, class_id, student_no, ip) -> m.Student:
    """The active student with this ID in this grade. The answer never says which part was wrong, or who it is."""
    L, wrong = m.AuditLog, "child check failed"
    if db.scalar(select(func.count()).where(L.action == wrong, L.ip == ip,
                                            L.created_at > m.now() - timedelta(hours=1))) >= CHILD_TRIES:
        raise HTTPException(429, "Too many wrong tries. Wait an hour, or ask the school office for help.")
    found = db.scalar(select(m.Student).join(m.Section, m.Section.id == m.Student.section_id).where(
        m.Student.school_id == school.id, m.Student.status == "active", m.Section.class_id == class_id,
        func.lower(m.Student.admission_no) == student_no.strip().lower()))
    if found is None:
        audit(db, None, wrong, ip, school_id=school.id)
        db.commit()
        raise HTTPException(422, "That grade and student ID don't match. Check your child's ID card or ask the school office.")
    return found


@router.get("/school")
def school_to_join(code: str, db: Session = Depends(get_db)):
    """The school a code belongs to, and its grades, for the registration form."""
    school, C = _school_by_code(db, code), m.SchoolClass
    rows = db.execute(select(C.id, C.name, m.Branch.name).outerjoin(m.Branch, m.Branch.id == C.branch_id)
                      .where(C.school_id == school.id).order_by(C.level, C.name, C.id)).all()
    names = [name for _, name, _ in rows]
    return {"name": school.name, "grades": [
        {"id": i, "name": f"{name}, {branch}" if branch and names.count(name) > 1 else name} for i, name, branch in rows]}


@router.post("/register/child", status_code=204)
def check_child(body: ChildCheck, request: Request, db: Session = Depends(get_db)):
    """Tell a parent early that the grade and student ID match, before they fill in the rest."""
    _find_child(db, _school_by_code(db, body.school_code), body.class_id, body.student_no, client_ip(request))


@router.post("/register", status_code=201)
def register(body: Register, request: Request, db: Session = Depends(get_db)):
    school, student = _school_by_code(db, body.school_code), None
    if body.role == "parent":
        if body.class_id is None or not body.student_no.strip():
            raise HTTPException(422, "Choose your child's grade and enter their student ID.")
        student = _find_child(db, school, body.class_id, body.student_no, client_ip(request))
    username = body.username.strip().lower()
    if db.scalar(select(m.User.id).where(m.User.username == username)):
        raise HTTPException(409, "That username is taken.")
    user = m.User(school_id=school.id, username=username, full_name=body.full_name.strip(), role=body.role,
                  email=body.email.strip().lower() or None, phone=body.phone.strip() or None, status="pending",
                  password_hash=hash_password(body.password))
    db.add(user)
    db.flush()
    if student:
        db.add(m.ChildClaim(school_id=school.id, user_id=user.id, student_id=student.id))
    audit(db, user, "register", client_ip(request))
    db.commit()
    return {"message": "Registered. The school will check your details and activate the account."}


def reset_link(db, user, minutes) -> str:
    token = secrets.token_urlsafe(32)
    issue(db, "reset", digest(token), minutes, user)
    return f"{get_settings().site_url}/reset#{token}"


class Forgot(BaseModel):
    login: str = Field(max_length=200)


@router.post("/forgot")
def forgot(body: Forgot, request: Request, tasks: BackgroundTasks, db: Session = Depends(get_db)):
    who = body.login.strip().lower()
    users = db.scalars(select(m.User).where(or_(m.User.username == who, m.User.email == who),
                                            m.User.status == "active")).all()
    for user in users[:3]:
        if not user.email or not get_settings().channels["email"]:
            continue
        try:
            link = reset_link(db, user, 30)
        except HTTPException:
            continue
        audit(db, user, "reset requested", client_ip(request))
        tasks.add_task(try_send, "email", user.email, "Reset your Campusly password",
                       f"Hello {user.full_name},\n\nReset your password within 30 minutes:\n{link}\n\n"
                       "If you didn't ask for this, ignore this email.")
    db.commit()
    return {"message": "If the account has an email address, a reset link is on its way. "
                       "Otherwise, ask the school office for a link."}


@router.post("/reset")
def reset(body: NewPassword, request: Request, db: Session = Depends(get_db)):
    C = m.OneTimeCode
    row = db.scalar(select(C).where(C.purpose == "reset", C.secret == digest(body.token), C.used_at.is_(None),
                                    C.expires_at > m.now()).with_for_update())
    user = db.get(m.User, row.user_id) if row else None
    if user is None or user.status != "active":
        raise HTTPException(400, "This link has been used or has expired. Ask for a new one.")
    row.used_at = m.now()
    user.password_hash = hash_password(body.password)
    user.failed_attempts, user.locked_until = 0, None
    end_sessions(db, user.id)
    audit(db, user, "password reset", client_ip(request))
    db.commit()
    return {"message": "Password changed. You can sign in now."}


# --- My account -----------------------------------------------------------------------------------
@router.post("/logout", status_code=204)
def logout(response: Response, ctx: Ctx = Depends(get_ctx)):
    ctx.session.revoked_at = m.now()
    ctx.log("sign-out")
    ctx.db.commit()
    response.delete_cookie(COOKIE, path="/api")


@router.get("/account")
def account(ctx: Ctx = Depends(get_ctx)):
    S = m.LoginSession
    sessions = ctx.db.scalars(select(S).where(S.user_id == ctx.user.id, S.revoked_at.is_(None),
                                              S.expires_at > m.now()).order_by(S.last_seen_at.desc()))
    u = ctx.user
    return {"can_edit": u.role in EDITS_OWN_PROFILE, "school": ctx.school.name if ctx.school else None,
            "member_since": u.created_at, "last_login_at": u.last_login_at,
            "username": u.username, "full_name": u.full_name, "email": u.email, "phone": u.phone,
            "email_verified": bool(u.email_verified_at), "phone_verified": bool(u.phone_verified_at),
            "channels": get_settings().channels,
            "sessions": [{"id": s.id, "device": s.device, "ip": s.ip, "last_seen_at": s.last_seen_at,
                          "created_at": s.created_at, "current": s.id == ctx.session.id} for s in sessions]}


# Other roles ask the school office, because their names appear on official records.
EDITS_OWN_PROFILE = ("super_admin", "school_admin")


@router.put("/profile", status_code=204)
def edit_profile(body: Profile, ctx: Ctx = Depends(get_ctx)):
    u = ctx.user
    if u.role not in EDITS_OWN_PROFILE:
        raise HTTPException(403, "Ask the school office to change your details.")
    new = {"full_name": body.full_name.strip(), "username": body.username.strip().lower(),
           "email": body.email.lower() if body.email else None, "phone": body.phone}
    if len(new["full_name"]) < 2:
        raise HTTPException(422, "Enter your name.")
    changed = {k: [getattr(u, k), v] for k, v in new.items() if getattr(u, k) != v}
    if {"username", "email"} & changed.keys():
        # These control who can sign in or reset the password, so an unlocked screen isn't enough.
        if is_locked(u):
            raise HTTPException(429, "Too many attempts. Wait a while and try again.")
        if not check_password(u.password_hash, body.current_password or ""):
            if body.current_password:
                record_failure(ctx.db, u, ctx.ip, "profile change failed")
            raise HTTPException(400, "Enter your current password to change your username or email.")
    if "username" in changed and ctx.db.scalar(select(m.User.id).where(m.User.username == new["username"])):
        raise HTTPException(409, "That username is taken.")
    for k, (_, v) in changed.items():
        setattr(u, k, v)
    if "email" in changed:
        u.email_verified_at = None
    if "phone" in changed:
        u.phone_verified_at = None
    if changed:
        ctx.log("profile changed", "users", u.id, changed)
    ctx.db.commit()


@router.delete("/sessions/{session_id}", status_code=204)
def end_session(session_id: int, ctx: Ctx = Depends(get_ctx)):
    session = ctx.db.get(m.LoginSession, session_id)
    if session is None or session.user_id != ctx.user.id:
        raise HTTPException(404, "Session not found.")
    session.revoked_at = m.now()
    ctx.log("session ended", "login_sessions", session_id)
    ctx.db.commit()


@router.post("/password", status_code=204)
def change_password(body: ChangePassword, ctx: Ctx = Depends(get_ctx)):
    if is_locked(ctx.user):
        raise HTTPException(429, "Too many attempts. Wait a while and try again.")
    if not check_password(ctx.user.password_hash, body.current):
        record_failure(ctx.db, ctx.user, ctx.ip, "password change failed")
        raise HTTPException(400, "Your current password is wrong.")
    ctx.user.password_hash = hash_password(body.password)
    end_sessions(ctx.db, ctx.user.id, keep=ctx.session.id)
    ctx.log("password changed")
    ctx.db.commit()


class Channel(BaseModel):
    channel: Literal["email", "sms"]


class Confirm(Channel):
    code: str = Field(max_length=12)


@router.post("/verify/send")
def verify_send(body: Channel, ctx: Ctx = Depends(get_ctx)):
    if not get_settings().channels[body.channel]:
        raise HTTPException(503, f"{body.channel.upper() if body.channel == 'sms' else 'Email'} isn't set up yet.")
    target = ctx.user.email if body.channel == "email" else ctx.user.phone
    if not target:
        raise HTTPException(422, "Your account has no address or number. Ask the school to add one.")
    code = six_digits()
    issue(ctx.db, f"verify_{body.channel}", digest(code), 10, ctx.user, target)
    ctx.db.commit()
    if try_send(body.channel, target, "Your Campusly code", f"{code} is your verification code."):
        raise HTTPException(502, "The code couldn't be sent. Try again shortly.")
    return {"message": "Code sent."}


@router.post("/verify/confirm", status_code=204)
def verify_confirm(body: Confirm, ctx: Ctx = Depends(get_ctx)):
    row = use_code(ctx.db, ctx.user, f"verify_{body.channel}", body.code)
    if row is None or row.target != (ctx.user.email if body.channel == "email" else ctx.user.phone):
        raise HTTPException(400, "That code is wrong or has expired.")
    setattr(ctx.user, "email_verified_at" if body.channel == "email" else "phone_verified_at", m.now())
    ctx.log(f"{body.channel} verified")
    ctx.db.commit()
