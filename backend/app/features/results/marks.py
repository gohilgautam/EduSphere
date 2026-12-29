"""Entering and publishing marks."""
from decimal import Decimal

from fastapi import APIRouter, HTTPException
from pydantic import BaseModel, Field
from sqlalchemy import or_, select

from ... import models as m
from ...core.guards import User
from ...core.security import Ctx
from ...records.fields import with_labels

router = APIRouter()


@router.get("/papers/{paper_id}/marks", tags=["exams"])
def paper_marks(paper_id: int, ctx: Ctx = User):
    if ctx.role in ("student", "parent") or not (ctx.can("results", "edit") or ctx.can("examinations", "approve")):
        raise HTTPException(403, "Your role doesn't have permission to do this.")
    paper = ctx.get(m.ExamPaper, paper_id)
    M = m.Mark
    marks = {k.student_id: k for k in ctx.db.scalars(select(M).where(M.paper_id == paper.id))}
    St = m.Student
    students = ctx.db.scalars(select(St).where(or_(St.id.in_(marks), (St.section_id == paper.section_id)
                                                   & (St.status == "active"))).order_by(St.full_name))
    return {"paper": with_labels(ctx.db, [paper])[0], "students": [
        {"id": st.id, "name": st.full_name, "number": st.admission_no,
         "marks": float(k.marks) if (k := marks.get(st.id)) and k.marks is not None else None,
         "absent": bool(k and k.absent), "remark": k.remark if k else None} for st in students]}


class MarkEntry(BaseModel):
    id: int
    marks: Decimal | None = Field(None, ge=0, max_digits=6, decimal_places=2)
    absent: bool = False
    remark: str | None = Field(None, max_length=200)


class MarkSheet(BaseModel):
    entries: list[MarkEntry] = Field(max_length=500)
    submit: bool = False


@router.put("/papers/{paper_id}/marks", tags=["exams"])
def save_marks(paper_id: int, body: MarkSheet, ctx: Ctx = User):
    ctx.need("results", "edit")
    paper = ctx.get(m.ExamPaper, paper_id, lock=True)
    if paper.status not in ("draft", "rejected"):
        raise HTTPException(409, f"These marks are {paper.status}, so they can't be changed.")
    St, M = m.Student, m.Mark
    members = set(ctx.db.scalars(select(St.id).where(St.section_id == paper.section_id, St.status == "active")))
    existing = {k.student_id: k for k in ctx.db.scalars(select(M).where(M.paper_id == paper.id))}
    changes = {}
    for e in body.entries:
        if e.id not in members and e.id not in existing:
            raise HTTPException(422, "That list includes someone who isn't in this class.")
        if e.marks is not None and e.marks > paper.max_marks:
            raise HTTPException(422, f"Marks can't be higher than {paper.max_marks}.")
        row = existing.get(e.id)
        value = None if e.absent else e.marks
        if row is None:
            row = existing[e.id] = M(school_id=paper.school_id, paper_id=paper.id, student_id=e.id)
            ctx.db.add(row)
        if row.marks != value:
            changes[str(e.id)] = [str(row.marks), str(value)]
        row.marks, row.absent, row.remark = value, e.absent, e.remark
    if body.submit:
        if missing := [i for i in members if i not in existing or
                       (existing[i].marks is None and not existing[i].absent)]:
            raise HTTPException(422, f"{len(missing)} students still need marks or an absence.")
        paper.status = "submitted"
    ctx.log("marks submitted" if body.submit else "marks saved", "exam_papers", paper.id, changes)
    ctx.db.commit()
    return {"status": paper.status}


@router.post("/papers/{paper_id}/publish", tags=["exams"])
def publish(paper_id: int, ctx: Ctx = User):
    ctx.need("results", "approve")
    paper = ctx.get(m.ExamPaper, paper_id, lock=True)
    if paper.status != "approved":
        raise HTTPException(409, "Approve these marks before publishing them.")
    paper.status = "published"
    ctx.log("publish", "exam_papers", paper.id)
    ctx.db.commit()
    return {"status": paper.status}
