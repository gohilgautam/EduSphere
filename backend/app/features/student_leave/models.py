"""Leave that families ask for."""
from ...core.tables import Base, InSchool, by, choice, day, ref, text


class StudentLeave(InSchool, Base):
    __tablename__ = "student_leaves"
    student_id = ref("students", optional=True)
    start_date = day()
    end_date = day()
    reason = text(True)
    status = choice("pending", "approved", "rejected", default="pending", readonly=True)
    created_by_id = by()
