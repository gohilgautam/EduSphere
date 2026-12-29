"""Accounts, permissions, and the child a parent named when registering."""
from sqlalchemy import Column, ForeignKey, Integer, String, UniqueConstraint

from ...core.tables import ROLES, Base, InSchool, child, choice, flag, moment, ref, s


class User(Base):
    __tablename__ = "users"
    __label__ = ("full_name", "username")
    school_id = Column(ForeignKey("schools.id"), index=True)
    branch_id = ref("branches", False)
    username = Column(String(60), nullable=False, unique=True)
    full_name = s()
    role = choice(*ROLES)
    email = s(200, False)
    phone = s(20, False, help="With country code, for example +919876543210")
    status = choice("pending", "active", "rejected", "disabled", default="active", readonly=True)
    email_verified_at = moment(False, readonly=True)
    phone_verified_at = moment(False, readonly=True)
    last_login_at = moment(False, readonly=True)
    locked_until = moment(False, readonly=True)
    failed_attempts = Column(Integer, nullable=False, default=0, info={"readonly": True})
    password_hash = Column(String(255), info={"hidden": True})
    totp_secret = Column(String(255), info={"hidden": True})
    totp_confirmed = flag(hidden=True)
    totp_last_step = Column(Integer, nullable=False, default=0, info={"hidden": True})


class RolePermission(InSchool, Base):
    """A school's override of the default permissions for one role and module."""
    __tablename__ = "role_permissions"
    role = s(30)
    module = s(40)
    actions = s(10)
    __table_args__ = (UniqueConstraint("school_id", "role", "module"),)


class ChildClaim(InSchool, Base):
    """The child a parent named when registering. The school checks it, then activation links the two."""
    __tablename__ = "child_claims"
    user_id = Column(ForeignKey("users.id", ondelete="CASCADE"), nullable=False, unique=True)
    student_id = child("students")
