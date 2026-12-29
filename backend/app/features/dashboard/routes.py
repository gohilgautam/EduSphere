"""What the interface needs at the start, and the office dashboard."""
from datetime import timedelta

from fastapi import APIRouter
from sqlalchemy import case, func, select

from ... import models as m
from ...core.config import get_settings
from ...core.guards import User
from ...core.modules import LETTER, MODULES, PERSONAL
from ...core.scope import scoped
from ...core.security import Ctx
from ...records.fields import field_specs
from ...records.registry import RESOURCES, may_add, visible
from ..pictures.service import photos

router = APIRouter()


@router.get("/meta", tags=["app"])
def meta(ctx: Ctx = User):
    """Everything the interface needs: who you are, your modules, and the fields of each list."""
    modules = []
    for mod in MODULES.values():
        actions = [name for name in LETTER if ctx.can(mod.key, name)] if mod.key not in PERSONAL else ["view"]
        if "view" not in actions:
            continue
        lists = [{"key": r.key, "title": r.title, "tab": r.tab, "write": r.write if may_add(ctx, r) else r.write.replace("c", ""),
                  "search": bool(r.search),
                  "approval": r.approval.waiting if r.approval else None, "fields": field_specs(r.model)}
                 for r in RESOURCES.values() if r.module == mod.key and visible(ctx, r)]
        modules.append({"no": mod.no, "key": mod.key, "title": mod.title, "area": mod.area, "about": mod.about,
                        "personal": mod.key in PERSONAL, "actions": actions, "lists": lists})
    s = ctx.school
    school = s and {"id": s.id, "name": s.name, "code": s.code, "currency": s.currency, "timezone": s.timezone,
                    "brand_color": s.brand_color, "logo_url": s.logo_url}
    schools = [{"id": i, "name": n} for i, n in ctx.db.execute(
        select(m.School.id, m.School.name).order_by(m.School.name))] if ctx.role == "super_admin" else []
    cfg = get_settings()
    return {"user": {"id": ctx.user.id, "name": ctx.user.full_name, "username": ctx.user.username, "role": ctx.role,
                     "photo": photos(ctx.db, [ctx.user.id]).get(ctx.user.id)},
            "school": school, "schools": schools, "modules": modules, "today": ctx.today,
            "channels": cfg.channels, "online_payments": bool(cfg.razorpay_key_id and cfg.razorpay_key_secret),
            "unread_chats": ctx.db.scalar(select(func.count()).where(m.ChatMessage.recipient_id == ctx.user.id,
                                                                     m.ChatMessage.read_at.is_(None))),
            "unread": ctx.db.scalar(select(func.count()).where(m.Delivery.user_id == ctx.user.id,
                                                               m.Delivery.read_at.is_(None)))}


def _count(ctx, model, *where):
    return ctx.db.scalar(select(func.count()).select_from(scoped(ctx, model).where(*where).subquery()))


@router.get("/dashboard", tags=["app"])
def dashboard(ctx: Ctx = User):
    ctx.need("dashboard")
    db, today = ctx.db, ctx.today
    if ctx.school_id is None:
        return {"stats": [{"label": "Schools", "value": _count(ctx, m.School)},
                          {"label": "Accounts", "value": _count(ctx, m.User)}],
                "tasks": [{"module": "registration", "count": n, "text": "accounts to activate"}]
                if (n := _count(ctx, m.User, m.User.status == "pending")) else [], "attendance": []}
    stats, tasks, attendance = [], [], []
    if ctx.can("students"):
        stats.append({"label": "Active students", "value": _count(ctx, m.Student, m.Student.status == "active"),
                      "module": "students"})
    if ctx.can("staff"):
        stats.append({"label": "Active staff", "value": _count(ctx, m.Staff, m.Staff.status == "active"),
                      "module": "staff"})
    if ctx.can("student_attendance"):
        A = m.StudentAttendance
        rows = db.execute(select(A.date, func.count(), func.sum(case((A.status.in_(("present", "late")), 1), else_=0)))
                          .where(A.school_id == ctx.school_id, A.date > today - timedelta(days=14), A.date <= today)
                          .group_by(A.date).order_by(A.date)).all()
        attendance = [{"date": d, "marked": n, "present": int(p)} for d, n, p in rows]
        now = next((a for a in attendance if a["date"] == today), None)
        stats.append({"label": "Present today", "module": "student_attendance",
                      "value": f"{round(100 * now['present'] / now['marked'])}%" if now else "Not marked"})
    if ctx.can("fees"):
        I = m.Invoice
        due = I.amount - I.discount - I.paid
        total, late = db.execute(select(func.coalesce(func.sum(due), 0), func.coalesce(
            func.sum(case((I.due_date < today, due), else_=0)), 0)).where(I.school_id == ctx.school_id,
                                                                         I.status != "paid")).one()
        stats += [{"label": "Fees outstanding", "value": float(total), "money": True, "module": "fees"},
                  {"label": "Fees overdue", "value": float(late), "money": True, "module": "fees"}]
    waiting = [("admissions", m.Application, "pending", "applications to review"),
               ("leave", m.LeaveRequest, "pending", "leave requests to decide"),
               ("examinations", m.ExamPaper, "submitted", "mark sheets to approve"),
               ("payroll", m.Payslip, "pending", "payslips to approve"),
               ("registration", m.User, "pending", "accounts to activate")]
    for module, model, status, text in waiting:
        if ctx.can(module, "approve") and (n := _count(ctx, model, model.status == status)):
            tasks.append({"module": module, "count": n, "text": text})
    if ctx.can("library", "edit") and (n := _count(ctx, m.Loan, m.Loan.returned_on.is_(None), m.Loan.due_on < today)):
        tasks.append({"module": "library", "count": n, "text": "books overdue"})
    if ctx.can("inventory", "edit") and (n := _count(ctx, m.Item, m.Item.quantity <= m.Item.reorder_level)):
        tasks.append({"module": "inventory", "count": n, "text": "items to reorder"})
    return {"stats": stats, "tasks": tasks, "attendance": attendance}
