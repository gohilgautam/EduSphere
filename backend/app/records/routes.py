"""List, read, create, edit, delete and approve for every list."""
from typing import Literal

from fastapi import APIRouter, Depends, HTTPException, Query, Request
from sqlalchemy import func, or_, select

from .. import models as m
from ..core.resource import Resource
from ..core.scope import scoped
from ..core.security import Ctx, get_ctx
from .fields import as_dict, label, with_labels
from .queries import _filtered, _ordered, _res
from .registry import RESOURCES
from .saving import _jsonable, save
from .schemas import CREATE, EDIT

router = APIRouter(prefix="/r")


@router.get("/{key}", tags=["records"])
def list_rows(request: Request, found=Depends(_res), q: str | None = None, sort: str | None = None,
              page: int = Query(1, ge=1), size: int = Query(25, ge=1, le=200)):
    res, ctx = found
    stmt = _filtered(res, ctx, request, q)
    total = ctx.db.scalar(select(func.count()).select_from(stmt.order_by(None).subquery()))
    rows = ctx.db.scalars(_ordered(res, stmt, sort).offset((page - 1) * size).limit(size)).all()
    return {"total": total, "items": with_labels(ctx.db, rows)}


@router.get("/{key}/options", tags=["records"])
def options(found=Depends(_res), q: str | None = None, id: int | None = None):
    """Choices for a drop-down: id and readable name."""
    res, ctx = found
    M = res.model
    stmt = scoped(ctx, M)
    if id is not None:
        stmt = stmt.where(M.id == id)
    elif q:
        stmt = stmt.where(or_(*[getattr(M, f).icontains(q, autoescape=True) for f in M.__label__]))
    if id is None and M in (m.Student, m.Staff):
        stmt = stmt.where(M.status == "active")
    rows = ctx.db.scalars(stmt.order_by(getattr(M, M.__label__[0])).limit(50))
    return [{"id": r.id, "label": label(r)} for r in rows]


@router.get("/{key}/{row_id}", tags=["records"])
def read_row(row_id: int, found=Depends(_res)):
    res, ctx = found
    return with_labels(ctx.db, [ctx.get(res.model, row_id)])[0]


@router.post("/{key}/{row_id}/{decision}", tags=["records"])
def decide(row_id: int, decision: Literal["approve", "reject"], found=Depends(_res)):
    res, ctx = found
    if res.approval is None:
        raise HTTPException(404, "This record doesn't need approval.")
    ctx.need(res.module, decision)
    row = ctx.get(res.model, row_id, lock=True)
    if row.status != res.approval.waiting:
        raise HTTPException(409, f"This record is already {row.status}.")
    if res.approval.check:
        res.approval.check(ctx, row, decision == "approve")
    row.status = res.approval.approved if decision == "approve" else "rejected"
    ctx.log(decision, res.key, row.id)
    ctx.db.commit()
    return with_labels(ctx.db, [row])[0]


@router.delete("/{key}/{row_id}", status_code=204, tags=["records"])
def delete_row(row_id: int, found=Depends(_res)):
    res, ctx = found
    if "d" not in res.write:
        raise HTTPException(405, "These records can't be deleted.")
    ctx.need(res.module, "delete")
    row = ctx.get(res.model, row_id, lock=True)
    if isinstance(row, m.User):
        if row.id == ctx.user.id:
            raise HTTPException(409, "You can't delete your own account.")
        next(iter(res.before))(ctx, row, {})
    if isinstance(row, (m.LeaveRequest, m.ExamPaper)) and row.status not in ("pending", "draft", "rejected"):
        raise HTTPException(409, f"This record is {row.status}, so it can't be deleted.")
    if isinstance(row, m.Loan) and row.returned_on is None:
        raise HTTPException(409, "Return the book before deleting this loan.")
    for rule in res.before_delete:
        rule(ctx, row, {})
    ctx.log("delete", res.key, row.id, {k: [_jsonable(v), None] for k, v in as_dict(row).items()})
    ctx.db.delete(row)
    ctx.db.commit()


def _add_writes(res: Resource):
    """Typed create and edit endpoints, so /docs shows the exact fields."""
    Create, Edit = CREATE[res.key], EDIT[res.key]
    # The guard needs the key as a constant because these paths are fixed.
    def guard(ctx: Ctx = Depends(get_ctx)):
        return _res(res.key, ctx)[1]

    if "c" in res.write:
        def create(body: Create, ctx: Ctx = Depends(guard)):  # type: ignore[valid-type]
            ctx.need(res.module, res.create_needs)
            row = save(ctx, res, res.model(), body.model_dump(exclude_unset=True))
            ctx.db.commit()
            return with_labels(ctx.db, [row])[0]
        router.add_api_route(f"/{res.key}", create, methods=["POST"], status_code=201, tags=[res.module],
                             name=f"Create in {res.title}")
    if "e" in res.write:
        def edit(row_id: int, body: Edit, ctx: Ctx = Depends(guard)):  # type: ignore[valid-type]
            ctx.need(res.module, "edit")
            row = save(ctx, res, ctx.get(res.model, row_id, lock=True), body.model_dump(exclude_unset=True))
            ctx.db.commit()
            return with_labels(ctx.db, [row])[0]
        router.add_api_route(f"/{res.key}/{{row_id}}", edit, methods=["PATCH"], tags=[res.module],
                             name=f"Edit {res.title}")


for _r in RESOURCES.values():
    _add_writes(_r)
