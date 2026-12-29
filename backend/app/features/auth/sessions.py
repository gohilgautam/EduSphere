"""Starting and ending sessions."""
from datetime import timedelta

from fastapi import Request, Response
from sqlalchemy import update

from ... import models as m
from ...core.config import get_settings
from ...core.security import COOKIE, audit, client_ip, make_token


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
