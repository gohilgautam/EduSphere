"""Signing consent forms."""
from typing import Literal

from fastapi import APIRouter, HTTPException
from pydantic import BaseModel, Field
from sqlalchemy import select

from ... import models as m
from ...core.guards import User, staff_only
from ...core.scope import my_students, scoped
from ...core.security import Ctx

router = APIRouter()


@router.get("/consent", tags=["consent"])
def consent_forms(ctx: Ctx = User):
    """A parent's forms, one line for each child it covers."""
    if ctx.role != "parent":
        raise HTTPException(403, "This page is for parents.")
    ctx.need("consent")
    children = ctx.db.scalars(select(m.Student).where(m.Student.id.in_(my_students(ctx)),
                                                      m.Student.status == "active").order_by(m.Student.full_name)).all()
    forms = ctx.db.scalars(scoped(ctx, m.ConsentForm).order_by(m.ConsentForm.due_on.desc()).limit(100)).all()
    R = m.ConsentReply
    replies = {(r.form_id, r.student_id): r for r in ctx.db.scalars(select(R).where(
        R.student_id.in_([c.id for c in children])))}
    return [{"id": f.id, "title": f.title, "details": f.details, "due_on": f.due_on, "open": f.due_on >= ctx.today,
             "student_id": c.id, "student": c.full_name, "answer": r.answer if r else None,
             "signed_name": r.signed_name if r else None}
            for f in forms for c in children if f.section_id in (None, c.section_id)
            for r in [replies.get((f.id, c.id))]]


class Consent(BaseModel):
    student_id: int
    answer: Literal["agreed", "declined"]
    signed_name: str = Field(min_length=2, max_length=120, pattern=r"\S")


@router.post("/consent/{form_id}/reply", tags=["consent"])
def sign_form(form_id: int, body: Consent, ctx: Ctx = User):
    if ctx.role != "parent":
        raise HTTPException(403, "Only parents can sign.")
    ctx.need("consent", "create")
    form, child = ctx.get(m.ConsentForm, form_id, lock=True), ctx.get(m.Student, body.student_id)
    if form.section_id not in (None, child.section_id):
        raise HTTPException(422, f"This form isn't for {child.full_name}.")
    if form.due_on < ctx.today:
        raise HTTPException(409, "The last day to answer has passed.")
    R = m.ConsentReply
    row = ctx.db.scalar(select(R).where(R.form_id == form.id, R.student_id == child.id))
    if row is None:
        row = R(school_id=form.school_id, form_id=form.id, student_id=child.id)
        ctx.db.add(row)
    row.answer, row.signed_name, row.created_by_id = body.answer, body.signed_name.strip(), ctx.user.id
    ctx.log("sign", "consent_forms", form.id, {"student": child.id, "answer": body.answer})
    ctx.db.commit()
    return {"answer": row.answer}


@router.get("/consent/{form_id}/replies", tags=["consent"])
def form_replies(form_id: int, ctx: Ctx = User):
    """Every student the form covers, with their family's answer or none yet."""
    staff_only(ctx)
    ctx.need("consent")
    form = ctx.get(m.ConsentForm, form_id)
    stmt = scoped(ctx, m.Student).where(m.Student.status == "active").order_by(m.Student.full_name)
    if form.section_id:
        stmt = stmt.where(m.Student.section_id == form.section_id)
    replies = {r.student_id: r for r in ctx.db.scalars(select(m.ConsentReply).where(
        m.ConsentReply.form_id == form.id))}
    return [{"id": s.id, "name": s.full_name, "number": s.admission_no,
             "answer": r.answer if r else None, "signed_name": r.signed_name if r else None}
            for s in ctx.db.scalars(stmt) for r in [replies.get(s.id)]]
