"""Ending a stay."""
from fastapi import APIRouter, HTTPException

from ... import models as m
from ...core.guards import User
from ...core.security import Ctx

router = APIRouter()


@router.post("/hostel-allocations/{allocation_id}/end", tags=["hostel"])
def end_stay(allocation_id: int, ctx: Ctx = User):
    ctx.need("hostel", "edit")
    a = ctx.get(m.HostelAllocation, allocation_id, lock=True)
    if a.end_date:
        raise HTTPException(409, "This stay has already ended.")
    a.end_date = max(ctx.today, a.start_date)
    ctx.log("end stay", "hostel_allocations", a.id)
    ctx.db.commit()
    return {"end_date": a.end_date}
