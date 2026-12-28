"""School workflows that are more than saving one record."""
import hashlib
import hmac
import secrets
from calendar import monthrange
from datetime import date, datetime, timedelta
from decimal import Decimal
from typing import Literal

import httpx
from fastapi import APIRouter, BackgroundTasks, Depends, Header, HTTPException, UploadFile
from fastapi.responses import Response
from pydantic import BaseModel, Field
from sqlalchemy import case, delete, func, or_, select

from . import backup, models as m
from .access import (ACTIONS, DEFAULTS, LETTER, MODULES, PERSONAL, PLATFORM_ONLY, PORTALS,
                     my_residents, my_staff, my_students, scoped, taught_sections)
from .auth import end_sessions, reset_link
from .config import get_settings
from .crud import field_specs, label, save, with_labels
from .db import Session, SessionLocal, get_db
from .messaging import try_send
from .notices import parents_of, tell
from .pictures import photos
from .resources import RESOURCES, _user, may_add, offer_copies, settle, visible
from .security import Ctx, get_ctx, hash_password

router = APIRouter()
User = Depends(get_ctx)
CENT = Decimal("0.01")


# --- App description ------------------------------------------------------------------------------
@router.get("/meta", tags=["app"])
def meta(ctx: Ctx = User):
    """Everything the interface needs: who you are, your modules, and the fields of each list."""
    modules = []
    for mod in MODULES.values():
        actions = [name for name in LETTER if ctx.can(mod.key, name)] if mod.key not in PERSONAL else ["view"]
        if "view" not in actions:
            continue
        lists = [{"key": r.key, "title": r.title, "tab": r.tab, "write": r.write if may_add(ctx, r) else r.write.replace("c", ""),
                  "search": bool(r.search),
                  "approval": r.approval.waiting if r.approval else None, "fields": field_specs(r.model)}
                 for r in RESOURCES.values() if r.module == mod.key and visible(ctx, r)]
        modules.append({"no": mod.no, "key": mod.key, "title": mod.title, "area": mod.area, "about": mod.about,
                        "personal": mod.key in PERSONAL, "actions": actions, "lists": lists})
    s = ctx.school
    school = s and {"id": s.id, "name": s.name, "code": s.code, "currency": s.currency, "timezone": s.timezone,
                    "brand_color": s.brand_color, "logo_url": s.logo_url}
    schools = [{"id": i, "name": n} for i, n in ctx.db.execute(
        select(m.School.id, m.School.name).order_by(m.School.name))] if ctx.role == "super_admin" else []
    cfg = get_settings()
    return {"user": {"id": ctx.user.id, "name": ctx.user.full_name, "username": ctx.user.username, "role": ctx.role,
                     "photo": photos(ctx.db, [ctx.user.id]).get(ctx.user.id)},
            "school": school, "schools": schools, "modules": modules, "today": ctx.today,
            "channels": cfg.channels, "online_payments": bool(cfg.razorpay_key_id and cfg.razorpay_key_secret),
            "unread_chats": ctx.db.scalar(select(func.count()).where(m.ChatMessage.recipient_id == ctx.user.id,
                                                                     m.ChatMessage.read_at.is_(None))),
            "unread": ctx.db.scalar(select(func.count()).where(m.Delivery.user_id == ctx.user.id,
                                                               m.Delivery.read_at.is_(None)))}


def _count(ctx, model, *where):
    return ctx.db.scalar(select(func.count()).select_from(scoped(ctx, model).where(*where).subquery()))


@router.get("/dashboard", tags=["app"])
def dashboard(ctx: Ctx = User):
    ctx.need("dashboard")
    db, today = ctx.db, ctx.today
    if ctx.school_id is None:
        return {"stats": [{"label": "Schools", "value": _count(ctx, m.School)},
                          {"label": "Accounts", "value": _count(ctx, m.User)}],
                "tasks": [{"module": "registration", "count": n, "text": "accounts to activate"}]
                if (n := _count(ctx, m.User, m.User.status == "pending")) else [], "attendance": []}
    stats, tasks, attendance = [], [], []
    if ctx.can("students"):
        stats.append({"label": "Active students", "value": _count(ctx, m.Student, m.Student.status == "active"),
                      "module": "students"})
    if ctx.can("staff"):
        stats.append({"label": "Active staff", "value": _count(ctx, m.Staff, m.Staff.status == "active"),
                      "module": "staff"})
    if ctx.can("student_attendance"):
        A = m.StudentAttendance
        rows = db.execute(select(A.date, func.count(), func.sum(case((A.status.in_(("present", "late")), 1), else_=0)))
                          .where(A.school_id == ctx.school_id, A.date > today - timedelta(days=14), A.date <= today)
                          .group_by(A.date).order_by(A.date)).all()
        attendance = [{"date": d, "marked": n, "present": int(p)} for d, n, p in rows]
        now = next((a for a in attendance if a["date"] == today), None)
        stats.append({"label": "Present today", "module": "student_attendance",
                      "value": f"{round(100 * now['present'] / now['marked'])}%" if now else "Not marked"})
    if ctx.can("fees"):
        I = m.Invoice
        due = I.amount - I.discount - I.paid
        total, late = db.execute(select(func.coalesce(func.sum(due), 0), func.coalesce(
            func.sum(case((I.due_date < today, due), else_=0)), 0)).where(I.school_id == ctx.school_id,
                                                                         I.status != "paid")).one()
        stats += [{"label": "Fees outstanding", "value": float(total), "money": True, "module": "fees"},
                  {"label": "Fees overdue", "value": float(late), "money": True, "module": "fees"}]
    waiting = [("admissions", m.Application, "pending", "applications to review"),
               ("leave", m.LeaveRequest, "pending", "leave requests to decide"),
               ("examinations", m.ExamPaper, "submitted", "mark sheets to approve"),
               ("payroll", m.Payslip, "pending", "payslips to approve"),
               ("registration", m.User, "pending", "accounts to activate")]
    for module, model, status, text in waiting:
        if ctx.can(module, "approve") and (n := _count(ctx, model, model.status == status)):
            tasks.append({"module": module, "count": n, "text": text})
    if ctx.can("library", "edit") and (n := _count(ctx, m.Loan, m.Loan.returned_on.is_(None), m.Loan.due_on < today)):
        tasks.append({"module": "library", "count": n, "text": "books overdue"})
    if ctx.can("inventory", "edit") and (n := _count(ctx, m.Item, m.Item.quantity <= m.Item.reorder_level)):
        tasks.append({"module": "inventory", "count": n, "text": "items to reorder"})
    return {"stats": stats, "tasks": tasks, "attendance": attendance}


# --- Accounts, permissions and sign-in levels -----------------------------------------------------
def _target(ctx, user_id) -> m.User:
    """An account this user may administer. Only super administrators can touch administrator accounts."""
    user = ctx.get(m.User, user_id, lock=True)
    _user(ctx, user, {})
    return user


