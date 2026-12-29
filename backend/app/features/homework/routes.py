"""Handing in, marking and reusing homework."""
from datetime import datetime
from decimal import Decimal

from fastapi import APIRouter, HTTPException
from pydantic import BaseModel, Field
from sqlalchemy import select

from ... import models as m
from ...core.guards import User, staff_only
from ...core.scope import my_students, scoped
from ...core.security import Ctx
from ...records.fields import with_labels

router = APIRouter()


class Answer(BaseModel):
    answer: str | None = Field(None, max_length=20000)
    file_id: int | None = None


@router.post("/assignments/{assignment_id}/submit", tags=["homework"])
def submit_work(assignment_id: int, body: Answer, ctx: Ctx = User):
    if ctx.role != "student":
        raise HTTPException(403, "Only students can hand in work.")
    task = ctx.get(m.Assignment, assignment_id)
    student_id = ctx.db.scalar(my_students(ctx))
    if not body.answer and not body.file_id:
        raise HTTPException(422, "Write an answer or attach a file.")
    if m.now() > task.due_at:
        raise HTTPException(409, "The deadline has passed.")
    if body.file_id:
        f = ctx.db.get(m.StoredFile, body.file_id)
        if f is None or f.owner_id != ctx.user.id:
            raise HTTPException(422, "Upload the file again.")
    S = m.Submission
    row = ctx.db.scalar(select(S).where(S.assignment_id == task.id, S.student_id == student_id).with_for_update())
    if row and row.marks is not None:
        raise HTTPException(409, "This work has already been marked.")
    if row is None:
        row = S(school_id=task.school_id, assignment_id=task.id, student_id=student_id)
        ctx.db.add(row)
    row.answer, row.file_id, row.submitted_at = body.answer, body.file_id, m.now()
    ctx.db.commit()
    return {"id": row.id}


class Feedback(BaseModel):
    marks: Decimal | None = Field(None, ge=0, max_digits=6, decimal_places=2)
    feedback: str | None = Field(None, max_length=5000)


@router.post("/submissions/{submission_id}/grade", tags=["homework"])
def grade_work(submission_id: int, body: Feedback, ctx: Ctx = User):
    ctx.need("homework", "edit")
    row = ctx.get(m.Submission, submission_id, lock=True)
    if body.marks is not None and body.marks > ctx.db.get(m.Assignment, row.assignment_id).max_marks:
        raise HTTPException(422, "That is more than the maximum marks.")
    row.marks, row.feedback = body.marks, body.feedback
    ctx.log("grade", "submissions", row.id)
    ctx.db.commit()
    return with_labels(ctx.db, [row])[0]


class CopyWork(BaseModel):
    section_id: int
    due_at: datetime


@router.post("/assignments/{assignment_id}/copy", status_code=201, tags=["homework"])
def copy_work(assignment_id: int, body: CopyWork, ctx: Ctx = User):
    """Set the same homework for another class or a later date."""
    staff_only(ctx)
    ctx.need("homework", "create")
    old = ctx.get(m.Assignment, assignment_id)
    ctx.get(m.Section, body.section_id)
    due = body.due_at if body.due_at.tzinfo else body.due_at.replace(tzinfo=ctx.now_local.tzinfo)
    if due <= m.now():
        raise HTTPException(422, "Choose a deadline in the future.")
    new = m.Assignment(school_id=old.school_id, title=old.title, section_id=body.section_id, subject_id=old.subject_id,
                       due_at=due, max_marks=old.max_marks, instructions=old.instructions, file_id=old.file_id)
    ctx.db.add(new)
    ctx.db.flush()
    if ctx.db.scalar(scoped(ctx, m.Assignment).where(m.Assignment.id == new.id)) is None:
        ctx.db.rollback()
        raise HTTPException(403, "You don't teach this subject in that class.")
    ctx.log("copy", "assignments", new.id, {"from": old.id})
    ctx.db.commit()
    return with_labels(ctx.db, [new])[0]
