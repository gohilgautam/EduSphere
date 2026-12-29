"""Comparing branches."""
from datetime import timedelta

from fastapi import APIRouter
from sqlalchemy import case, func, select

from ... import models as m
from ...core.guards import User
from ...core.scope import scoped
from ...core.security import Ctx

router = APIRouter()


@router.get("/branches/compare", tags=["app"])
def compare_branches(ctx: Ctx = User):
    ctx.need("branches")
    sid = ctx.need_school()
    St, A, I = m.Student, m.StudentAttendance, m.Invoice
    since = ctx.today - timedelta(days=30)
    came = func.sum(case((A.status.in_(("present", "late")), 1), else_=0))
    def by(stmt):
        return dict(ctx.db.execute(stmt.group_by(St.branch_id)).all())
    students = by(select(St.branch_id, func.count()).where(St.school_id == sid, St.status == "active"))
    rate = by(select(St.branch_id, 100.0 * came / func.count()).join(A, A.student_id == St.id)
              .where(St.school_id == sid, A.date >= since))
    owed = by(select(St.branch_id, func.sum(I.amount - I.discount - I.paid)).join(I, I.student_id == St.id)
              .where(St.school_id == sid, I.status != "paid"))
    staff = dict(ctx.db.execute(select(m.Staff.branch_id, func.count()).where(
        m.Staff.school_id == sid, m.Staff.status == "active").group_by(m.Staff.branch_id)).all())
    rows = [(b.id, b.name) for b in ctx.db.scalars(scoped(ctx, m.Branch).order_by(m.Branch.name))]
    if None in students or None in staff:
        rows.append((None, "No branch set"))
    return [{"branch": name, "students": students.get(i, 0), "staff": staff.get(i, 0),
             "attendance": round(float(rate[i]), 1) if rate.get(i) is not None else None,
             "outstanding": float(owed.get(i) or 0) if ctx.can("fees") else None} for i, name in rows]
