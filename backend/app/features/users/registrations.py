"""Checking and activating people who registered themselves."""
from typing import Literal

from fastapi import APIRouter, HTTPException
from pydantic import BaseModel
from sqlalchemy import delete, select

from ... import models as m
from ...core.guards import User
from ...core.scope import scoped
from ...core.security import Ctx
from ...records.fields import label, with_labels
from .accounts import _link, _target
from .resources import _user

router = APIRouter()


@router.get("/registrations", tags=["accounts"])
def registrations(ctx: Ctx = User):
    ctx.need("registration")
    rows = ctx.db.scalars(scoped(ctx, m.User).where(m.User.status == "pending").order_by(m.User.id)).all()
    claims = dict(ctx.db.execute(select(m.ChildClaim.user_id, m.Student).join(
        m.Student, m.Student.id == m.ChildClaim.student_id).where(m.ChildClaim.user_id.in_([u.id for u in rows]))).all())
    return [row | {"child": {"id": c.id, "label": label(c)} if (c := claims.get(row["id"])) else None}
            for row in with_labels(ctx.db, rows)]


class Activation(BaseModel):
    role: Literal[tuple(r for r in m.ROLES if r != "super_admin")]  # type: ignore[valid-type]
    student_id: int | None = None
    staff_id: int | None = None


@router.post("/registrations/{user_id}/{decision}", tags=["accounts"])
def activate(user_id: int, decision: Literal["approve", "reject"], body: Activation, ctx: Ctx = User):
    """Activate an account and link it to the right student or staff record."""
    ctx.need("registration", decision)
    user = _target(ctx, user_id)
    if user.status != "pending":
        raise HTTPException(409, f"This account is already {user.status}.")
    if decision == "approve":
        old, user.role = user.role, body.role
        _user(ctx, user, {"role": old} if old != user.role else {})
        record_id = body.student_id if user.role in ("student", "parent") else body.staff_id
        if record_id:
            _link(ctx, user, record_id)
    ctx.db.execute(delete(m.ChildClaim).where(m.ChildClaim.user_id == user.id))
    user.status = "active" if decision == "approve" else "rejected"
    ctx.log("activate" if decision == "approve" else "reject registration", "users", user.id, {"role": user.role})
    ctx.db.commit()
    return {"status": user.status}
