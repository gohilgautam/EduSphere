"""Covering lessons for a teacher who is away."""
from datetime import date, time

from fastapi import APIRouter, HTTPException
from pydantic import BaseModel
from sqlalchemy import or_, select

from ... import models as m
from ...core.guards import User, staff_only
from ...core.notices import account_of, tell
from ...core.security import Ctx
from ...records.fields import with_labels

router = APIRouter()


def _away(ctx, day: date) -> set[int]:
    """Staff on approved leave or marked away that day."""
    L, A = m.LeaveRequest, m.StaffAttendance
    return set(ctx.db.scalars(select(L.staff_id).where(L.school_id == ctx.school_id, L.status == "approved",
                                                       L.start_date <= day, L.end_date >= day))) \
        | set(ctx.db.scalars(select(A.staff_id).where(A.school_id == ctx.school_id, A.date == day,
                                                      A.status.in_(("absent", "leave")))))


def _busy(ctx, day: date) -> list[tuple[int, int, time, time]]:
    """(staff, slot, start, end) for everything taught that day, cover included."""
    T, S = m.TimetableSlot, m.Substitution
    own = ctx.db.execute(select(T.staff_id, T.id, T.start_time, T.end_time).where(
        T.school_id == ctx.school_id, T.weekday == f"{day:%A}", T.staff_id.is_not(None))).all()
    cover = ctx.db.execute(select(S.staff_id, T.id, T.start_time, T.end_time).join(T, T.id == S.slot_id).where(
        S.school_id == ctx.school_id, S.date == day)).all()
    return [tuple(r) for r in (*own, *cover)]


def _free(slot, teachers, away, busy) -> list[int]:
    taken = {s for s, slot_id, a, b in busy if slot_id != slot.id and a < slot.end_time and b > slot.start_time}
    return [i for i in teachers if i not in away and i not in taken and i != slot.staff_id]


def _teachers(ctx) -> dict[int, str]:
    S = m.Staff
    return dict(ctx.db.execute(select(S.id, S.full_name).where(
        S.school_id == ctx.school_id, S.status == "active", or_(
            S.id.in_(select(m.TeachingAssignment.staff_id)),
            S.user_id.in_(select(m.User.id).where(m.User.role == "teacher")))).order_by(S.full_name)).all())


@router.get("/cover", tags=["timetables"])
def cover(day: date, ctx: Ctx = User):
    """Lessons whose teacher is away, who covers them, and who is free."""
    staff_only(ctx)
    ctx.need("timetables", "edit")
    ctx.need_school()
    T, S = m.TimetableSlot, m.Substitution
    away, teachers, busy = _away(ctx, day), _teachers(ctx), _busy(ctx, day)
    chosen = dict(ctx.db.execute(select(S.slot_id, S.staff_id).where(S.school_id == ctx.school_id, S.date == day)).all())
    slots = ctx.db.scalars(select(T).where(T.school_id == ctx.school_id, T.weekday == f"{day:%A}",
                                           or_(T.staff_id.in_(away), T.id.in_(chosen))).order_by(T.start_time)).all()
    return [row | {"cover_id": chosen.get(slot.id), "cover": teachers.get(chosen.get(slot.id)),
                   "free": [{"id": i, "name": teachers[i]} for i in _free(slot, teachers, away, busy)]}
            for row, slot in zip(with_labels(ctx.db, slots), slots)]


class CoverChoice(BaseModel):
    slot_id: int
    date: date
    staff_id: int | None


@router.put("/cover", tags=["timetables"])
def set_cover(body: CoverChoice, ctx: Ctx = User):
    staff_only(ctx)
    ctx.need("timetables", "edit")
    school_id, S = ctx.need_school(), m.Substitution
    slot = ctx.get(m.TimetableSlot, body.slot_id)
    if body.date < ctx.today or f"{body.date:%A}" != slot.weekday:
        raise HTTPException(422, "Choose a coming day when this lesson takes place.")
    ctx.db.execute(select(m.School.id).where(m.School.id == school_id).with_for_update())
    row = ctx.db.scalar(select(S).where(S.slot_id == slot.id, S.date == body.date))
    if body.staff_id is None:
        if row:
            ctx.db.delete(row)
    else:
        if body.staff_id not in _free(slot, _teachers(ctx), _away(ctx, body.date), _busy(ctx, body.date)):
            raise HTTPException(409, "That teacher isn't free at this time.")
        if row is None:
            row = S(school_id=school_id, slot_id=slot.id, date=body.date)
            ctx.db.add(row)
        row.staff_id = body.staff_id
        names = with_labels(ctx.db, [slot])[0].get("_labels", {})
        tell(ctx.db, school_id, [account_of(ctx.db, body.staff_id)], f"Please cover {names.get('section_id')}",
             f"{names.get('subject_id')}, {body.date:%d %b %Y}, {slot.start_time:%H:%M} to {slot.end_time:%H:%M}")
    ctx.log("cover", "timetable_slots", slot.id, {"date": str(body.date), "staff": body.staff_id})
    ctx.db.commit()
    return {"ok": True}
