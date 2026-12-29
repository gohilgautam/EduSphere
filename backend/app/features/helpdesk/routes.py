"""Answering complaints and suggestions."""
from typing import Literal

from fastapi import APIRouter
from pydantic import BaseModel, Field

from ... import models as m
from ...core.guards import User, staff_only
from ...core.notices import tell
from ...core.security import Ctx
from ...records.fields import with_labels

router = APIRouter()


class ComplaintReply(BaseModel):
    status: Literal["open", "in progress", "resolved"]
    reply: str | None = Field(None, max_length=5000)


@router.post("/complaints/{complaint_id}/answer", tags=["helpdesk"])
def answer_complaint(complaint_id: int, body: ComplaintReply, ctx: Ctx = User):
    staff_only(ctx)
    ctx.need("helpdesk", "edit")
    row = ctx.get(m.Complaint, complaint_id, lock=True)
    row.status, row.reply = body.status, body.reply
    tell(ctx.db, row.school_id, [row.created_by_id], f"Update on: {row.subject}",
         f"Status: {row.status}. Open Complaints and suggestions to read more.")
    ctx.log("answer", "complaints", row.id, {"status": row.status})
    ctx.db.commit()
    return with_labels(ctx.db, [row])[0]
