"""Salaries and payslips: lists and rules."""
from fastapi import HTTPException

from ... import models as m
from ...core.resource import Approval, Resource as R


def _decide_payslip(ctx, row, approved):
    if ctx.db.get(m.Staff, row.staff_id).user_id == ctx.user.id:
        raise HTTPException(403, "Someone else must decide your own payslip.")


RESOURCES = [
    R("payslips", m.Payslip, "payroll", "Payslips", "", approval=Approval("pending", check=_decide_payslip),
      order="-month"),
    R("salary_structures", m.SalaryStructure, "payroll", "Salaries"),
]
