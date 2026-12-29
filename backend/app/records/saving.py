"""Saving one row, with its rules, scope check and log entry."""
from fastapi import HTTPException
from sqlalchemy import DateTime

from .. import models as m
from ..core.resource import Resource
from ..core.scope import scoped
from ..core.security import Ctx
from .fields import target_of, writable


def _jsonable(v):
    return v if v is None or isinstance(v, (bool, int, float, str)) else str(v)


def save(ctx: Ctx, res: Resource, row, data: dict):
    """Apply `data`, run the resource's rules, and confirm the result is still inside the user's scope."""
    db, M, is_new = ctx.db, res.model, row.id is None
    if is_new and "school_id" in M.__table__.c:
        row.school_id = None if M is m.User and data.get("role") == "super_admin" else ctx.need_school()
    cols = {c.name: c for c in writable(M)}
    changed = {}
    for name, value in data.items():
        col = cols[name]
        if value is None and not col.nullable:
            raise HTTPException(422, f"{name.replace('_', ' ').capitalize()} is required.")
        if isinstance(col.type, DateTime) and value is not None and value.tzinfo is None:
            value = value.replace(tzinfo=ctx.now_local.tzinfo)
        old = getattr(row, name)
        if old != value or is_new:
            changed[name] = old
            setattr(row, name, value)
        target = target_of(col)
        if target is not None and value is not None and name in changed:
            linked = db.get(target, value)
            if linked is None or getattr(linked, "school_id", row.school_id) != row.school_id:
                raise HTTPException(422, f"{name.removesuffix('_id').replace('_', ' ').capitalize()} was not found.")
    if is_new:
        for c in M.__table__.columns:  # rules below need the defaults before the insert happens
            if getattr(row, c.name) is None and c.default is not None and c.default.is_scalar:
                setattr(row, c.name, c.default.arg)
    for a, b in (("start_date", "end_date"), ("starts_at", "ends_at"), ("issued_on", "valid_until")):
        x, y = getattr(row, a, None), getattr(row, b, None)
        if x and y and y < x:
            raise HTTPException(422, "The end can't be before the start.")
    with db.no_autoflush:
        for rule in res.before:
            rule(ctx, row, changed)
    db.add(row)
    db.flush()
    if is_new and res.after_create:
        res.after_create(ctx, row)
        db.flush()
    stmt = scoped(ctx, M).where(M.id == row.id)
    if db.scalar(stmt.with_only_columns(M.id)) is None:
        db.rollback()
        raise HTTPException(403, "That record is outside the classes or people assigned to you.")
    ctx.log("create" if is_new else "edit", res.key, row.id,
            {k: [None if is_new else _jsonable(old), _jsonable(getattr(row, k))] for k, old in changed.items()})
    return row
