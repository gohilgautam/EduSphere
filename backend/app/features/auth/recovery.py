"""Forgotten passwords."""
from datetime import timedelta

from fastapi import APIRouter, Depends, HTTPException, Request
from pydantic import BaseModel, Field
from sqlalchemy import func, select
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
    email: str = Field(max_length=200)


UNKNOWN_TRIES = 10  # addresses without an account, from one place in an hour


@router.post("/forgot")
def forgot(body: Forgot, request: Request, db: Session = Depends(get_db)):
    """Email a link to each active account with this address, or warn that there is none.

    The school chose to say whether an address is registered, so wrong tries are limited to stop people fishing for them.
    """
    if not get_settings().channels["email"]:
        return {"message": "", "warning": "Please contact your higher authority to reset your password."}
    L, unknown, ip = m.AuditLog, "reset for unknown email", client_ip(request)
    if db.scalar(select(func.count()).where(L.action == unknown, L.ip == ip,
                                            L.created_at > m.now() - timedelta(hours=1))) >= UNKNOWN_TRIES:
        raise HTTPException(429, "Too many wrong tries. Wait an hour, or ask the school office for help.")
    users = db.scalars(select(m.User).where(func.lower(m.User.email) == body.email.strip().lower(),
                                            m.User.status == "active").order_by(m.User.id).limit(5)).all()
    if not users:
        audit(db, None, unknown, ip)
        db.commit()
        return {"message": "", "warning": "This email isn't registered. Please contact your higher authority."}
    emails = []
    for user in users:
        link = reset_link(db, user, 30)
        audit(db, user, "reset requested", ip)
        emails.append((user.email, f"Hello {user.full_name},\n\nReset the password for {user.username} within 30 minutes:\n"
                                   f"{link}\n\nIf you didn't ask for this, ignore this email."))
    db.commit()  # don't hold the accounts while the email service answers
    failed = [try_send("email", to, "Reset your EduSphere password", text) for to, text in emails]
    if all(failed):
        return {"message": "", "warning": "We couldn't send the email. Please contact your higher authority."}
    return {"message": "We've emailed you a link to reset your password. It works for 30 minutes."}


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