def _record_model(user):
    """What an account can be linked to: a parent's child, a student's own record, or a staff record."""
    if user.role == "super_admin":
        raise HTTPException(422, "A super administrator doesn't have a school record.")
    return m.Student if user.role in ("student", "parent") else m.Staff


def _link(ctx, user, record_id) -> None:
    """Connect an account to a record in the same school. This decides what the person can see."""
    M = _record_model(user)
    row = ctx.db.scalar(select(M).where(M.id == record_id, M.school_id == user.school_id).with_for_update())
    if row is None:
        raise HTTPException(404, "Record not found.")
    if user.role == "parent":
        G = m.Guardian
        if ctx.db.scalar(select(G.id).where(G.user_id == user.id, G.student_id == row.id)):
            raise HTTPException(409, "This parent is already linked to that child.")
        ctx.db.add(G(school_id=user.school_id, student_id=row.id, name=user.full_name, phone=user.phone,
                     email=user.email, user_id=user.id, relationship="guardian"))
        return
    if row.user_id:
        raise HTTPException(409, "That student already has an account." if M is m.Student
                            else "That staff member already has an account.")
    if ctx.db.scalar(select(M.id).where(M.user_id == user.id)):
        raise HTTPException(409, "This account is already linked to a record.")
    row.user_id = user.id


@router.get("/users/{user_id}/records", tags=["accounts"])
def linkable_records(user_id: int, q: str | None = None, ctx: Ctx = User):
    """Names an account could be linked to. Super administrators can't open student lists, so this gives names only."""
    if not ctx.can("users", "edit"):
        ctx.need("registration", "approve")
    user = ctx.get(m.User, user_id)
    M = _record_model(user)
    stmt = select(M).where(M.school_id == user.school_id, M.status == "active")
    if user.role != "parent":
        stmt = stmt.where(M.user_id.is_(None))
    if q:
        stmt = stmt.where(or_(*[getattr(M, f).icontains(q, autoescape=True) for f in M.__label__]))
    return [{"id": r.id, "label": label(r)} for r in ctx.db.scalars(stmt.order_by(M.full_name).limit(50))]


class LinkRecord(BaseModel):
    record_id: int


# --- Register a person: an account and the record that goes with its role, in one step -------------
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


@router.post("/users/{user_id}/link", status_code=204, tags=["accounts"])
def link_record(user_id: int, body: LinkRecord, ctx: Ctx = User):
    ctx.need("users", "edit")
    user = _target(ctx, user_id)
    _link(ctx, user, body.record_id)
    ctx.log("account linked", "users", user.id, {"record": body.record_id})
    ctx.db.commit()


@router.post("/users/{user_id}/{op}", tags=["accounts"])
def account_op(user_id: int, op: Literal["reset-link", "unlock", "disable", "enable"],
               ctx: Ctx = User):
    ctx.need("login_protection" if op == "unlock" else "users", "edit")
    user, result = _target(ctx, user_id), {}
    if user.id == ctx.user.id and op != "unlock":
        raise HTTPException(409, "Use My profile to change your own sign-in.")
    if op == "reset-link":
        if user.status != "active":
            raise HTTPException(409, "Activate this account first.")
        result = {"link": reset_link(ctx.db, user, 24 * 60)}
    elif op == "unlock":
        user.failed_attempts, user.locked_until = 0, None
    elif op == "disable":
        user.status = "disabled"
        end_sessions(ctx.db, user.id)
    elif op == "enable":
        if user.status != "disabled":
            raise HTTPException(409, "This account isn't disabled.")
        user.status = "active"
    ctx.log(op.replace("-", " "), "users", user.id)
    ctx.db.commit()
    return result


class SetPassword(BaseModel):
    password: str = Field(min_length=10, max_length=200)


@router.put("/users/{user_id}/password", status_code=204, tags=["accounts"])
def set_password(user_id: int, body: SetPassword, ctx: Ctx = User):
    """Give someone a new password. It also unlocks the account and signs them out everywhere."""
    ctx.need("users", "edit")
    user = _target(ctx, user_id)
    if user.id == ctx.user.id:
        raise HTTPException(409, "Use My profile to change your own password.")
    user.password_hash = hash_password(body.password)
    user.failed_attempts, user.locked_until = 0, None
    end_sessions(ctx.db, user.id)
    ctx.log("password set by admin", "users", user.id)
    ctx.db.commit()


@router.get("/registrations", tags=["accounts"])
def registrations(ctx: Ctx = User):
    ctx.need("registration")
    rows = ctx.db.scalars(scoped(ctx, m.User).where(m.User.status == "pending").order_by(m.User.id)).all()
    claims = dict(ctx.db.execute(select(m.ChildClaim.user_id, m.Student).join(
        m.Student, m.Student.id == m.ChildClaim.student_id).where(m.ChildClaim.user_id.in_([u.id for u in rows]))).all())
    return [row | {"child": {"id": c.id, "label": label(c)} if (c := claims.get(row["id"])) else None}
            for row in with_labels(ctx.db, rows)]


class Activation(BaseModel):
    role: Literal[tuple(r for r in m.ROLES if r != "super_admin")]  # type: ignore[valid-type]
    student_id: int | None = None
    staff_id: int | None = None


@router.post("/registrations/{user_id}/{decision}", tags=["accounts"])
def activate(user_id: int, decision: Literal["approve", "reject"], body: Activation, ctx: Ctx = User):
    """Activate an account and link it to the right student or staff record."""
    ctx.need("registration", decision)
    user = _target(ctx, user_id)
    if user.status != "pending":
        raise HTTPException(409, f"This account is already {user.status}.")
    if decision == "approve":
        old, user.role = user.role, body.role
        _user(ctx, user, {"role": old} if old != user.role else {})
        record_id = body.student_id if user.role in ("student", "parent") else body.staff_id
        if record_id:
            _link(ctx, user, record_id)
    ctx.db.execute(delete(m.ChildClaim).where(m.ChildClaim.user_id == user.id))
    user.status = "active" if decision == "approve" else "rejected"
    ctx.log("activate" if decision == "approve" else "reject registration", "users", user.id, {"role": user.role})
    ctx.db.commit()
    return {"status": user.status}


@router.get("/locked-accounts", tags=["accounts"])
def locked_accounts(ctx: Ctx = User):
    ctx.need("login_protection")
    U = m.User
    rows = ctx.db.scalars(scoped(ctx, U).where(U.failed_attempts > 0).order_by(U.failed_attempts.desc())).all()
    return [{"id": u.id, "name": u.full_name, "username": u.username, "failed_attempts": u.failed_attempts,
             "locked_until": u.locked_until if u.locked_until and u.locked_until > m.now() else None} for u in rows]


