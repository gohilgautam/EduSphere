"""Staff leave: lists and rules."""
from fastapi import HTTPException
from sqlalchemy import func, select

from ... import models as m
from ...core.resource import Approval, Resource as R, bad


def _leave(ctx, row, changed):
    mine = ctx.db.scalar(select(m.Staff.id).where(m.Staff.user_id == ctx.user.id))
    row.staff_id = row.staff_id or mine
    if row.staff_id is None:
        bad("Your account isn't linked to a staff record. Ask the school office to link it.")
    if row.staff_id != mine and not ctx.can("leave", "edit"):
        bad("Choose your own staff record.")
    if row.id and row.status != "pending":
        raise HTTPException(409, "This request has already been decided.")
    check_leave_balance(ctx, row)


def leave_days(start, end):
    return (end - start).days + 1


def leave_used(ctx, staff_id, kind, year, skip=0):
    L = m.LeaveRequest
    rows = ctx.db.scalars(select(L).where(L.staff_id == staff_id, L.kind == kind, L.status == "approved", L.id != skip,
                                          func.extract("year", L.start_date) == year))
    return sum(leave_days(r.start_date, r.end_date) for r in rows)


def check_leave_balance(ctx, row):
    if row.end_date < row.start_date:
        bad("The end date can't be before the start date.")
    if row.kind == "unpaid":
        return
    B, year = m.LeaveBalance, row.start_date.year
    allowed = ctx.db.scalar(select(B.days).where(B.staff_id == row.staff_id, B.kind == row.kind, B.year == year))
    if allowed is None:
        return  # the school hasn't set a limit
    left = allowed - leave_used(ctx, row.staff_id, row.kind, year, row.id or 0)
    if leave_days(row.start_date, row.end_date) > left:
        bad(f"Only {left} days of {row.kind} leave are left in {year}.")


def _decide_leave(ctx, row, approved):
    if ctx.db.get(m.Staff, row.staff_id).user_id == ctx.user.id:
        raise HTTPException(403, "Someone else must decide your own leave request.")
    if approved:
        check_leave_balance(ctx, row)


RESOURCES = [
    R("leave_requests", m.LeaveRequest, "leave", "Leave requests", before=(_leave,),
      approval=Approval("pending", check=_decide_leave), order="-start_date"),
    R("leave_balances", m.LeaveBalance, "leave", "Yearly allowance", order="-year", create_needs="edit"),
]
