"""Rooms and lessons: lists and rules."""
from fastapi import HTTPException
from sqlalchemy import or_, select

from ... import models as m
from ...core.resource import Resource as R, bad


def _timetable(ctx, row, changed):
    if row.end_time <= row.start_time:
        bad("The end time must be after the start time.")
    T = m.TimetableSlot
    # One writer at a time per school, so two people can't book the same room together.
    ctx.db.execute(select(m.School.id).where(m.School.id == row.school_id).with_for_update())
    same = [("section_id", "This class"), ("room_id", "This room"), ("staff_id", "This teacher")]
    for clash in ctx.db.scalars(select(T).where(
            T.school_id == row.school_id, T.id != (row.id or 0), T.weekday == row.weekday,
            T.start_time < row.end_time, T.end_time > row.start_time,
            or_(*[getattr(T, f) == getattr(row, f) for f, _ in same if getattr(row, f)]))):
        who = next(label for f, label in same if getattr(row, f) and getattr(row, f) == getattr(clash, f))
        raise HTTPException(409, f"{who} already has a lesson on {row.weekday} from "
                                 f"{clash.start_time:%H:%M} to {clash.end_time:%H:%M}.")


RESOURCES = [
    R("rooms", m.Room, "timetables", "Rooms", search=("name",), order="name"),
    R("timetable_slots", m.TimetableSlot, "timetables", "Lessons", before=(_timetable,), order="start_time"),
]
