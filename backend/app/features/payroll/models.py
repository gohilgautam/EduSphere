"""Salaries and payslips."""
from sqlalchemy import Column, ForeignKey, UniqueConstraint

from ...core.tables import Base, InSchool, choice, day, money, ref, s


class SalaryStructure(InSchool, Base):
    __tablename__ = "salary_structures"
    staff_id = Column(ForeignKey("staff.id"), nullable=False, unique=True)
    basic = money()
    allowances = money(default=0)
    deductions = money(default=0)


class Payslip(InSchool, Base):
    __tablename__ = "payslips"
    staff_id = ref("staff")
    month = s(7)
    basic = money()
    allowances = money(default=0)
    deductions = money(default=0)
    unpaid_leave = money(default=0)
    net = money()
    status = choice("pending", "approved", "rejected", "paid", default="pending", readonly=True)
    paid_on = day(False, readonly=True)
    __table_args__ = (UniqueConstraint("staff_id", "month"),)
