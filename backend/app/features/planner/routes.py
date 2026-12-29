"""Homework, exams, quizzes and tasks in one planner."""
from datetime import timedelta

from fastapi import APIRouter
from sqlalchemy import or_, select

from ... import models as m
from ...core.guards import User, pupil
from ...core.scope import scoped
from ...core.security import Ctx

router = APIRouter()


def _plan(ctx: Ctx, st: m.Student) -> list[dict]:
    db, today, here, now = ctx.db, ctx.today, ctx.now_local.tzinfo, m.now()
    W, P, Q, T = m.Assignment, m.ExamPaper, m.Quiz, m.StudyTask
    names = dict(db.execute(select(m.Subject.id, m.Subject.name).where(m.Subject.school_id == st.school_id)).all())
    items = []

    def add(kind, row_id, title, day, sub=None, done=False, remind=None, module=None):
        items.append({"kind": kind, "id": row_id, "title": title, "date": day, "sub": sub, "done": done, "module": module,
                      "remind": not done and today >= (remind or day - timedelta(days=1))})
    if ctx.can("homework"):
        done = set(db.scalars(select(m.Submission.assignment_id).where(m.Submission.student_id == st.id)))
        for w in db.scalars(scoped(ctx, W).where(W.due_at > now).order_by(W.due_at).limit(50)):
            add("homework", w.id, w.title, w.due_at.astimezone(here).date(), names.get(w.subject_id), w.id in done,
                module="homework")
    if ctx.can("examinations"):
        for p in db.scalars(scoped(ctx, P).where(P.date >= today).order_by(P.date).limit(50)):
            add("exam", p.id, p.title, p.date, names.get(p.subject_id), module="examinations")
    if ctx.can("quizzes"):
        done = set(db.scalars(select(m.QuizAttempt.quiz_id).where(m.QuizAttempt.student_id == st.id)))
        for q in db.scalars(scoped(ctx, Q).where(Q.closes_at > now).order_by(Q.closes_at).limit(50)):
            add("quiz", q.id, q.title, q.closes_at.astimezone(here).date(), names.get(q.subject_id), q.id in done,
                module="quizzes")
    for t in db.scalars(scoped(ctx, T).where(or_(T.done.is_(False), T.due_on >= today)).order_by(T.due_on).limit(100)):
        add("task", t.id, t.title, t.due_on, t.notes, t.done, t.remind_on, "planner")
    return sorted(items, key=lambda i: (i["date"], i["title"]))


@router.get("/planner", tags=["planner"])
def planner(ctx: Ctx = User):
    ctx.need("planner")
    return _plan(ctx, pupil(ctx))
