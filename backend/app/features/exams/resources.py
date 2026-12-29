"""Exams, papers and the grade scale: lists and rules."""
from fastapi import HTTPException

from ... import models as m
from ...core.resource import Approval, Resource as R, bad


def _paper(ctx, row, changed):
    if row.id and row.status in ("submitted", "approved", "published"):
        raise HTTPException(409, "This paper has been submitted, so it can't be edited.")
    if row.pass_marks > row.max_marks:
        bad("Pass marks can't be higher than maximum marks.")
    get = ctx.db.get
    row.title = f"{get(m.Exam, row.exam_id).name} · {get(m.Subject, row.subject_id).name} · " \
                f"{get(m.Section, row.section_id).name}"


RESOURCES = [
    R("exams", m.Exam, "examinations", "Exams", search=("name",), order="-start_date"),
    R("exam_papers", m.ExamPaper, "examinations", "Papers", before=(_paper,), search=("title",), order="-date",
      approval=Approval("submitted")),
    R("grade_bands", m.GradeBand, "examinations", "Grade scale", order="-min_percent"),
]