GRANTABLE = [k for k in MODULES if k not in PERSONAL and k not in PORTALS and k not in PLATFORM_ONLY]
SCHOOL_ROLES = [r for r in m.ROLES if r != "super_admin"]


@router.get("/permissions", tags=["accounts"])
def permissions(ctx: Ctx = User):
    ctx.need("rbac")
    ctx.need_school()
    grid = {r: {k: DEFAULTS[r].get(k, "") for k in GRANTABLE} for r in SCHOOL_ROLES}
    for p in ctx.db.scalars(select(m.RolePermission).where(m.RolePermission.school_id == ctx.school_id)):
        if p.role in grid and p.module in grid[p.role]:
            grid[p.role][p.module] = p.actions
    return {"actions": ACTIONS, "modules": [{"key": k, "title": MODULES[k].title, "area": MODULES[k].area}
                                            for k in GRANTABLE], "grid": grid}


class Grant(BaseModel):
    role: Literal[tuple(SCHOOL_ROLES)]  # type: ignore[valid-type]
    module: Literal[tuple(GRANTABLE)]  # type: ignore[valid-type]
    actions: str = Field(max_length=10)


@router.put("/permissions", tags=["accounts"])
def set_permission(body: Grant, ctx: Ctx = User):
    ctx.need("rbac", "manage permissions")
    school_id = ctx.need_school()
    if set(body.actions) - set(ACTIONS):
        raise HTTPException(422, "Unknown action.")
    if body.role == ctx.role or (body.role == "school_admin" and ctx.role != "super_admin"):
        raise HTTPException(403, "You can't change permissions for your own role or for administrators.")
    P = m.RolePermission
    row = ctx.db.scalar(select(P).where(P.school_id == school_id, P.role == body.role, P.module == body.module))
    old = row.actions if row else DEFAULTS[body.role].get(body.module, "")
    added = set(body.actions) - set(old)
    if ctx.role != "super_admin" and any(not ctx.can(body.module, ACTIONS[a]) for a in added):
        raise HTTPException(403, "You can only grant permissions that you have yourself.")
    if row is None:
        row = P(school_id=school_id, role=body.role, module=body.module)
        ctx.db.add(row)
    row.actions = "".join(a for a in ACTIONS if a in body.actions)
    ctx.log("permission change", "role_permissions", None, {f"{body.role}/{body.module}": [old, row.actions]})
    ctx.db.commit()
    return {"actions": row.actions}


# --- Students -------------------------------------------------------------------------------------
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


def _room_in(ctx, section, adding):
    n = ctx.db.scalar(select(func.count()).where(m.Student.section_id == section.id, m.Student.status == "active"))
    if n + adding > section.capacity:
        raise HTTPException(409, f"{section.name} has {max(section.capacity - n, 0)} free places.")


class Move(BaseModel):
    kind: Literal["promotion", "section change", "transfer", "withdrawal", "graduation"]
    student_ids: list[int] = Field(min_length=1, max_length=500)
    to_section_id: int | None = None
    note: str | None = Field(None, max_length=300)


@router.post("/students/move", tags=["students"])
def move_students(body: Move, ctx: Ctx = User):
    ctx.need("promotion", "create")
    leaving = {"transfer": "transferred", "withdrawal": "withdrawn", "graduation": "graduated"}.get(body.kind)
    section = None
    if not leaving:
        if not body.to_section_id:
            raise HTTPException(422, "Choose the new section.")
        section = ctx.get(m.Section, body.to_section_id, lock=True)
    ids = set(body.student_ids)
    students = ctx.db.scalars(scoped(ctx, m.Student).where(m.Student.id.in_(ids), m.Student.status == "active")
                              .with_for_update(of=m.Student)).all()
    if len(students) != len(ids):
        raise HTTPException(404, "Some of those students aren't active or weren't found.")
    if section:
        students = [st for st in students if st.section_id != section.id]
        _room_in(ctx, section, len(students))
    for st in students:
        ctx.db.add(m.StudentMovement(school_id=st.school_id, student_id=st.id, kind=body.kind, date=ctx.today,
                                     from_section_id=st.section_id, to_section_id=section.id if section else None,
                                     note=body.note))
        if section:
            st.section_id = section.id
        else:
            st.status, st.section_id = leaving, None
    ctx.log(body.kind, "students", None, {"students": sorted(st.id for st in students)})
    ctx.db.commit()
    return {"moved": len(students)}


# --- Attendance -----------------------------------------------------------------------------------
ROLLS = {"student": ("student_attendance", m.StudentAttendance, m.Student, "student_id"),
         "staff": ("staff_attendance", m.StaffAttendance, m.Staff, "staff_id"),
         "hostel": ("hostel", m.HostelAttendance, m.Student, "student_id")}
Kind = Literal["student", "staff", "hostel"]


def _people(ctx, kind, section_id, hostel_id):
    _, _, Person, _ = ROLLS[kind]
    stmt = scoped(ctx, Person).where(Person.status == "active")
    if kind == "student":
        if section_id is None:
            raise HTTPException(422, "Choose a section.")
        stmt = stmt.where(m.Student.section_id == section_id)
    if kind == "hostel":
        A = m.HostelAllocation
        rooms = select(m.HostelRoom.id).where(m.HostelRoom.hostel_id == hostel_id) if hostel_id else None
        stay = select(A.student_id).where(A.end_date.is_(None))
        stmt = stmt.where(Person.id.in_(stay.where(A.room_id.in_(rooms)) if hostel_id else stay))
        if ctx.role == "hostel_warden":
            stmt = stmt.where(Person.id.in_(my_residents(ctx)))
    return ctx.db.scalars(stmt.order_by(Person.full_name)).all()


@router.get("/attendance/{kind}", tags=["attendance"])
def roll(kind: Kind, date: date, section_id: int | None = None, hostel_id: int | None = None, ctx: Ctx = User):
    module, Row, _, key = ROLLS[kind]
    ctx.need(module)
    if kind == "staff" and not ctx.can(module, "create"):
        raise HTTPException(403, "Your role doesn't have permission to do this.")
    ctx.need_school()
    people = _people(ctx, kind, section_id, hostel_id)
    marked = {getattr(r, key): r for r in ctx.db.scalars(
        select(Row).where(Row.date == date, getattr(Row, key).in_([p.id for p in people])))}
    L = m.StudentLeave
    away = set() if kind == "staff" else set(ctx.db.scalars(select(L.student_id).where(
        L.student_id.in_([p.id for p in people]), L.status == "approved", L.start_date <= date, L.end_date >= date)))
    return [{"id": p.id, "name": p.full_name, "number": getattr(p, "admission_no", None) or p.employee_no,
             "status": marked[p.id].status if p.id in marked else None,
             "note": marked[p.id].note if p.id in marked else None, "on_leave": p.id in away} for p in people]


