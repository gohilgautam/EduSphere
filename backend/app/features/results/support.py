"""Students who need help."""
from datetime import timedelta

from fastapi import APIRouter
from sqlalchemy import func, select

from ... import models as m
from ...core.guards import User, staff_only
from ...core.scope import scoped
from ...core.security import Ctx

router = APIRouter()


LOW_ATTENDANCE, LOW_MARKS = 75, 40


@router.get("/support", tags=["results"])
def needs_help(ctx: Ctx = User):
    """Students whose attendance over 60 days or published marks are low."""
    staff_only(ctx)
    ctx.need("results")
    ctx.need("student_attendance")
    A, M, P = m.StudentAttendance, m.Mark, m.ExamPaper
    students = scoped(ctx, m.Student).where(m.Student.status == "active").subquery()
    came = {i: (days, 100 * n / days) for i, days, n in ctx.db.execute(
        select(A.student_id, func.count(), func.count().filter(A.status.in_(("present", "late"))))
        .where(A.student_id.in_(select(students.c.id)), A.date > ctx.today - timedelta(days=60), A.status != "excused")
        .group_by(A.student_id))}
    marks = {i: float(got or 0) * 100 / out_of for i, got, out_of in ctx.db.execute(
        select(M.student_id, func.sum(M.marks), func.sum(P.max_marks)).join(P, P.id == M.paper_id)
        .where(M.student_id.in_(select(students.c.id)), P.status == "published", M.absent.is_(False))
        .group_by(M.student_id))}
    out = []
    for i, name, number, section in ctx.db.execute(
            select(students.c.id, students.c.full_name, students.c.admission_no, m.Section.name)
            .outerjoin(m.Section, m.Section.id == students.c.section_id)):
        days, percent = came.get(i, (0, None))
        low = days >= 5 and percent < LOW_ATTENDANCE
        weak = i in marks and marks[i] < LOW_MARKS
        if low or weak:
            out.append({"id": i, "name": name, "number": number, "section": section,
                        "attendance": None if percent is None else round(percent, 1),
                        "marks": round(marks[i], 1) if i in marks else None, "low_attendance": low, "low_marks": weak})
    return sorted(out, key=lambda r: (-(r["low_attendance"] + r["low_marks"]), r["name"]))
