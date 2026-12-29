"""Signing visitors out."""
from fastapi import APIRouter, HTTPException

from ... import models as m
from ...core.guards import User
from ...core.security import Ctx

router = APIRouter()


@router.post("/visitors/{visitor_id}/sign-out", tags=["visitors"])
def visitor_out(visitor_id: int, ctx: Ctx = User):
    ctx.need("visitors", "edit")
    v = ctx.get(m.Visitor, visitor_id, lock=True)
    if v.departed_at:
        raise HTTPException(409, "This visitor has already left.")
    v.departed_at = m.now()
    ctx.log("visitor left", "visitors", v.id)
    ctx.db.commit()
    return {"departed_at": v.departed_at}
