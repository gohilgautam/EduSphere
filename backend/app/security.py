"""Passwords, tokens, encryption, and the request context every endpoint uses."""
import base64
import hashlib
import hmac
import secrets
from datetime import datetime, timedelta, timezone
from functools import cached_property
from zoneinfo import ZoneInfo

import jwt
from argon2 import PasswordHasher
from argon2.exceptions import InvalidHashError, VerificationError
from cryptography.fernet import Fernet
from fastapi import Depends, Header, HTTPException, Request
from sqlalchemy import select

from . import models as m
from .access import ALL, DEFAULTS, LETTER, PERSONAL, PLATFORM_ONLY, scoped
from .config import get_settings
from .db import Session, get_db

COOKIE = "campusly_session"
hasher = PasswordHasher()
_DUMMY = hasher.hash(secrets.token_hex(16))


def hash_password(password: str) -> str:
    return hasher.hash(password)


def check_password(stored: str | None, password: str) -> bool:
    try:
        return hasher.verify(stored or _DUMMY, password) and stored is not None
    except (VerificationError, InvalidHashError):
        return False


def fernet(key: str) -> Fernet:
    return Fernet(base64.urlsafe_b64encode(hashlib.sha256(("campusly:" + key).encode()).digest()))


def digest(value: str) -> str:
    return hmac.new(get_settings().jwt_secret.encode(), value.encode(), hashlib.sha256).hexdigest()


def make_token(purpose: str, minutes: float, **claims) -> str:
    exp = datetime.now(timezone.utc) + timedelta(minutes=minutes)
    return jwt.encode({**claims, "aud": purpose, "exp": exp}, get_settings().jwt_secret, "HS256")


def read_token(token: str, purpose: str) -> dict | None:
    try:
        return jwt.decode(token, get_settings().jwt_secret, ["HS256"], audience=purpose)
    except jwt.PyJWTError:
        return None


def client_ip(request: Request) -> str | None:
    return request.client.host if request.client else None


class Ctx:
    """Who is asking, for which school, and what they may do."""

    def __init__(self, db: Session, user: m.User, school: m.School | None, session: m.LoginSession | None = None,
                 ip: str | None = None):
        self.db, self.user, self.school, self.session, self.ip = db, user, school, session, ip
        self.role = user.role
        self.school_id = school.id if school else None

    @cached_property
    def grants(self) -> dict[str, str]:
        grants = dict(DEFAULTS[self.role])
        if self.school_id and self.role != "super_admin":
            P = m.RolePermission
            rows = self.db.execute(select(P.module, P.actions).where(P.school_id == self.school_id,
                                                                     P.role == self.role))
            grants.update({k: v for k, v in rows if k not in PLATFORM_ONLY})
        return grants

    @cached_property
    def today(self):
        return self.now_local.date()

    @property
    def now_local(self):
        return datetime.now(ZoneInfo(self.school.timezone if self.school else "UTC"))

    def can(self, module: str, action: str = "view") -> bool:
        return module in PERSONAL or LETTER[action] in self.grants.get(module, "")

    def need(self, module: str, action: str = "view") -> None:
        if not self.can(module, action):
            raise HTTPException(403, "Your role doesn't have permission to do this.")

    def need_school(self) -> int:
        if self.school_id is None:
            raise HTTPException(400, "Choose a school first.")
        return self.school_id

    def get(self, model, row_id: int, lock: bool = False):
        """Load a row only if it is in this user's scope."""
        stmt = scoped(self, model).where(model.id == row_id)
        row = self.db.scalar(stmt.with_for_update(of=model) if lock else stmt)
        if row is None:
            raise HTTPException(404, "Record not found.")
        return row

    def log(self, action: str, entity: str | None = None, entity_id: int | None = None, changes=None) -> None:
        audit(self.db, self.user, action, self.ip, entity, entity_id, changes, self.school_id)


def audit(db, user, action, ip=None, entity=None, entity_id=None, changes=None, school_id=None) -> None:
    db.add(m.AuditLog(school_id=school_id or (user.school_id if user else None), user_id=user.id if user else None,
                      username=user.username if user else None, action=action, entity=entity, entity_id=entity_id,
                      changes=changes, ip=ip))


def get_ctx(request: Request, db: Session = Depends(get_db),
            x_school_id: int | None = Header(None, description="Super administrators choose a school with this")) -> Ctx:
    claims = read_token(request.cookies.get(COOKIE, ""), "session")
    denied = HTTPException(401, "Please sign in.")
    if not claims:
        raise denied
    S, U = m.LoginSession, m.User
    row = db.execute(select(S, U, m.School).join(U, U.id == S.user_id).outerjoin(m.School, m.School.id == U.school_id)
                     .where(S.id == claims["sid"])).first()
    if row is None:
        raise denied
    session, user, school = row
    now = m.now()
    if session.revoked_at or session.expires_at < now or user.status != "active":
        raise denied
    if school and not school.is_active:
        raise denied
    if user.role == "super_admin":
        school = db.get(m.School, x_school_id) if x_school_id else None
    if now - session.last_seen_at > timedelta(minutes=5):
        session.last_seen_at = now
        db.commit()
    return Ctx(db, user, school, session, client_ip(request))


__all__ = ["ALL", "Ctx", "get_ctx"]
