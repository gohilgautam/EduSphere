"""Enrolling an approved applicant."""
from fastapi import APIRouter, HTTPException
from pydantic import BaseModel, Field

from ... import models as m
from ...core.guards import User
from ...core.security import Ctx
from ..students.routes import _room_in

router = APIRouter()


class Enroll(BaseModel):
    section_id: int
    admission_no: str = Field(min_length=1, max_length=30)


@router.post("/applications/{app_id}/enroll", status_code=201, tags=["students"])
def enroll(app_id: int, body: Enroll, ctx: Ctx = User):
    ctx.need("admissions", "create")
    app = ctx.get(m.Application, app_id, lock=True)
    if app.status != "approved":
        raise HTTPException(409, "Approve the application before enrolling the student.")
    section = ctx.get(m.Section, body.section_id, lock=True)
    _room_in(ctx, section, 1)
    student = m.Student(school_id=app.school_id, admission_no=body.admission_no, full_name=app.applicant_name,
                        section_id=section.id, branch_id=ctx.db.get(m.SchoolClass, section.class_id).branch_id,
                        date_of_birth=app.date_of_birth, gender=app.gender, admitted_on=ctx.today, status="active")
    ctx.db.add(student)
    ctx.db.flush()
    ctx.db.add(m.Guardian(school_id=app.school_id, student_id=student.id, name=app.guardian_name,
                          phone=app.guardian_phone, email=app.guardian_email, relationship="guardian"))
    app.status = "enrolled"
    ctx.log("enroll", "students", student.id)
    ctx.db.commit()
    return {"id": student.id}