class RollEntry(BaseModel):
    id: int
    status: str
    note: str | None = Field(None, max_length=200)


class Roll(BaseModel):
    date: date
    section_id: int | None = None
    hostel_id: int | None = None
    entries: list[RollEntry] = Field(max_length=1000)


@router.put("/attendance/{kind}", tags=["attendance"])
def save_roll(kind: Kind, body: Roll, tasks: BackgroundTasks, ctx: Ctx = User):
    module, Row, _, key = ROLLS[kind]
    ctx.need(module, "create")
    ctx.need_school()
    if body.date > ctx.today:
        raise HTTPException(422, "Attendance can't be marked for a future date.")
    choices = Row.__table__.c.status.info["choices"]
    allowed = {p.id for p in _people(ctx, kind, body.section_id, body.hostel_id)}
    if any(e.id not in allowed for e in body.entries):
        raise HTTPException(403, "That list includes someone who isn't in your group.")
    if any(e.status not in choices for e in body.entries):
        raise HTTPException(422, f"Status must be one of: {', '.join(choices)}.")
    marked = {getattr(r, key): r for r in ctx.db.scalars(
        select(Row).where(Row.date == body.date, getattr(Row, key).in_([e.id for e in body.entries])))}
    changes, alerts = {}, []
    for e in body.entries:
        row = marked.get(e.id)
        before = row.status if row else None
        if e.status != before and (e.status in ("absent", "late") or before == "absent"):
            alerts.append((e.id, e.status))
        if row is None:
            ctx.db.add(Row(school_id=ctx.school_id, date=body.date, status=e.status, note=e.note, **{key: e.id}))
        elif (row.status, row.note) != (e.status, e.note):
            ctx.need(module, "edit")
            changes[str(e.id)] = [row.status, e.status]
            row.status, row.note = e.status, e.note
    emails = _tell_parents(ctx, alerts) if kind == "student" and body.date == ctx.today else []
    ctx.log("attendance", Row.__tablename__, None, {"date": str(body.date), "marked": len(body.entries),
                                                    "changed": changes})
    ctx.db.commit()
    for message in emails:
        tasks.add_task(try_send, "email", *message)
    return {"saved": len(body.entries)}


def _tell_parents(ctx, alerts) -> list[tuple[str, str, str]]:
    """Tell parents about today's absences and late arrivals. Returns the emails to send after saving."""
    emails, by_email = [], get_settings().channels["email"]
    for student_id, status in alerts:
        name = ctx.db.get(m.Student, student_id).full_name
        title = f"{name} was marked {status} today"
        body = f"{ctx.school.name}, {ctx.today:%d %B %Y}."
        if status == "absent":
            body += " If you didn't expect this, contact the school."
        ids = tell(ctx.db, ctx.school_id, parents_of(ctx.db, student_id), title, body)
        if by_email and ids:
            # Only confirmed addresses: this is about a child.
            emails += [(address, title, body) for address in ctx.db.scalars(
                select(m.User.email).where(m.User.id.in_(ids), m.User.email.is_not(None),
                                           m.User.email_verified_at.is_not(None)))]
    return emails


# --- Exams and results ----------------------------------------------------------------------------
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


BANDS = [(90, "A+"), (80, "A"), (70, "B"), (60, "C"), (50, "D"), (35, "E"), (0, "F")]


def _grader(ctx, school_id):
    G = m.GradeBand
    bands = ctx.db.execute(select(G.min_percent, G.grade).where(G.school_id == school_id)
                           .order_by(G.min_percent.desc())).all() or BANDS
    return lambda pct: next((g for low, g in bands if pct >= low), "")


@router.get("/report-card/{student_id}", tags=["exams"])
def report_card(student_id: int, exam_id: int | None = None, ctx: Ctx = User):
    """Published results, grouped by exam."""
    ctx.need("results")
    st = ctx.get(m.Student, student_id)
    P, M = m.ExamPaper, m.Mark
    stmt = (select(m.Exam, m.Subject.name, P, M).join(P, P.exam_id == m.Exam.id).join(M, M.paper_id == P.id)
            .join(m.Subject, m.Subject.id == P.subject_id)
            .where(M.student_id == st.id, P.status == "published").order_by(m.Exam.start_date.desc(), m.Subject.name))
    if exam_id:
        stmt = stmt.where(m.Exam.id == exam_id)
    grade, exams = _grader(ctx, st.school_id), {}
    for exam, subject, paper, mark in ctx.db.execute(stmt):
        got = float(mark.marks or 0)
        pct = 100 * got / paper.max_marks
        e = exams.setdefault(exam.id, {"id": exam.id, "name": exam.name, "subjects": []})
        e["subjects"].append({"subject": subject, "marks": None if mark.absent else got, "max": paper.max_marks,
                              "absent": mark.absent, "grade": "Absent" if mark.absent else grade(pct),
                              "passed": not mark.absent and got >= paper.pass_marks, "remark": mark.remark})
    for e in exams.values():
        total, out_of = sum(x["marks"] or 0 for x in e["subjects"]), sum(x["max"] for x in e["subjects"])
        pct = round(100 * total / out_of, 1)
        e |= {"total": total, "out_of": out_of, "percent": pct, "grade": grade(pct),
              "passed": all(x["passed"] for x in e["subjects"])}
    R = m.ReportRemark
    for exam_id_, remark, name in ctx.db.execute(select(R.exam_id, R.remark, m.User.full_name).join(
            m.User, m.User.id == R.created_by_id).where(R.student_id == st.id).order_by(R.id)):
        if exam_id_ in exams:
            exams[exam_id_].setdefault("remarks", []).append({"by": name, "text": remark})
    section = ctx.db.get(m.Section, st.section_id) if st.section_id else None
    return {"student": {"id": st.id, "name": st.full_name, "number": st.admission_no,
                        "section": section.name if section else None},
            "attendance": _attendance_summary(ctx, st.id), "exams": list(exams.values())}


def _attendance_summary(ctx, student_id):
    A = m.StudentAttendance
    counts = dict(ctx.db.execute(select(A.status, func.count()).where(A.student_id == student_id)
                                 .group_by(A.status)).all())
    total = sum(counts.values())
    came = counts.get("present", 0) + counts.get("late", 0)
    return {**counts, "days": total, "percent": round(100 * came / total, 1) if total else None}


# --- Homework and files ---------------------------------------------------------------------------
@router.post("/files", status_code=201, tags=["files"])
def upload(file: UploadFile, ctx: Ctx = User):
    ctx.need_school()
    if not (ctx.can("homework") or ctx.can("online_learning", "create")):
        raise HTTPException(403, "Your role doesn't have permission to do this.")
    data = file.file.read(5_000_001)
    if len(data) > 5_000_000:
        raise HTTPException(413, "The file is larger than 5 MB.")
    row = m.StoredFile(school_id=ctx.school_id, owner_id=ctx.user.id, name=(file.filename or "file")[-200:],
                       content_type=(file.content_type or "application/octet-stream")[:100], size=len(data), data=data)
    ctx.db.add(row)
    ctx.db.commit()
    return {"id": row.id, "name": row.name}


