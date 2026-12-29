"""Report cards."""
from fastapi import APIRouter
from sqlalchemy import func, select

from ... import models as m
from ...core.guards import User
from ...core.security import Ctx

router = APIRouter()


BANDS = [(90, "A+"), (80, "A"), (70, "B"), (60, "C"), (50, "D"), (35, "E"), (0, "F")]


def _grader(ctx, school_id):
    G = m.GradeBand
    bands = ctx.db.execute(select(G.min_percent, G.grade).where(G.school_id == school_id)
                           .order_by(G.min_percent.desc())).all() or BANDS
    return lambda pct: next((g for low, g in bands if pct >= low), "")


@router.get("/report-card/{student_id}", tags=["exams"])
def report_card(student_id: int, exam_id: int | None = None, ctx: Ctx = User):
    """Published results, grouped by exam."""
    ctx.need("results")
    st = ctx.get(m.Student, student_id)
    P, M = m.ExamPaper, m.Mark
    stmt = (select(m.Exam, m.Subject.name, P, M).join(P, P.exam_id == m.Exam.id).join(M, M.paper_id == P.id)
            .join(m.Subject, m.Subject.id == P.subject_id)
            .where(M.student_id == st.id, P.status == "published").order_by(m.Exam.start_date.desc(), m.Subject.name))
    if exam_id:
        stmt = stmt.where(m.Exam.id == exam_id)
    grade, exams = _grader(ctx, st.school_id), {}
    for exam, subject, paper, mark in ctx.db.execute(stmt):
        got = float(mark.marks or 0)
        pct = 100 * got / paper.max_marks
        e = exams.setdefault(exam.id, {"id": exam.id, "name": exam.name, "subjects": []})
        e["subjects"].append({"subject": subject, "marks": None if mark.absent else got, "max": paper.max_marks,
                              "absent": mark.absent, "grade": "Absent" if mark.absent else grade(pct),
                              "passed": not mark.absent and got >= paper.pass_marks, "remark": mark.remark})
    for e in exams.values():
        total, out_of = sum(x["marks"] or 0 for x in e["subjects"]), sum(x["max"] for x in e["subjects"])
        pct = round(100 * total / out_of, 1)
        e |= {"total": total, "out_of": out_of, "percent": pct, "grade": grade(pct),
              "passed": all(x["passed"] for x in e["subjects"])}
    R = m.ReportRemark
    for exam_id_, remark, name in ctx.db.execute(select(R.exam_id, R.remark, m.User.full_name).join(
            m.User, m.User.id == R.created_by_id).where(R.student_id == st.id).order_by(R.id)):
        if exam_id_ in exams:
            exams[exam_id_].setdefault("remarks", []).append({"by": name, "text": remark})
    section = ctx.db.get(m.Section, st.section_id) if st.section_id else None
    return {"student": {"id": st.id, "name": st.full_name, "number": st.admission_no,
                        "section": section.name if section else None},
            "attendance": _attendance_summary(ctx, st.id), "exams": list(exams.values())}


def _attendance_summary(ctx, student_id):
    A = m.StudentAttendance
    counts = dict(ctx.db.execute(select(A.status, func.count()).where(A.student_id == student_id)
                                 .group_by(A.status)).all())
    total = sum(counts.values())
    came = counts.get("present", 0) + counts.get("late", 0)
    return {**counts, "days": total, "percent": round(100 * came / total, 1) if total else None}
