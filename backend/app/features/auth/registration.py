"""Registering with a school code."""
from datetime import timedelta
from typing import Literal

from fastapi import APIRouter, Depends, HTTPException, Request
from pydantic import BaseModel, Field
from sqlalchemy import func, select
from sqlalchemy.orm import Session

from ... import models as m
from ...core.db import get_db
from ...core.security import audit, client_ip, hash_password
from .passwords import Password

router = APIRouter(prefix="/auth", tags=["sign-in"])


class Register(BaseModel):
    school_code: str = Field(max_length=20)
    full_name: str = Field(min_length=2, max_length=120)
    username: str = Field(min_length=3, max_length=60, pattern=r"^[A-Za-z0-9._@-]+$")
    email: str = Field("", max_length=200)
    phone: str = Field("", max_length=20)
    password: str = Password
    role: Literal["student", "parent", "teacher"]
    class_id: int | None = None
    student_no: str = Field("", max_length=30)


class ChildCheck(BaseModel):
    school_code: str = Field(max_length=20)
    class_id: int
    student_no: str = Field(max_length=30)


CHILD_TRIES = 10  # wrong grade and student ID pairs from one address in an hour


def _school_by_code(db, code) -> m.School:
    school = db.scalar(select(m.School).where(func.lower(m.School.code) == code.strip().lower(), m.School.is_active))
    if school is None:
        raise HTTPException(422, "No school uses that code.")
    return school


def _find_child(db, school, class_id, student_no, ip) -> m.Student:
    """The active student with this ID in this grade. The answer never says which part was wrong, or who it is."""
    L, wrong = m.AuditLog, "child check failed"
    if db.scalar(select(func.count()).where(L.action == wrong, L.ip == ip,
                                            L.created_at > m.now() - timedelta(hours=1))) >= CHILD_TRIES:
        raise HTTPException(429, "Too many wrong tries. Wait an hour, or ask the school office for help.")
    found = db.scalar(select(m.Student).join(m.Section, m.Section.id == m.Student.section_id).where(
        m.Student.school_id == school.id, m.Student.status == "active", m.Section.class_id == class_id,
        func.lower(m.Student.admission_no) == student_no.strip().lower()))
    if found is None:
        audit(db, None, wrong, ip, school_id=school.id)
        db.commit()
        raise HTTPException(422, "That grade and student ID don't match. Check your child's ID card or ask the school office.")
    return found


@router.get("/school")
def school_to_join(code: str, db: Session = Depends(get_db)):
    """The school a code belongs to, and its grades, for the registration form."""
    school, C = _school_by_code(db, code), m.SchoolClass
    rows = db.execute(select(C.id, C.name, m.Branch.name).outerjoin(m.Branch, m.Branch.id == C.branch_id)
                      .where(C.school_id == school.id).order_by(C.level, C.name, C.id)).all()
    names = [name for _, name, _ in rows]
    return {"name": school.name, "grades": [
        {"id": i, "name": f"{name}, {branch}" if branch and names.count(name) > 1 else name} for i, name, branch in rows]}


@router.post("/register/child", status_code=204)
def check_child(body: ChildCheck, request: Request, db: Session = Depends(get_db)):
    """Tell a parent early that the grade and student ID match, before they fill in the rest."""
    _find_child(db, _school_by_code(db, body.school_code), body.class_id, body.student_no, client_ip(request))


@router.post("/register", status_code=201)
def register(body: Register, request: Request, db: Session = Depends(get_db)):
    school, student = _school_by_code(db, body.school_code), None
    if body.role == "parent":
        if body.class_id is None or not body.student_no.strip():
            raise HTTPException(422, "Choose your child's grade and enter their student ID.")
        student = _find_child(db, school, body.class_id, body.student_no, client_ip(request))
    username = body.username.strip().lower()
    if db.scalar(select(m.User.id).where(m.User.username == username)):
        raise HTTPException(409, "That username is taken.")
    user = m.User(school_id=school.id, username=username, full_name=body.full_name.strip(), role=body.role,
                  email=body.email.strip().lower() or None, phone=body.phone.strip() or None, status="pending",
                  password_hash=hash_password(body.password))
    db.add(user)
    db.flush()
    if student:
        db.add(m.ChildClaim(school_id=school.id, user_id=user.id, student_id=student.id))
    audit(db, user, "register", client_ip(request))
    db.commit()
    return {"message": "Registered. The school will check your details and activate the account."}