@router.get("/files/{file_id}", tags=["files"])
def download(file_id: int, ctx: Ctx = User):
    row = ctx.db.get(m.StoredFile, file_id)
    links = (("homework", m.Assignment), ("homework", m.Submission), ("online_learning", m.Lesson))
    if row is None or row.school_id != ctx.school_id or not (row.owner_id == ctx.user.id or any(
            ctx.can(mod) and ctx.db.scalar(scoped(ctx, M).where(M.file_id == file_id).with_only_columns(M.id).limit(1))
            for mod, M in links)):
        raise HTTPException(404, "File not found.")
    from urllib.parse import quote
    return Response(row.data, media_type="application/octet-stream",
                    headers={"Content-Disposition": f"attachment; filename*=UTF-8''{quote(row.name)}"})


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


# --- Payroll --------------------------------------------------------------------------------------
class Month(BaseModel):
    month: str = Field(pattern=r"^20\d\d-(0[1-9]|1[0-2])$")


@router.post("/payroll/run", tags=["payroll"])
def run_payroll(body: Month, ctx: Ctx = User):
    """Make payslips for staff who don't have one. Rejected payslips are recalculated."""
    ctx.need("payroll", "create")
    school_id = ctx.need_school()
    ctx.db.execute(select(m.School.id).where(m.School.id == school_id).with_for_update())
    year, month = map(int, body.month.split("-"))
    first, days = date(year, month, 1), monthrange(year, month)[1]
    last = date(year, month, days)
    P, L, made = m.Payslip, m.LeaveRequest, 0
    slips = {p.staff_id: p for p in ctx.db.scalars(select(P).where(P.school_id == school_id, P.month == body.month))}
    rows = ctx.db.execute(select(m.Staff, m.SalaryStructure).join(m.SalaryStructure,
                                                                  m.SalaryStructure.staff_id == m.Staff.id)
                          .where(m.Staff.school_id == school_id, m.Staff.status != "left",
                                 or_(m.Staff.joined_on.is_(None), m.Staff.joined_on <= last)))
    for staff, pay in rows.all():
        slip = slips.get(staff.id)
        if slip and slip.status != "rejected":
            continue
        unpaid = sum((min(l.end_date, last) - max(l.start_date, first)).days + 1 for l in ctx.db.scalars(
            select(L).where(L.staff_id == staff.id, L.kind == "unpaid", L.status == "approved",
                            L.start_date <= last, L.end_date >= first)))
        gross = pay.basic + pay.allowances
        cut = (gross * min(unpaid, days) / days).quantize(CENT)
        if slip is None:
            slip = P(school_id=school_id, staff_id=staff.id, month=body.month)
            ctx.db.add(slip)
        slip.basic, slip.allowances, slip.deductions, slip.unpaid_leave = pay.basic, pay.allowances, pay.deductions, cut
        slip.net, slip.status = max(gross - pay.deductions - cut, Decimal(0)), "pending"
        made += 1
    ctx.log("payroll run", "payslips", None, {"month": body.month, "payslips": made})
    ctx.db.commit()
    return {"created": made}


@router.post("/payslips/{slip_id}/pay", tags=["payroll"])
def pay_slip(slip_id: int, ctx: Ctx = User):
    ctx.need("payroll", "edit")
    slip = ctx.get(m.Payslip, slip_id, lock=True)
    if slip.status != "approved":
        raise HTTPException(409, "Only approved payslips can be marked as paid.")
    slip.status, slip.paid_on = "paid", ctx.today
    ctx.log("salary paid", "payslips", slip.id)
    ctx.db.commit()
    return {"status": slip.status}


# --- Fees and payments ----------------------------------------------------------------------------
@router.post("/fee-structures/{fee_id}/bill", tags=["fees"])
def bill_class(fee_id: int, ctx: Ctx = User):
    """Create this fee's invoice for every active student in the class who doesn't have one."""
    ctx.need("fees", "create")
    fee = ctx.get(m.FeeStructure, fee_id, lock=True)
    I = m.Invoice
    billed = select(I.student_id).where(I.fee_structure_id == fee.id)
    students = ctx.db.scalars(select(m.Student.id).join(m.Section, m.Section.id == m.Student.section_id).where(
        m.Section.class_id == fee.class_id, m.Student.status == "active", m.Student.id.not_in(billed))).all()
    for sid in students:
        ctx.db.add(I(school_id=fee.school_id, student_id=sid, fee_structure_id=fee.id, title=fee.name,
                     amount=fee.amount, due_date=fee.due_date, discount=0, paid=0, status="unpaid"))
    ctx.log("bill class", "fee_structures", fee.id, {"invoices": len(students)})
    ctx.db.commit()
    return {"created": len(students)}


class PayIn(BaseModel):
    amount: Decimal = Field(gt=0, max_digits=12, decimal_places=2)
    method: Literal["cash", "cheque", "bank transfer", "upi", "card"]
    reference: str | None = Field(None, max_length=100)


def _receive(ctx, inv, payment):
    ctx.db.flush()
    payment.status, payment.paid_at = "received", m.now()
    payment.receipt_no = f"{ctx.db.get(m.School, inv.school_id).code}-R{payment.id:06d}"
    inv.paid += payment.amount


@router.post("/invoices/{invoice_id}/pay", status_code=201, tags=["fees"])
def record_payment(invoice_id: int, body: PayIn, ctx: Ctx = User):
    if ctx.role in ("student", "parent"):
        raise HTTPException(403, "The school office records these payments.")
    ctx.need("payments", "create")
    inv = ctx.get(m.Invoice, invoice_id, lock=True)
    due = inv.amount - inv.discount - inv.paid
    if body.amount > due:
        raise HTTPException(422, f"Only {due} is due on this invoice.")
    p = m.Payment(school_id=inv.school_id, invoice_id=inv.id, student_id=inv.student_id, amount=body.amount,
                  method=body.method, reference=body.reference)
    ctx.db.add(p)
    _receive(ctx, inv, p)
    settle(inv)
    ctx.log("payment", "payments", p.id, {"amount": str(p.amount), "method": p.method})
    ctx.db.commit()
    return {"id": p.id, "receipt_no": p.receipt_no}


def _razorpay(method, path, **kw):
    cfg = get_settings()
    if not (cfg.razorpay_key_id and cfg.razorpay_key_secret):
        raise HTTPException(503, "Online payments aren't set up yet.")
    try:
        r = httpx.request(method, f"https://api.razorpay.com/v1/{path}", timeout=20,
                          auth=(cfg.razorpay_key_id, cfg.razorpay_key_secret), **kw)
        r.raise_for_status()
    except httpx.HTTPError as e:
        raise HTTPException(502, "The payment provider didn't respond. Try again shortly.") from e
    return r.json()


