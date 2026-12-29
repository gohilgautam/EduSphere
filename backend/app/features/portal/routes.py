"""Home pages for teachers, parents and students."""
from datetime import timedelta
from typing import Literal

from fastapi import APIRouter, HTTPException
from sqlalchemy import func, select

from ... import models as m
from ...core.guards import FAMILY, User
from ...core.scope import my_staff, my_student_sections, my_students, scoped, taught_sections
from ...core.security import Ctx
from ...records.fields import label, with_labels
from ..consent.routes import consent_forms
from ..planner.routes import _plan
from ..results.report_cards import report_card

router = APIRouter()


@router.get("/portal", tags=["app"])
def portal(ctx: Ctx = User):
    """The home page for teachers, parents and students."""
    day = ctx.today.strftime("%A")
    T = m.TimetableSlot
    if ctx.role == "teacher":
        today = ctx.db.scalars(select(T).where(T.staff_id.in_(my_staff(ctx)), T.weekday == day)
                               .order_by(T.start_time)).all()
        Sub = m.Substitution
        cover = ctx.db.scalars(select(T).join(Sub, Sub.slot_id == T.id).where(
            Sub.staff_id.in_(my_staff(ctx)), Sub.date == ctx.today).order_by(T.start_time)).all()
        sections = ctx.db.scalars(select(m.Section).where(m.Section.id.in_(taught_sections(ctx)))
                                  .order_by(m.Section.name)).all()
        papers = ctx.db.scalars(scoped(ctx, m.ExamPaper).where(m.ExamPaper.status.in_(("draft", "rejected")))
                                .order_by(m.ExamPaper.date)).all()
        work = ctx.db.scalars(scoped(ctx, m.Submission).where(m.Submission.marks.is_(None))
                              .order_by(m.Submission.submitted_at).limit(20)).all()
        marked = set(ctx.db.scalars(select(m.Student.section_id).join(
            m.StudentAttendance, m.StudentAttendance.student_id == m.Student.id).where(
            m.StudentAttendance.date == ctx.today)))
        return {"day": day, "today": with_labels(ctx.db, today), "cover": with_labels(ctx.db, cover), "papers": with_labels(ctx.db, papers),
                "to_grade": with_labels(ctx.db, work),
                "sections": [{"id": x.id, "name": x.name, "marked": x.id in marked} for x in sections]}
    if ctx.role not in ("student", "parent"):
        raise HTTPException(403, "This page is for teachers, parents and students.")
    children = []
    for st in ctx.db.scalars(scoped(ctx, m.Student).order_by(m.Student.full_name)):
        slots = ctx.db.scalars(select(T).where(T.section_id == st.section_id, T.weekday == day)
                               .order_by(T.start_time)).all()
        A, I = m.Assignment, m.Invoice
        done = set(ctx.db.scalars(select(m.Submission.assignment_id).where(m.Submission.student_id == st.id)))
        work = ctx.db.scalars(select(A).where(A.section_id == st.section_id, A.due_at > m.now())
                              .order_by(A.due_at).limit(20)).all()
        child = {"id": st.id, "today": with_labels(ctx.db, slots), **report_card(st.id, None, ctx),
                 "homework": [{**w, "submitted": w["id"] in done} for w in with_labels(ctx.db, work)]}
        if ctx.can("fees"):
            child["invoices"] = with_labels(ctx.db, ctx.db.scalars(
                select(I).where(I.student_id == st.id, I.status != "paid").order_by(I.due_date)).all())
        children.append(child)
    return {"day": day, "children": children}


@router.get("/my/{what}/options", tags=["app"])
def my_options(what: Literal["students", "subjects"], q: str | None = None, ctx: Ctx = User):
    """A family's own children, or the subjects taught in their classes. They can't open the full lists."""
    if ctx.role not in FAMILY:
        raise HTTPException(403, "This list is for parents and students.")
    if what == "students":
        M, stmt = m.Student, select(m.Student).where(m.Student.id.in_(my_students(ctx)))
    else:
        T = m.TeachingAssignment
        M, stmt = m.Subject, select(m.Subject).where(m.Subject.id.in_(
            select(T.subject_id).where(T.section_id.in_(my_student_sections(ctx)))))
    if q:
        stmt = stmt.where(getattr(M, M.__label__[0]).icontains(q, autoescape=True))
    return [{"id": r.id, "label": label(r)} for r in ctx.db.scalars(stmt.order_by(getattr(M, M.__label__[0])))]


@router.get("/todo", tags=["app"])
def todo(ctx: Ctx = User):
    """What is waiting for a teacher, parent or student. Shown on the dashboard and under the bell."""
    db, items = ctx.db, []

    def add(module, count, text, tab=None):
        if count and ctx.can(module):
            items.append({"module": module, "count": count, "text": text, "tab": tab})

    def count(model, *where):
        return db.scalar(select(func.count()).select_from(scoped(ctx, model).where(*where).subquery()))
    if ctx.role not in ("teacher", *FAMILY):
        return items
    C, M = m.ChatMessage, m.MeetingSlot
    add("messages", db.scalar(select(func.count()).where(C.recipient_id == ctx.user.id, C.read_at.is_(None))),
        "unread messages")
    if ctx.role != "student":
        add("meetings", count(M, M.student_id.is_not(None), M.date >= ctx.today), "meetings booked")
    if ctx.role == "teacher":
        add("student_leave", count(m.StudentLeave, m.StudentLeave.status == "pending"), "student leave requests to decide")
        add("doubts", count(m.Doubt, m.Doubt.status == "open"), "student questions to answer")
        S = m.Substitution
        add("timetables", count(S, S.date.between(ctx.today, ctx.today + timedelta(days=7))), "lessons to cover this week")
    elif ctx.role == "parent":
        if ctx.can("consent"):
            add("consent", sum(f["open"] and f["answer"] is None for f in consent_forms(ctx)), "forms to sign")
    elif st := db.scalar(select(m.Student).where(m.Student.user_id == ctx.user.id)):
        Q, now = m.Quiz, m.now()
        taken = select(m.QuizAttempt.quiz_id).where(m.QuizAttempt.student_id == st.id,
                                                    m.QuizAttempt.submitted_at.is_not(None))
        add("quizzes", count(Q, Q.opens_at <= now, Q.closes_at > now, Q.id.not_in(taken)), "quizzes to take")
        if ctx.can("planner"):
            add("planner", sum(i["remind"] and i["kind"] != "quiz" for i in _plan(ctx, st)), "due soon in your planner")
        add("library", count(m.BookReservation, m.BookReservation.status == "ready"), "reserved books to collect",
            "book_reservations")
    return items
