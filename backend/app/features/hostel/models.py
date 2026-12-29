"""Hostels, rooms, stays and attendance."""
from sqlalchemy import UniqueConstraint

from ...core.tables import Base, InSchool, choice, day, num, ref, s, text


class Hostel(InSchool, Base):
    __tablename__ = "hostels"
    name = s(100)
    kind = choice("girls", "boys", "mixed", default="mixed")
    warden_id = ref("users", False)
    address = text()


class HostelRoom(InSchool, Base):
    __tablename__ = "hostel_rooms"
    hostel_id = ref("hostels")
    name = s(40)
    beds = num(default=2, minimum=1)


class HostelAllocation(InSchool, Base):
    __tablename__ = "hostel_allocations"
    room_id = ref("hostel_rooms")
    student_id = ref("students")
    start_date = day(False)
    end_date = day(False, readonly=True)


class HostelAttendance(InSchool, Base):
    __tablename__ = "hostel_attendance"
    student_id = ref("students")
    date = day()
    status = choice("present", "absent", "late", "excused")
    note = s(200, False)
    __table_args__ = (UniqueConstraint("student_id", "date"),)
