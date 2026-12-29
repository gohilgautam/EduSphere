"""Meeting times."""
from sqlalchemy import Column, Time, UniqueConstraint

from ...core.tables import Base, InSchool, by, day, ref, s


class MeetingSlot(InSchool, Base):
    __tablename__ = "meeting_slots"
    staff_id = ref("staff", readonly=True)
    date = day()
    start_time = Column(Time, nullable=False)
    end_time = Column(Time, nullable=False)
    place = s(120, False)
    student_id = ref("students", False, readonly=True)
    booked_by_id = by()
    topic = s(300, False, readonly=True)
    __table_args__ = (UniqueConstraint("staff_id", "date", "start_time"),)