@router.post("/invoices/{invoice_id}/checkout", tags=["fees"])
def checkout(invoice_id: int, ctx: Ctx = User):
    ctx.need("payments", "create")
    inv = ctx.get(m.Invoice, invoice_id, lock=True)
    due = inv.amount - inv.discount - inv.paid
    if due <= 0:
        raise HTTPException(409, "This invoice is already paid.")
    school = ctx.db.get(m.School, inv.school_id)
    order = _razorpay("POST", "orders", json={"amount": int(due * 100), "currency": school.currency,
                                              "receipt": f"invoice-{inv.id}"})
    p = m.Payment(school_id=inv.school_id, invoice_id=inv.id, student_id=inv.student_id, amount=due, method="online",
                  reference=order["id"], status="started")
    ctx.db.add(p)
    ctx.db.commit()
    return {"payment_id": p.id, "order_id": order["id"], "amount": order["amount"], "currency": order["currency"],
            "key": get_settings().razorpay_key_id, "name": school.name, "description": inv.title}


class Paid(BaseModel):
    razorpay_payment_id: str | None = None
    razorpay_signature: str | None = None


@router.post("/payments/{payment_id}/confirm", tags=["fees"])
def confirm_payment(payment_id: int, body: Paid, ctx: Ctx = User):
    """Check the provider's signature or, when the browser closed early, ask the provider directly."""
    ctx.need("payments")
    p = ctx.get(m.Payment, payment_id, lock=True)
    if p.status == "received":
        return {"receipt_no": p.receipt_no}
    if body.razorpay_signature:
        expected = hmac.new(get_settings().razorpay_key_secret.encode(),
                            f"{p.reference}|{body.razorpay_payment_id}".encode(), hashlib.sha256).hexdigest()
        paid = bool(get_settings().razorpay_key_secret) and hmac.compare_digest(expected, body.razorpay_signature)
    else:
        paid = any(x["status"] == "captured" for x in _razorpay("GET", f"orders/{p.reference}/payments")["items"])
    if not paid:
        raise HTTPException(409, "The provider hasn't confirmed this payment.")
    inv = ctx.db.get(m.Invoice, p.invoice_id, with_for_update=True)
    _receive(ctx, inv, p)
    settle(inv, allow_overpaid=True)  # the money has arrived, so record it even if the office was also paid
    ctx.log("online payment", "payments", p.id, {"amount": str(p.amount)})
    ctx.db.commit()
    return {"receipt_no": p.receipt_no}


@router.post("/payments/{payment_id}/reconcile", tags=["accounting"])
def reconcile(payment_id: int, ctx: Ctx = User):
    ctx.need("accounting", "edit")
    p = ctx.get(m.Payment, payment_id, lock=True)
    p.reconciled = not p.reconciled
    ctx.log("reconcile", "payments", p.id, {"reconciled": p.reconciled})
    ctx.db.commit()
    return {"reconciled": p.reconciled}


@router.get("/accounting/statement", tags=["accounting"])
def statement(start: date, end: date, ctx: Ctx = User):
    ctx.need("accounting")
    sid = ctx.need_school()
    P, L, S = m.Payment, m.LedgerEntry, m.Payslip
    # Payments are timestamps, so compare them as dates in the school's own time zone.
    paid_day = func.date(func.timezone(ctx.school.timezone, P.paid_at))
    received = [P.school_id == sid, P.status == "received", paid_day >= start, paid_day <= end]
    entries = [L.school_id == sid, L.date >= start, L.date <= end]
    total = lambda stmt: float(ctx.db.scalar(stmt) or 0)  # noqa: E731
    income = [{"category": "Student fees", "amount": total(select(func.sum(P.amount)).where(*received))}]
    expense = [{"category": "Salaries", "amount": total(select(func.sum(S.net)).where(
        S.school_id == sid, S.status == "paid", S.paid_on >= start, S.paid_on <= end))}]
    for kind, category, amount in ctx.db.execute(select(L.kind, L.category, func.sum(L.amount)).where(*entries)
                                                 .group_by(L.kind, L.category).order_by(L.category)):
        (income if kind == "income" else expense).append({"category": category, "amount": float(amount)})
    a, b = sum(x["amount"] for x in income), sum(x["amount"] for x in expense)
    pending = ctx.db.scalars(select(P).where(*received, P.reconciled.is_(False)).order_by(P.paid_at)).all()
    return {"income": income, "expense": expense, "total_income": a, "total_expense": b, "net": a - b,
            "unreconciled_payments": with_labels(ctx.db, pending[:200]),
            "unreconciled_entries": ctx.db.scalar(select(func.count()).where(*entries, L.reconciled.is_(False)))}


@router.get("/branches/compare", tags=["app"])
def compare_branches(ctx: Ctx = User):
    ctx.need("branches")
    sid = ctx.need_school()
    St, A, I = m.Student, m.StudentAttendance, m.Invoice
    since = ctx.today - timedelta(days=30)
    came = func.sum(case((A.status.in_(("present", "late")), 1), else_=0))
    def by(stmt):
        return dict(ctx.db.execute(stmt.group_by(St.branch_id)).all())
    students = by(select(St.branch_id, func.count()).where(St.school_id == sid, St.status == "active"))
    rate = by(select(St.branch_id, 100.0 * came / func.count()).join(A, A.student_id == St.id)
              .where(St.school_id == sid, A.date >= since))
    owed = by(select(St.branch_id, func.sum(I.amount - I.discount - I.paid)).join(I, I.student_id == St.id)
              .where(St.school_id == sid, I.status != "paid"))
    staff = dict(ctx.db.execute(select(m.Staff.branch_id, func.count()).where(
        m.Staff.school_id == sid, m.Staff.status == "active").group_by(m.Staff.branch_id)).all())
    rows = [(b.id, b.name) for b in ctx.db.scalars(scoped(ctx, m.Branch).order_by(m.Branch.name))]
    if None in students or None in staff:
        rows.append((None, "No branch set"))
    return [{"branch": name, "students": students.get(i, 0), "staff": staff.get(i, 0),
             "attendance": round(float(rate[i]), 1) if rate.get(i) is not None else None,
             "outstanding": float(owed.get(i) or 0) if ctx.can("fees") else None} for i, name in rows]


