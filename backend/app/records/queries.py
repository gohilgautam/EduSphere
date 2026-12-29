"""Finding, filtering and sorting rows."""
from fastapi import Depends, HTTPException, Request
from sqlalchemy import Text, cast, or_, select

from .. import models as m
from ..core.resource import Resource
from ..core.scope import scoped
from ..core.security import Ctx, get_ctx
from .fields import columns
from .registry import RESOURCES, visible


def _res(key: str, ctx: Ctx = Depends(get_ctx)) -> tuple[Resource, Ctx]:
    res = RESOURCES.get(key)
    if res is None:
        raise HTTPException(404, "Unknown resource.")
    if not visible(ctx, res):
        raise HTTPException(403, "Your role doesn't have permission to do this.")
    return res, ctx


def _filtered(res: Resource, ctx: Ctx, request: Request, q: str | None):
    M = res.model
    stmt = scoped(ctx, M)
    if q and (terms := [getattr(M, f) for f in res.search]):
        safe = q.replace("\\", "\\\\").replace("%", "\\%").replace("_", "\\_")
        conds = [t.ilike(f"%{safe}%", escape="\\") for t in terms]
        stmt = stmt.where(or_(*conds))
    elif q:
        # No text of its own: search the linked student or staff member instead.
        links = []
        for fk, T in (("student_id", m.Student), ("staff_id", m.Staff)):
            if hasattr(M, fk):
                links.append(getattr(M, fk).in_(select(T.id).where(T.full_name.icontains(q, autoescape=True))))
        stmt = stmt.where(or_(*links)) if links else stmt
    names = {c.name: c for c in columns(M)}
    for name, value in request.query_params.items():
        base, _, op = name.partition("__")
        if base not in names or name in ("q",) or value == "":
            continue
        col = getattr(M, base)
        if op in ("from", "to"):
            text_value = cast(value, names[base].type)
            stmt = stmt.where(col >= text_value if op == "from" else col <= text_value)
        else:
            stmt = stmt.where(cast(col, Text) == value)
    return stmt


def _ordered(res: Resource, stmt, sort: str | None):
    sort = sort or res.order
    name = sort.lstrip("-")
    if name not in {c.name for c in columns(res.model)}:
        raise HTTPException(422, "Unknown sort field.")
    col = getattr(res.model, name)
    return stmt.order_by((col.desc() if sort.startswith("-") else col.asc()).nulls_last(), res.model.id.desc())
