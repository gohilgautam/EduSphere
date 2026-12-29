"""Roll call for students, staff and hostels."""
from datetime import date
from typing import Literal

from fastapi import APIRouter, BackgroundTasks, HTTPException
from pydantic import BaseModel, Field
from sqlalchemy import select

from ... import models as m
from ...core.config import get_settings
from ...core.guards import User
from ...core.messaging import try_send
from ...core.notices import parents_of, tell
from ...core.scope import my_residents, scoped
from ...core.security import Ctx

router = APIRouter()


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