# --- Operations -----------------------------------------------------------------------------------
@router.post("/loans/{loan_id}/return", tags=["library"])
def return_book(loan_id: int, ctx: Ctx = User):
    ctx.need("library", "edit")
    loan = ctx.get(m.Loan, loan_id, lock=True)
    if loan.returned_on:
        raise HTTPException(409, "This book has already been returned.")
    late = max((ctx.today - loan.due_on).days, 0)
    loan.returned_on, loan.fine = ctx.today, late * ctx.db.get(m.School, loan.school_id).library_fine_per_day
    ctx.db.flush()
    offer_copies(ctx.db, ctx.db.scalar(select(m.Book).where(m.Book.id == loan.book_id).with_for_update()))
    ctx.log("return book", "loans", loan.id, {"days_late": late})
    ctx.db.commit()
    return {"days_late": late, "fine": float(loan.fine)}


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


class Ping(BaseModel):
    school_code: str = Field(max_length=20)
    registration_no: str = Field(max_length=20)
    latitude: float = Field(ge=-90, le=90)
    longitude: float = Field(ge=-180, le=180)
    speed_kmh: float | None = Field(None, ge=0, le=300)


@router.post("/gps/positions", status_code=201, tags=["transport"])
def gps_ping(body: Ping, x_api_key: str = Header(), db: Session = Depends(get_db)):
    """Called by trackers on buses, with the School_API_Key in the X-API-Key header."""
    key = get_settings().school_api_key
    if not key or not secrets.compare_digest(x_api_key.encode(), key.encode()):
        raise HTTPException(401, "Wrong API key.")
    V, Pos = m.Vehicle, m.VehiclePosition
    vehicle = db.scalar(select(V).join(m.School, m.School.id == V.school_id).where(
        m.School.code == body.school_code, V.registration_no == body.registration_no))
    if vehicle is None:
        raise HTTPException(404, "Vehicle not found.")
    db.query(Pos).where(Pos.vehicle_id == vehicle.id, Pos.recorded_at < m.now() - timedelta(days=7)).delete()
    db.add(Pos(school_id=vehicle.school_id, vehicle_id=vehicle.id, latitude=body.latitude, longitude=body.longitude,
               speed_kmh=body.speed_kmh, recorded_at=m.now()))
    db.commit()
    return {"ok": True}


@router.get("/transport/live", tags=["transport"])
def live(ctx: Ctx = User):
    """The latest position of each bus."""
    ctx.need("transport")
    Pos = m.VehiclePosition
    rows = ctx.db.scalars(scoped(ctx, Pos).distinct(Pos.vehicle_id)
                          .order_by(Pos.vehicle_id, Pos.recorded_at.desc())).all()
    return with_labels(ctx.db, rows)


# --- Notifications --------------------------------------------------------------------------------
class Notice(BaseModel):
    title: str = Field(min_length=1, max_length=200)
    body: str = Field(min_length=1, max_length=4000)
    channel: Literal["in_app", "email", "sms", "whatsapp"]
    audience: Literal["everyone", "staff", "teachers", "parents", "students"] = "everyone"
    section_id: int | None = None


def _deliver(notification_id: int, people: list[tuple[int, str | None]], channel, title, body):
    with SessionLocal() as db:
        n = db.get(m.Notification, notification_id)
        for user_id, address in people:
            error = try_send(channel, address, title, body if channel == "email" else f"{title}\n{body}")
            db.add(m.Delivery(school_id=n.school_id, notification_id=n.id, user_id=user_id, error=error,
                              status="failed" if error else "sent"))
            n.failed, n.sent = n.failed + bool(error), n.sent + (not error)
            db.commit()


@router.post("/notifications/send", status_code=201, tags=["notifications"])
def notify(body: Notice, tasks: BackgroundTasks, ctx: Ctx = User):
    ctx.need("notifications", "create")
    school_id = ctx.need_school()
    if not get_settings().channels[body.channel]:
        raise HTTPException(503, f"The {body.channel} channel isn't set up yet.")
    U, St, G = m.User, m.Student, m.Guardian
    stmt = select(U).where(U.school_id == school_id, U.status == "active")
    family = {"students": ["student"], "parents": ["parent"], "teachers": ["teacher"]}
    if body.audience == "staff":
        stmt = stmt.where(U.role.not_in(["student", "parent"]))
    elif body.audience in family:
        stmt = stmt.where(U.role.in_(family[body.audience]))
    audience = body.audience
    if body.section_id:
        section = ctx.get(m.Section, body.section_id)
        members = select(St.id).where(St.section_id == section.id, St.status == "active")
        stmt = stmt.where(or_(U.id.in_(select(St.user_id).where(St.id.in_(members), St.user_id.is_not(None))),
                              U.id.in_(select(G.user_id).where(G.student_id.in_(members), G.user_id.is_not(None)))))
        audience = f"{body.audience} in {section.name}"[:40]
    people = [(u.id, u.email if body.channel == "email" else u.phone) for u in ctx.db.scalars(stmt)]
    if not people:
        raise HTTPException(422, "Nobody with an account matches that audience.")
    n = m.Notification(school_id=school_id, title=body.title, body=body.body, channel=body.channel, audience=audience,
                       sent=0, failed=0)
    ctx.db.add(n)
    ctx.db.flush()
    if body.channel == "in_app":
        n.sent = len(people)
        ctx.db.add_all([m.Delivery(school_id=school_id, notification_id=n.id, user_id=uid, status="sent")
                        for uid, _ in people])
    ctx.log("notify", "notifications", n.id, {"channel": body.channel, "people": len(people)})
    ctx.db.commit()
    if body.channel != "in_app":
        tasks.add_task(_deliver, n.id, people, body.channel, body.title, body.body)
    return {"people": len(people)}


@router.get("/inbox", tags=["notifications"])
def inbox(ctx: Ctx = User):
    D, N = m.Delivery, m.Notification
    rows = ctx.db.execute(select(D, N).join(N, N.id == D.notification_id).where(D.user_id == ctx.user.id)
                          .order_by(D.id.desc()).limit(50))
    return [{"id": d.id, "title": n.title, "body": n.body, "at": n.created_at, "read": bool(d.read_at)}
            for d, n in rows]


@router.post("/inbox/read", status_code=204, tags=["notifications"])
def mark_read(ctx: Ctx = User):
    D = m.Delivery
    ctx.db.query(D).where(D.user_id == ctx.user.id, D.read_at.is_(None)).update({"read_at": m.now()})
    ctx.db.commit()


