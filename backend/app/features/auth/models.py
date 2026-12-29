"""Tables for sessions and one-time codes."""
from sqlalchemy import Column, Integer, LargeBinary

from ...core.tables import Base, moment, num, ref, s


class LoginSession(Base):
    __tablename__ = "login_sessions"
    user_id = ref("users")
    level = num()
    ip = s(60, False)
    device = s(300, False)
    last_seen_at = moment()
    expires_at = moment()
    revoked_at = moment(False)


class Passkey(Base):
    """No longer used, like the totp columns and auth_levels. Kept so the table and older backups stay valid."""
    __tablename__ = "passkeys"
    user_id = ref("users")
    name = s(80)
    rp_id = s(200)
    credential_id = Column(LargeBinary, nullable=False, unique=True)
    public_key = Column(LargeBinary, nullable=False)
    sign_count = Column(Integer, nullable=False, default=0)


class OneTimeCode(Base):
    """SMS codes, reset links, and contact checks. Each works once."""
    __tablename__ = "one_time_codes"
    user_id = ref("users", False)
    purpose = s(20)
    secret = s(200)
    target = s(200, False)
    attempts = num(default=0)
    expires_at = moment()
    used_at = moment(False)
