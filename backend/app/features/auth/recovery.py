"""Forgotten passwords."""
from fastapi import APIRouter, BackgroundTasks, Depends, HTTPException, Request
from pydantic import BaseModel, Field
from sqlalchemy import or_, select
from sqlalchemy.orm import Session

from ... import models as m
from ...core.config import get_settings
from ...core.db import get_db
from ...core.messaging import try_send
from ...core.security import audit, client_ip, digest, hash_password
from .codes import reset_link
from .passwords import Password
from .sessions import end_sessions

router = APIRouter(prefix="/auth", tags=["sign-in"])


class NewPassword(BaseModel):
    token: str
    password: str = Password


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
