"""Rooms, lessons and cover."""
from sqlalchemy import Column, Time, UniqueConstraint

from ...core.tables import Base, InSchool, child, choice, day, num, ref, s


class Room(InSchool, Base):
    __tablename__ = "rooms"
    name = s(60)
    capacity = num(False)
    branch_id = ref("branches", False)


class TimetableSlot(InSchool, Base):
    __tablename__ = "timetable_slots"
    section_id = ref("sections")
    weekday = choice("Monday", "Tuesday", "Wednesday", "Thursday", "Friday", "Saturday", "Sunday")
    start_time = Column(Time, nullable=False)
    end_time = Column(Time, nullable=False)
    subject_id = ref("subjects")
    staff_id = ref("staff", False)
    room_id = ref("rooms", False)


class Substitution(InSchool, Base):
    __tablename__ = "substitutions"
    slot_id = child("timetable_slots")
    date = day()
    staff_id = ref("staff")
    __table_args__ = (UniqueConstraint("slot_id", "date"),)
