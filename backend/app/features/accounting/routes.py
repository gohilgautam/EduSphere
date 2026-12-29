"""Statements and matching payments."""
from datetime import date

from fastapi import APIRouter
from sqlalchemy import func, select

from ... import models as m
from ...core.guards import User
from ...core.security import Ctx
from ...records.fields import with_labels

router = APIRouter()


@router.post("/payments/{payment_id}/reconcile", tags=["accounting"])
def reconcile(payment_id: int, ctx: Ctx = User):
    ctx.need("accounting", "edit")
    p = ctx.get(m.Payment, payment_id, lock=True)
    p.reconciled = not p.reconciled
    ctx.log("reconcile", "payments", p.id, {"reconciled": p.reconciled})
    ctx.db.commit()
    return {"reconciled": p.reconciled}


@router.get("/accounting/statement", tags=["accounting"])
def statement(start: date, end: date, ctx: Ctx = User):
    ctx.need("accounting")
    sid = ctx.need_school()
    P, L, S = m.Payment, m.LedgerEntry, m.Payslip
    # Payments are timestamps, so compare them as dates in the school's own time zone.
    paid_day = func.date(func.timezone(ctx.school.timezone, P.paid_at))
    received = [P.school_id == sid, P.status == "received", paid_day >= start, paid_day <= end]
    entries = [L.school_id == sid, L.date >= start, L.date <= end]
    total = lambda stmt: float(ctx.db.scalar(stmt) or 0)  # noqa: E731
    income = [{"category": "Student fees", "amount": total(select(func.sum(P.amount)).where(*received))}]
    expense = [{"category": "Salaries", "amount": total(select(func.sum(S.net)).where(
        S.school_id == sid, S.status == "paid", S.paid_on >= start, S.paid_on <= end))}]
    for kind, category, amount in ctx.db.execute(select(L.kind, L.category, func.sum(L.amount)).where(*entries)
                                                 .group_by(L.kind, L.category).order_by(L.category)):
        (income if kind == "income" else expense).append({"category": category, "amount": float(amount)})
    a, b = sum(x["amount"] for x in income), sum(x["amount"] for x in expense)
    pending = ctx.db.scalars(select(P).where(*received, P.reconciled.is_(False)).order_by(P.paid_at)).all()
    return {"income": income, "expense": expense, "total_income": a, "total_expense": b, "net": a - b,
            "unreconciled_payments": with_labels(ctx.db, pending[:200]),
            "unreconciled_entries": ctx.db.scalar(select(func.count()).where(*entries, L.reconciled.is_(False)))}
