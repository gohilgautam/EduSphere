"""Staff records."""
from sqlalchemy import Column, ForeignKey, UniqueConstraint

from ...core.tables import Base, InSchool, choice, day, ref, s


class Staff(InSchool, Base):
    __tablename__ = "staff"
    __label__ = ("full_name", "employee_no")
    employee_no = s(30)
    full_name = s()
    position = s(80)
    department = s(80, False)
    branch_id = ref("branches", False)
    phone = s(20, False)
    email = s(200, False)
    joined_on = day(False)
    status = choice("active", "on leave", "left", default="active")
    user_id = Column(ForeignKey("users.id"), unique=True, info={"help": "The staff member's sign-in account"})
    __table_args__ = (UniqueConstraint("school_id", "employee_no"),)
