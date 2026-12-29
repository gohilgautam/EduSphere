"""Answering students' questions."""
from fastapi import APIRouter
from pydantic import BaseModel, Field

from ... import models as m
from ...core.guards import User, staff_only
from ...core.notices import tell
from ...core.security import Ctx
from ...records.fields import with_labels

router = APIRouter()


class DoubtAnswer(BaseModel):
    answer: str = Field(min_length=1, max_length=5000, pattern=r"\S")


@router.post("/doubts/{doubt_id}/answer", tags=["doubts"])
def answer_doubt(doubt_id: int, body: DoubtAnswer, ctx: Ctx = User):
    staff_only(ctx)
    ctx.need("doubts", "edit")
    row = ctx.get(m.Doubt, doubt_id, lock=True)
    row.answer, row.status, row.answered_by_id = body.answer, "answered", ctx.user.id
    tell(ctx.db, row.school_id, [ctx.db.get(m.Student, row.student_id).user_id], "Your question was answered",
         f"{row.question}\n\n{row.answer}")
    ctx.db.commit()
    return with_labels(ctx.db, [row])[0]
