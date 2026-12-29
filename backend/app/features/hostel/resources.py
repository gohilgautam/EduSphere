"""Hostels: lists and rules."""
from fastapi import HTTPException
from sqlalchemy import func, select

from ... import models as m
from ...core.resource import Resource as R


def _allocation(ctx, row, changed):
    A = m.HostelAllocation
    row.start_date = row.start_date or ctx.today
    room = ctx.db.scalar(select(m.HostelRoom).where(m.HostelRoom.id == row.room_id).with_for_update())
    current = select(func.count()).where(A.end_date.is_(None), A.id != (row.id or 0))
    if ctx.db.scalar(current.where(A.room_id == room.id)) >= room.beds:
        raise HTTPException(409, "This room is full.")
    if ctx.db.scalar(current.where(A.student_id == row.student_id)):
        raise HTTPException(409, "This student already has a room. End that stay first.")


RESOURCES = [
    R("hostel_allocations", m.HostelAllocation, "hostel", "Room allocation", "cd", before=(_allocation,)),
    R("hostel_rooms", m.HostelRoom, "hostel", "Rooms", search=("name",), order="name"),
    R("hostels", m.Hostel, "hostel", "Hostels", search=("name",), order="name"),
    R("hostel_attendance", m.HostelAttendance, "hostel", "Attendance records", "", order="-date"),
]
