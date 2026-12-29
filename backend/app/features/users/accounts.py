"""Linking, disabling, unlocking and resetting accounts."""
from typing import Literal

from fastapi import APIRouter, HTTPException
from pydantic import BaseModel, Field
from sqlalchemy import or_, select

from ... import models as m
from ...core.guards import User
from ...core.scope import scoped
from ...core.security import Ctx, hash_password
from ...records.fields import label
from ..auth.codes import reset_link
from ..auth.sessions import end_sessions
from .resources import _user

router = APIRouter()


def _target(ctx, user_id) -> m.User:
    """An account this user may administer. Only super administrators can touch administrator accounts."""
    user = ctx.get(m.User, user_id, lock=True)
    _user(ctx, user, {})
    return user


def _record_model(user):
    """What an account can be linked to: a parent's child, a student's own record, or a staff record."""
    if user.role == "super_admin":
        raise HTTPException(422, "A super administrator doesn't have a school record.")
    return m.Student if user.role in ("student", "parent") else m.Staff


def _link(ctx, user, record_id) -> None:
    """Connect an account to a record in the same school. This decides what the person can see."""
    M = _record_model(user)
    row = ctx.db.scalar(select(M).where(M.id == record_id, M.school_id == user.school_id).with_for_update())
    if row is None:
        raise HTTPException(404, "Record not found.")
    if user.role == "parent":
        G = m.Guardian
        if ctx.db.scalar(select(G.id).where(G.user_id == user.id, G.student_id == row.id)):
            raise HTTPException(409, "This parent is already linked to that child.")
        ctx.db.add(G(school_id=user.school_id, student_id=row.id, name=user.full_name, phone=user.phone,
                     email=user.email, user_id=user.id, relationship="guardian"))
        return
    if row.user_id:
        raise HTTPException(409, "That student already has an account." if M is m.Student
                            else "That staff member already has an account.")
    if ctx.db.scalar(select(M.id).where(M.user_id == user.id)):
        raise HTTPException(409, "This account is already linked to a record.")
    row.user_id = user.id


@router.get("/users/{user_id}/records", tags=["accounts"])
def linkable_records(user_id: int, q: str | None = None, ctx: Ctx = User):
    """Names an account could be linked to. Super administrators can't open student lists, so this gives names only."""
    if not ctx.can("users", "edit"):
        ctx.need("registration", "approve")
    user = ctx.get(m.User, user_id)
    M = _record_model(user)
    stmt = select(M).where(M.school_id == user.school_id, M.status == "active")
    if user.role != "parent":
        stmt = stmt.where(M.user_id.is_(None))
    if q:
        stmt = stmt.where(or_(*[getattr(M, f).icontains(q, autoescape=True) for f in M.__label__]))
    return [{"id": r.id, "label": label(r)} for r in ctx.db.scalars(stmt.order_by(M.full_name).limit(50))]


class LinkRecord(BaseModel):
    record_id: int


@router.post("/users/{user_id}/link", status_code=204, tags=["accounts"])
def link_record(user_id: int, body: LinkRecord, ctx: Ctx = User):
    ctx.need("users", "edit")
    user = _target(ctx, user_id)
    _link(ctx, user, body.record_id)
    ctx.log("account linked", "users", user.id, {"record": body.record_id})
    ctx.db.commit()


@router.post("/users/{user_id}/{op}", tags=["accounts"])
def account_op(user_id: int, op: Literal["reset-link", "unlock", "disable", "enable"],
               ctx: Ctx = User):
    ctx.need("login_protection" if op == "unlock" else "users", "edit")
    user, result = _target(ctx, user_id), {}
    if user.id == ctx.user.id and op != "unlock":
        raise HTTPException(409, "Use My profile to change your own sign-in.")
    if op == "reset-link":
        if user.status != "active":
            raise HTTPException(409, "Activate this account first.")
        result = {"link": reset_link(ctx.db, user, 24 * 60)}
    elif op == "unlock":
        user.failed_attempts, user.locked_until = 0, None
    elif op == "disable":
        user.status = "disabled"
        end_sessions(ctx.db, user.id)
    elif op == "enable":
        if user.status != "disabled":
            raise HTTPException(409, "This account isn't disabled.")
        user.status = "active"
    ctx.log(op.replace("-", " "), "users", user.id)
    ctx.db.commit()
    return result


class SetPassword(BaseModel):
    password: str = Field(min_length=10, max_length=200)


@router.put("/users/{user_id}/password", status_code=204, tags=["accounts"])
def set_password(user_id: int, body: SetPassword, ctx: Ctx = User):
    """Give someone a new password. It also unlocks the account and signs them out everywhere."""
    ctx.need("users", "edit")
    user = _target(ctx, user_id)
    if user.id == ctx.user.id:
        raise HTTPException(409, "Use My profile to change your own password.")
    user.password_hash = hash_password(body.password)
    user.failed_attempts, user.locked_until = 0, None
    end_sessions(ctx.db, user.id)
    ctx.log("password set by admin", "users", user.id)
    ctx.db.commit()


@router.get("/locked-accounts", tags=["accounts"])
def locked_accounts(ctx: Ctx = User):
    ctx.need("login_protection")
    U = m.User
    rows = ctx.db.scalars(scoped(ctx, U).where(U.failed_attempts > 0).order_by(U.failed_attempts.desc())).all()
    return [{"id": u.id, "name": u.full_name, "username": u.username, "failed_attempts": u.failed_attempts,
             "locked_until": u.locked_until if u.locked_until and u.locked_until > m.now() else None} for u in rows]
