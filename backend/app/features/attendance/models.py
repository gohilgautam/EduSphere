"""Student and staff attendance."""
from sqlalchemy import UniqueConstraint

from ...core.tables import Base, InSchool, choice, day, ref, s

ATTENDANCE = ("present", "absent", "late", "excused")
STAFF_DAY = ("present", "absent", "late", "leave")


class StudentAttendance(InSchool, Base):
    __tablename__ = "student_attendance"
    student_id = ref("students")
    date = day()
    status = choice(*ATTENDANCE)
    note = s(200, False)
    __table_args__ = (UniqueConstraint("student_id", "date"),)


class StaffAttendance(InSchool, Base):
    __tablename__ = "staff_attendance"
    staff_id = ref("staff")
    date = day()
    status = choice(*STAFF_DAY)
    note = s(200, False)
    __table_args__ = (UniqueConstraint("staff_id", "date"),)
