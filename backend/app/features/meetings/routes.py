"""Offering, booking and cancelling parent-teacher meetings."""
from datetime import date, datetime, time, timedelta

from fastapi import APIRouter, HTTPException
from pydantic import BaseModel, Field
from sqlalchemy import select

from ... import models as m
from ...core.guards import FAMILY, User, staff_only
from ...core.notices import account_of, tell
from ...core.scope import my_staff, my_students
from ...core.security import Ctx
from ...records.fields import with_labels

router = APIRouter()


class OpenTimes(BaseModel):
    date: date
    start_time: time
    end_time: time
    minutes: int = Field(15, ge=5, le=120)
    place: str | None = Field(None, max_length=120)
    staff_id: int | None = None


@router.post("/meetings/open", status_code=201, tags=["meetings"])
def open_times(body: OpenTimes, ctx: Ctx = User):
    """Split a stretch of time into slots that parents can book."""
    staff_only(ctx)
    ctx.need("meetings", "create")
    school_id = ctx.need_school()
    mine = ctx.db.scalar(my_staff(ctx))
    staff_id = body.staff_id or mine
    if staff_id is None:
        raise HTTPException(422, "Choose a staff member.")
    if staff_id != mine:
        if ctx.role == "teacher":
            raise HTTPException(403, "You can only offer your own time.")
        ctx.get(m.Staff, staff_id)
    if body.date < ctx.today:
        raise HTTPException(422, "Choose a day that hasn't passed.")
    at = datetime.combine(body.date, body.start_time.replace(tzinfo=None))
    end, step, M = datetime.combine(body.date, body.end_time.replace(tzinfo=None)), timedelta(minutes=body.minutes), m.MeetingSlot
    if at + step > end:
        raise HTTPException(422, "There isn't room for one meeting between those times.")
    ctx.db.execute(select(m.Staff.id).where(m.Staff.id == staff_id).with_for_update())
    if ctx.db.scalar(select(M.id).where(M.staff_id == staff_id, M.date == body.date, M.start_time < end.time(),
                                        M.end_time > at.time()).limit(1)):
        raise HTTPException(409, "Some of that time is already offered.")
    made = 0
    while at + step <= end:
        ctx.db.add(M(school_id=school_id, staff_id=staff_id, date=body.date, start_time=at.time(),
                     end_time=(at + step).time(), place=body.place))
        at, made = at + step, made + 1
    ctx.db.commit()
    return {"created": made}


class Booking(BaseModel):
    student_id: int | None = None
    topic: str | None = Field(None, max_length=300)


def _when(slot) -> str:
    return f"{slot.date:%d %b %Y}, {slot.start_time:%H:%M}" + (f", {slot.place}" if slot.place else "")


@router.post("/meetings/{slot_id}/book", tags=["meetings"])
def book_time(slot_id: int, body: Booking, ctx: Ctx = User):
    if ctx.role != "parent":
        raise HTTPException(403, "Only parents can book a meeting.")
    ctx.need("meetings", "create")
    slot = ctx.get(m.MeetingSlot, slot_id, lock=True)
    if slot.student_id:
        raise HTTPException(409, "This time has just been booked. Choose another.")
    if datetime.combine(slot.date, slot.start_time, ctx.now_local.tzinfo) <= ctx.now_local:
        raise HTTPException(409, "This time has passed.")
    children = ctx.db.scalars(select(m.Student).where(m.Student.id.in_(my_students(ctx)))).all()
    child = next((c for c in children if c.id == body.student_id), children[0] if len(children) == 1 else None)
    if child is None:
        raise HTTPException(422, "Choose which child the meeting is about.")
    taught = select(m.TeachingAssignment.id).where(m.TeachingAssignment.staff_id == slot.staff_id,
                                                   m.TeachingAssignment.section_id == child.section_id)
    leads = select(m.Section.id).where(m.Section.id == child.section_id, m.Section.class_teacher_id == slot.staff_id)
    if ctx.db.scalar(taught.limit(1)) is None and ctx.db.scalar(leads) is None:
        raise HTTPException(422, f"This teacher doesn't teach {child.full_name}.")
    slot.student_id, slot.booked_by_id, slot.topic = child.id, ctx.user.id, body.topic
    tell(ctx.db, slot.school_id, [account_of(ctx.db, slot.staff_id)], f"Meeting booked about {child.full_name}",
         _when(slot) + (f"\n{body.topic}" if body.topic else ""))
    ctx.db.commit()
    return with_labels(ctx.db, [slot])[0]


@router.post("/meetings/{slot_id}/cancel", tags=["meetings"])
def cancel_time(slot_id: int, ctx: Ctx = User):
    ctx.need("meetings", "create" if ctx.role in FAMILY else "edit")
    slot = ctx.get(m.MeetingSlot, slot_id, lock=True)
    if slot.student_id is None:
        raise HTTPException(409, "Nobody has booked this time.")
    if ctx.role in FAMILY and slot.booked_by_id != ctx.user.id:
        raise HTTPException(403, "Only the person who booked this meeting can cancel it.")
    name = ctx.db.get(m.Student, slot.student_id).full_name
    tell(ctx.db, slot.school_id, {account_of(ctx.db, slot.staff_id), slot.booked_by_id} - {ctx.user.id},
         f"Meeting about {name} was cancelled", _when(slot))
    slot.student_id = slot.booked_by_id = slot.topic = None
    ctx.db.commit()
    return {"ok": True}
