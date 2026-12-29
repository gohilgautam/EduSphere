"""Register a person: an account and the record that goes with its role, in one step."""
from datetime import date
from typing import Literal

from fastapi import APIRouter, HTTPException
from pydantic import BaseModel, Field
from sqlalchemy import or_, select

from ... import models as m
from ...core.guards import User
from ...core.security import Ctx, hash_password
from ...records.fields import label
from ...records.registry import RESOURCES
from ...records.saving import save
from .accounts import _link

router = APIRouter()


def _free(model):
    """Current students or staff who don't have an account yet."""
    return select(model).where(model.status == "active", model.user_id.is_(None))


REGISTER_LISTS = {"children": lambda: select(m.Student).where(m.Student.status == "active"),
                  "students": lambda: _free(m.Student), "staff": lambda: _free(m.Staff),
                  "sections": lambda: select(m.Section),
                  "class-teacher": lambda: select(m.Section).where(m.Section.class_teacher_id.is_(None)),
                  "hostels": lambda: select(m.Hostel).where(m.Hostel.warden_id.is_(None))}


@router.get("/register/{kind}", tags=["accounts"])
def register_choices(kind: Literal[tuple(REGISTER_LISTS)], q: str | None = None,  # type: ignore[valid-type]
                     ctx: Ctx = User):
    """Names to choose from while registering someone, for people who can't open those lists themselves."""
    ctx.need("users", "create")
    stmt = REGISTER_LISTS[kind]()
    M = stmt.column_descriptions[0]["entity"]
    names = [getattr(M, f) for f in getattr(M, "__label__", ("name",))]
    if q:
        stmt = stmt.where(or_(*[c.icontains(q, autoescape=True) for c in names]))
    rows = ctx.db.scalars(stmt.where(M.school_id == ctx.need_school()).order_by(names[0], M.id).limit(50))
    return [{"id": r.id, "label": label(r)} for r in rows]


class Person(BaseModel):
    model_config = {"extra": "forbid"}
    role: Literal[tuple(r for r in m.ROLES if r != "super_admin")]  # type: ignore[valid-type]
    username: str = Field(min_length=3, max_length=60, pattern=r"^[A-Za-z0-9._@-]+$")
    password: str | None = Field(None, min_length=10, max_length=200)
    record_id: int | None = None  # a student or staff member who is already in the lists
    full_name: str | None = Field(None, max_length=120)
    email: str | None = Field(None, max_length=200, pattern=r"^[^@\s]+@[^@\s]+\.[^@\s]+$")
    phone: str | None = Field(None, max_length=20)
    # Students
    admission_no: str | None = Field(None, max_length=30)
    section_id: int | None = None
    date_of_birth: date | None = None
    gender: Literal[m.GENDERS] | None = None  # type: ignore[valid-type]
    blood_group: str | None = Field(None, max_length=5)
    address: str | None = Field(None, max_length=1000)
    admitted_on: date | None = None
    # Parents
    student_id: int | None = None
    relationship: Literal["mother", "father", "guardian", "other"] | None = None
    # Staff
    employee_no: str | None = Field(None, max_length=30)
    position: str | None = Field(None, max_length=80)
    department: str | None = Field(None, max_length=80)
    joined_on: date | None = None
    class_section_id: int | None = None
    hostel_id: int | None = None


ACCOUNT = {"role", "username", "password", "full_name", "email", "phone"}
STUDENT = {"admission_no", "section_id", "date_of_birth", "gender", "blood_group", "address", "admitted_on"}
STAFF = {"employee_no", "position", "department", "joined_on"}


def _role_fields(role) -> tuple[set, set]:
    """What the form for a role may contain, and what it must contain, besides the account itself."""
    if role == "school_admin":
        return set(), set()
    if role == "parent":
        return {"student_id", "relationship"}, {"student_id"}
    if role == "student":
        return STUDENT | {"record_id"}, {"admission_no", "section_id"}
    extra = {"teacher": {"class_section_id"}, "hostel_warden": {"hostel_id"}}.get(role, set())
    return STAFF | extra | {"record_id"}, {"employee_no", "position"}


@router.post("/register", status_code=201, tags=["accounts"])
def register_person(body: Person, ctx: Ctx = User):
    ctx.need("users", "create")
    school_id, db = ctx.need_school(), ctx.db
    data = {k: v.strip() if isinstance(v, str) and k != "password" else v
            for k, v in body.model_dump(exclude_none=True).items()}
    data = {k: v for k, v in data.items() if v != ""}
    allowed, must = _role_fields(body.role)
    role_name = body.role.replace("_", " ")
    if wrong := data.keys() - ACCOUNT - allowed:
        raise HTTPException(422, f"{min(wrong).removesuffix('_id').replace('_', ' ').capitalize()} "
                                 f"isn't used for the role {role_name}.")
    M = m.Student if body.role == "student" else m.Staff
    if body.record_id:
        found = db.scalar(select(M).where(M.id == body.record_id, M.school_id == school_id))
        if found is None:
            raise HTTPException(404, "Record not found.")
        if data.keys() & (STUDENT | STAFF):
            raise HTTPException(422, "Change those details on the person's own record.")
        for f in ("full_name", "email", "phone"):  # students have no email of their own
            data.setdefault(f, getattr(found, f, None))
        must = set()
    for f in sorted(must | {"full_name"}):
        if not data.get(f):
            raise HTTPException(422, f"{f.removesuffix('_id').replace('_', ' ').capitalize()} is required.")
    username = data["username"].lower()
    if db.scalar(select(m.User.id).where(m.User.username == username)):
        raise HTTPException(409, "That username is taken.")

    user = save(ctx, RESOURCES["users"], m.User(), {k: data.get(k) for k in ACCOUNT - {"password"}})
    if body.password:
        user.password_hash = hash_password(body.password)
    person = {k: data.get(k) for k in ("full_name", "phone")} | {"user_id": user.id}
    if body.record_id:
        _link(ctx, user, body.record_id)
    elif body.role == "student":
        save(ctx, RESOURCES["students"], m.Student(), person | {k: data[k] for k in STUDENT & data.keys()})
    elif body.role == "parent":
        child = db.scalar(select(m.Student).where(m.Student.id == body.student_id, m.Student.school_id == school_id))
        if child is None:
            raise HTTPException(404, "Record not found.")
        save(ctx, RESOURCES["guardians"], m.Guardian(), {
            "student_id": child.id, "name": user.full_name, "phone": user.phone, "email": user.email,
            "user_id": user.id, "relationship": body.relationship or "guardian"})
    elif body.role != "school_admin":
        save(ctx, RESOURCES["staff"], m.Staff(),
             person | {"email": user.email} | {k: data[k] for k in STAFF & data.keys()})
    if body.class_section_id:
        room = db.scalar(select(m.Section).where(m.Section.id == body.class_section_id,
                                                 m.Section.school_id == school_id).with_for_update())
        if room is None or room.class_teacher_id:
            raise HTTPException(409, "That section already has a class teacher.")
        room.class_teacher_id = db.scalar(select(m.Staff.id).where(m.Staff.user_id == user.id))
    if body.hostel_id:
        hostel = db.scalar(select(m.Hostel).where(m.Hostel.id == body.hostel_id,
                                                  m.Hostel.school_id == school_id).with_for_update())
        if hostel is None or hostel.warden_id:
            raise HTTPException(409, "That hostel already has a warden.")
        hostel.warden_id = user.id
    db.commit()
    return {"id": user.id, "username": user.username, "role": user.role}
