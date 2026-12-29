"""Accounts: the list and its rules."""
from fastapi import HTTPException

from ... import models as m
from ...core.resource import Approval, Resource as R, bad

# before(ctx, row, changed): `changed` maps field -> old value. On create, `row.id` is None.
def _user(ctx, u, changed):
    if u.role in ("super_admin", "school_admin") or changed.get("role") in ("super_admin", "school_admin"):
        if ctx.role != "super_admin":
            raise HTTPException(403, "Only a super administrator can manage administrator accounts.")
    if u.role == "principal" and "role" in changed and ctx.role not in ("super_admin", "school_admin"):
        raise HTTPException(403, "Only an administrator can add a principal.")
    if u.id == ctx.user.id and "role" in changed:
        raise HTTPException(403, "You can't change your own role.")
    if u.role == "super_admin" and (u.id is None or "role" in changed):  # `init` creates the only one
        raise HTTPException(409, "There can be only one super administrator.")
    u.username = u.username.strip().lower()
    u.email = u.email.strip().lower() if u.email else None
    if u.role == "super_admin":
        u.school_id = None
    elif u.school_id is None:
        bad("Choose a school first.")
    if "email" in changed:
        u.email_verified_at = None
    if "phone" in changed:
        u.phone_verified_at = None


def _decide_user(ctx, row, approved):
    _user(ctx, row, {})


RESOURCES = [
    R("users", m.User, "users", "Accounts", before=(_user,), search=("full_name", "username", "email"),
      approval=Approval("pending", "active", _decide_user), order="full_name"),
]
