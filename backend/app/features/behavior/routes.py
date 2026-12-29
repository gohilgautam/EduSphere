"""A student's badges."""
from fastapi import APIRouter
from sqlalchemy import func, select

from ... import models as m
from ...core.guards import User
from ...core.security import Ctx

router = APIRouter()


@router.get("/badges/{student_id}", tags=["behavior"])
def badges(student_id: int, ctx: Ctx = User):
    """Badges given by staff, and ones earned from attendance, homework, marks and clubs."""
    ctx.need("behavior")
    st, db = ctx.get(m.Student, student_id), ctx.db
    given = [{"title": a.title, "kind": a.kind, "about": a.reason, "on": a.awarded_on} for a in db.scalars(
        select(m.Achievement).where(m.Achievement.student_id == st.id).order_by(m.Achievement.awarded_on.desc()))]
    A, S, W = m.StudentAttendance, m.Submission, m.Assignment
    recent = db.scalars(select(A.status).where(A.student_id == st.id, A.status != "excused", A.date <= ctx.today)
                        .order_by(A.date.desc()).limit(30)).all()
    earned = []
    if len(recent) >= 20 and "absent" not in recent:
        earned.append(("Never missed a day", "attendance", f"Here for the last {len(recent)} school days"))
    handed = db.scalar(select(func.count()).where(S.student_id == st.id))
    due = db.scalar(select(func.count()).where(W.section_id == st.section_id, W.due_at < m.now())) if st.section_id else 0
    on_time = db.scalar(select(func.count(S.id)).join(W, W.id == S.assignment_id).where(
        S.student_id == st.id, W.section_id == st.section_id, W.due_at < m.now()))
    if due >= 5 and on_time >= due:
        earned.append(("Homework hero", "homework", "Handed in every piece of homework"))
    elif handed >= 10:
        earned.append(("Steady worker", "homework", "Handed in 10 or more pieces of homework"))
    got, out_of = db.execute(select(func.sum(m.Mark.marks), func.sum(m.ExamPaper.max_marks)).join(
        m.ExamPaper, m.ExamPaper.id == m.Mark.paper_id).where(m.Mark.student_id == st.id,
                                                             m.ExamPaper.status == "published")).one()
    if out_of and got is not None and got * 100 / out_of >= 80:
        earned.append(("High achiever", "academics", "Average marks of 80% or more"))
    clubs = db.scalar(select(func.count()).where(m.ClubMember.student_id == st.id))
    if clubs:
        earned.append(("Team player", "activities", "Joined a school club"))
    return given + [{"title": t, "kind": k, "about": a, "on": None} for t, k, a in earned]
