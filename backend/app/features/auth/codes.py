"""One-time codes and reset links."""
import secrets
from datetime import timedelta

from fastapi import HTTPException
from sqlalchemy import func, select, update

from ... import models as m
from ...core.config import get_settings
from ...core.security import digest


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


def reset_link(db, user, minutes) -> str:
    token = secrets.token_urlsafe(32)
    issue(db, "reset", digest(token), minutes, user)
    return f"{get_settings().site_url}/reset#{token}"
