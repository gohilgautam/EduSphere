"""Students' questions: the list and its rules."""
from fastapi import HTTPException
from sqlalchemy import select

from ... import models as m
from ...core.notices import tell
from ...core.resource import Resource as R, bad
from ...core.scope import my_students


def _doubt(ctx, row, changed):
    if ctx.role != "student":
        raise HTTPException(403, "Only students can ask questions here.")
    st = ctx.db.get(m.Student, ctx.db.scalar(my_students(ctx)) or 0)
    if st is None or st.section_id is None:
        bad("Your account isn't linked to a class yet. Ask the school office to link it.")
    T, lesson = m.TeachingAssignment, row.lesson_id and ctx.db.get(m.Lesson, row.lesson_id)
    if lesson and (lesson.section_id, lesson.subject_id) != (st.section_id, row.subject_id):
        bad("That lesson belongs to another subject or class.")
    if not ctx.db.scalar(select(T.id).where(T.section_id == st.section_id, T.subject_id == row.subject_id).limit(1)):
        bad("Nobody teaches that subject in your class yet.")
    row.student_id, row.section_id = st.id, st.section_id


def _told_doubt(ctx, row):
    T, st = m.TeachingAssignment, ctx.db.get(m.Student, row.student_id)
    staff = select(m.Staff.user_id).join(T, T.staff_id == m.Staff.id).where(T.section_id == row.section_id,
                                                                            T.subject_id == row.subject_id)
    tell(ctx.db, row.school_id, ctx.db.scalars(staff).all(), f"Question from {st.full_name}", row.question)


RESOURCES = [
    R("doubts", m.Doubt, "doubts", "Questions", "c", before=(_doubt,), after_create=_told_doubt,
      search=("question",)),
]
