"""My account: details, password, sessions and signing out."""
from fastapi import APIRouter, Depends, HTTPException, Response
from pydantic import BaseModel, Field
from sqlalchemy import select

from ... import models as m
from ...core.config import get_settings
from ...core.security import COOKIE, Ctx, check_password, get_ctx, hash_password
from .lockout import is_locked, record_failure
from .passwords import Password
from .sessions import end_sessions

router = APIRouter(prefix="/auth", tags=["sign-in"])


class Profile(BaseModel):
    full_name: str = Field(min_length=2, max_length=120)
    username: str = Field(min_length=3, max_length=60, pattern=r"^[A-Za-z0-9._@-]+$")
    email: str | None = Field(None, max_length=200, pattern=r"^[^@\s]+@[^@\s]+\.[^@\s]+$")
    phone: str | None = Field(None, max_length=20, pattern=r"^\+?[0-9 ()-]{6,20}$")
    current_password: str | None = Field(None, max_length=200)


class ChangePassword(BaseModel):
    current: str = Field(max_length=200)
    password: str = Password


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