# --- Portals --------------------------------------------------------------------------------------
@router.get("/portal", tags=["app"])
def portal(ctx: Ctx = User):
    """The home page for teachers, parents and students."""
    day = ctx.today.strftime("%A")
    T = m.TimetableSlot
    if ctx.role == "teacher":
        today = ctx.db.scalars(select(T).where(T.staff_id.in_(my_staff(ctx)), T.weekday == day)
                               .order_by(T.start_time)).all()
        Sub = m.Substitution
        cover = ctx.db.scalars(select(T).join(Sub, Sub.slot_id == T.id).where(
            Sub.staff_id.in_(my_staff(ctx)), Sub.date == ctx.today).order_by(T.start_time)).all()
        sections = ctx.db.scalars(select(m.Section).where(m.Section.id.in_(taught_sections(ctx)))
                                  .order_by(m.Section.name)).all()
        papers = ctx.db.scalars(scoped(ctx, m.ExamPaper).where(m.ExamPaper.status.in_(("draft", "rejected")))
                                .order_by(m.ExamPaper.date)).all()
        work = ctx.db.scalars(scoped(ctx, m.Submission).where(m.Submission.marks.is_(None))
                              .order_by(m.Submission.submitted_at).limit(20)).all()
        marked = set(ctx.db.scalars(select(m.Student.section_id).join(
            m.StudentAttendance, m.StudentAttendance.student_id == m.Student.id).where(
            m.StudentAttendance.date == ctx.today)))
        return {"day": day, "today": with_labels(ctx.db, today), "cover": with_labels(ctx.db, cover), "papers": with_labels(ctx.db, papers),
                "to_grade": with_labels(ctx.db, work),
                "sections": [{"id": x.id, "name": x.name, "marked": x.id in marked} for x in sections]}
    if ctx.role not in ("student", "parent"):
        raise HTTPException(403, "This page is for teachers, parents and students.")
    children = []
    for st in ctx.db.scalars(scoped(ctx, m.Student).order_by(m.Student.full_name)):
        slots = ctx.db.scalars(select(T).where(T.section_id == st.section_id, T.weekday == day)
                               .order_by(T.start_time)).all()
        A, I = m.Assignment, m.Invoice
        done = set(ctx.db.scalars(select(m.Submission.assignment_id).where(m.Submission.student_id == st.id)))
        work = ctx.db.scalars(select(A).where(A.section_id == st.section_id, A.due_at > m.now())
                              .order_by(A.due_at).limit(20)).all()
        child = {"id": st.id, "today": with_labels(ctx.db, slots), **report_card(st.id, None, ctx),
                 "homework": [{**w, "submitted": w["id"] in done} for w in with_labels(ctx.db, work)]}
        if ctx.can("fees"):
            child["invoices"] = with_labels(ctx.db, ctx.db.scalars(
                select(I).where(I.student_id == st.id, I.status != "paid").order_by(I.due_date)).all())
        children.append(child)
    return {"day": day, "children": children}


# --- Printing -------------------------------------------------------------------------------------
@router.get("/print/{kind}/{row_id}", tags=["app"])
def print_document(kind: Literal["certificates", "payslips", "payments"], row_id: int, ctx: Ctx = User):
    module, model = {"certificates": ("certificates", m.Certificate), "payslips": ("payroll", m.Payslip),
                     "payments": ("payments", m.Payment)}[kind]
    ctx.need(module)
    row = ctx.get(model, row_id)
    own_payslip = kind == "payslips" and ctx.db.get(m.Staff, row.staff_id).user_id == ctx.user.id
    if not own_payslip:
        ctx.need(module, "print")
    school = ctx.db.get(m.School, row.school_id)
    doc = {"school": {k: getattr(school, k) for k in ("name", "motto", "address", "phone", "email", "logo_url",
                                                      "currency")}, "body": None, "layout": "document"}
    cash = lambda v: f"{school.currency} {v:,.2f}"  # noqa: E731
    if kind == "payslips":
        staff = ctx.db.get(m.Staff, row.staff_id)
        return doc | {"title": f"Payslip for {date.fromisoformat(row.month + '-01'):%B %Y}", "number": None, "fields": [
            ["Name", staff.full_name], ["Employee number", staff.employee_no], ["Position", staff.position],
            ["Basic pay", cash(row.basic)], ["Allowances", cash(row.allowances)],
            ["Deductions", cash(row.deductions)], ["Unpaid leave", cash(row.unpaid_leave)],
            ["Net pay", cash(row.net)], ["Status", row.status.capitalize()]]}
    st = ctx.db.get(m.Student, row.student_id)
    section = ctx.db.get(m.Section, st.section_id) if st.section_id else None
    if kind == "payments":
        if row.status != "received":
            raise HTTPException(409, "This payment hasn't been received yet.")
        inv = ctx.db.get(m.Invoice, row.invoice_id)
        return doc | {"title": "Fee receipt", "number": row.receipt_no, "fields": [
            ["Student", st.full_name], ["Admission number", st.admission_no], ["For", inv.title],
            ["Amount received", cash(row.amount)], ["Method", row.method.capitalize()],
            ["Reference", row.reference or "None"], ["Date", f"{row.paid_at:%d %B %Y}"],
            ["Balance on this invoice", cash(max(inv.amount - inv.discount - inv.paid, 0))]]}
    fields = [["Name", st.full_name], ["Admission number", st.admission_no],
              ["Class", section.name if section else "None"],
              ["Date of birth", f"{st.date_of_birth:%d %B %Y}" if st.date_of_birth else "Not recorded"]]
    if row.valid_until:
        fields.append(["Valid until", f"{row.valid_until:%d %B %Y}"])
    if row.kind == "id card":
        return doc | {"title": "Student ID", "number": row.serial_no, "layout": "card",
                      "fields": fields + [["Blood group", st.blood_group or "Not recorded"]]}
    enrolled = f"{st.admitted_on:%d %B %Y}" if st.admitted_on else "their admission date"
    body = {"enrollment certificate": f"This is to certify that {st.full_name} has been enrolled at {school.name} "
                                      f"since {enrolled}.",
            "transfer certificate": f"This is to certify that {st.full_name} studied at {school.name} from {enrolled}. "
                                    "This certificate is issued for transfer to another school.",
            "character certificate": f"This is to certify that {st.full_name}, enrolled at {school.name} since "
                                     f"{enrolled}, has been of good conduct."}[row.kind]
    return doc | {"title": row.kind.capitalize(), "number": row.serial_no, "fields": fields +
                  [["Issued on", f"{row.issued_on:%d %B %Y}"]], "body": " ".join(filter(None, [body, row.remarks]))}


# --- Backups --------------------------------------------------------------------------------------
@router.post("/backup", tags=["backup"])
def make_backup(ctx: Ctx = User):
    ctx.need("backup", "create")
    ctx.log("backup created")
    ctx.db.commit()
    blob, _ = backup.create()
    return Response(blob, media_type="application/octet-stream", headers={
        "Content-Disposition": f'attachment; filename="{datetime.now():%Y-%m-%d-%H%M}.campusly-backup"'})


@router.post("/backup/verify", tags=["backup"])
def verify_backup(file: UploadFile, ctx: Ctx = User):
    ctx.need("backup", "approve")
    try:
        result = backup.verify(file.file.read())
    except backup.BadBackup as e:
        raise HTTPException(422, str(e)) from e
    ctx.log("backup tested", changes={"rows": result["rows"]})
    ctx.db.commit()
    return result
