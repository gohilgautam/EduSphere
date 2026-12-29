"""Making and paying payslips."""
from calendar import monthrange
from datetime import date
from decimal import Decimal

from fastapi import APIRouter, HTTPException
from pydantic import BaseModel, Field
from sqlalchemy import or_, select

from ... import models as m
from ...core.guards import User
from ...core.security import Ctx

router = APIRouter()


CENT = Decimal("0.01")


class Month(BaseModel):
    month: str = Field(pattern=r"^20\d\d-(0[1-9]|1[0-2])$")


@router.post("/payroll/run", tags=["payroll"])
def run_payroll(body: Month, ctx: Ctx = User):
    """Make payslips for staff who don't have one. Rejected payslips are recalculated."""
    ctx.need("payroll", "create")
    school_id = ctx.need_school()
    ctx.db.execute(select(m.School.id).where(m.School.id == school_id).with_for_update())
    year, month = map(int, body.month.split("-"))
    first, days = date(year, month, 1), monthrange(year, month)[1]
    last = date(year, month, days)
    P, L, made = m.Payslip, m.LeaveRequest, 0
    slips = {p.staff_id: p for p in ctx.db.scalars(select(P).where(P.school_id == school_id, P.month == body.month))}
    rows = ctx.db.execute(select(m.Staff, m.SalaryStructure).join(m.SalaryStructure,
                                                                  m.SalaryStructure.staff_id == m.Staff.id)
                          .where(m.Staff.school_id == school_id, m.Staff.status != "left",
                                 or_(m.Staff.joined_on.is_(None), m.Staff.joined_on <= last)))
    for staff, pay in rows.all():
        slip = slips.get(staff.id)
        if slip and slip.status != "rejected":
            continue
        unpaid = sum((min(l.end_date, last) - max(l.start_date, first)).days + 1 for l in ctx.db.scalars(
            select(L).where(L.staff_id == staff.id, L.kind == "unpaid", L.status == "approved",
                            L.start_date <= last, L.end_date >= first)))
        gross = pay.basic + pay.allowances
        cut = (gross * min(unpaid, days) / days).quantize(CENT)
        if slip is None:
            slip = P(school_id=school_id, staff_id=staff.id, month=body.month)
            ctx.db.add(slip)
        slip.basic, slip.allowances, slip.deductions, slip.unpaid_leave = pay.basic, pay.allowances, pay.deductions, cut
        slip.net, slip.status = max(gross - pay.deductions - cut, Decimal(0)), "pending"
        made += 1
    ctx.log("payroll run", "payslips", None, {"month": body.month, "payslips": made})
    ctx.db.commit()
    return {"created": made}


@router.post("/payslips/{slip_id}/pay", tags=["payroll"])
def pay_slip(slip_id: int, ctx: Ctx = User):
    ctx.need("payroll", "edit")
    slip = ctx.get(m.Payslip, slip_id, lock=True)
    if slip.status != "approved":
        raise HTTPException(409, "Only approved payslips can be marked as paid.")
    slip.status, slip.paid_on = "paid", ctx.today
    ctx.log("salary paid", "payslips", slip.id)
    ctx.db.commit()
    return {"status": slip.status}
