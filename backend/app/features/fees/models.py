"""Fee schedules and invoices."""
from sqlalchemy import UniqueConstraint

from ...core.tables import Base, InSchool, choice, day, money, ref, s


class FeeStructure(InSchool, Base):
    __tablename__ = "fee_structures"
    name = s(100, help="For example Term 1 tuition")
    class_id = ref("classes")
    amount = money()
    due_date = day()


class Invoice(InSchool, Base):
    __tablename__ = "invoices"
    __label__ = ("title",)
    student_id = ref("students")
    fee_structure_id = ref("fee_structures", False)
    title = s(120)
    amount = money()
    discount = money(default=0)
    paid = money(default=0, readonly=True)
    due_date = day()
    status = choice("unpaid", "part paid", "paid", default="unpaid", readonly=True)
    __table_args__ = (UniqueConstraint("student_id", "fee_structure_id"),)
