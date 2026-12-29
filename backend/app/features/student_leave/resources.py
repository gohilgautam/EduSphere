"""Student leave: the list and its rules."""
from fastapi import HTTPException
from sqlalchemy import select

from ... import models as m
from ...core.notices import account_of, parents_of, tell
from ...core.resource import Approval, Resource as R, bad
from ...core.rules import _pupil, _stamp


def _student_leave(ctx, row, changed):
    if row.end_date < row.start_date:
        bad("The end can't be before the start.")
    if (row.end_date - row.start_date).days > 60:
        bad("Ask for at most 60 days at a time.")


def _told_leave(ctx, row):
    st = ctx.db.get(m.Student, row.student_id)
    section = ctx.db.get(m.Section, st.section_id) if st.section_id else None
    if section and section.class_teacher_id:
        tell(ctx.db, row.school_id, [account_of(ctx.db, section.class_teacher_id)], f"Leave request for {st.full_name}",
             f"{row.start_date:%d %b} to {row.end_date:%d %b}: {row.reason}")


def _decide_student_leave(ctx, row, approved):
    st, A = ctx.db.get(m.Student, row.student_id), m.StudentAttendance
    if approved:  # days already marked absent become excused; later days are filled in when attendance is taken
        for day in ctx.db.scalars(select(A).where(A.student_id == st.id, A.status == "absent",
                                                  A.date.between(row.start_date, row.end_date))):
            day.status = "excused"
    tell(ctx.db, row.school_id, {row.created_by_id, *parents_of(ctx.db, st.id)},
         f"Leave {'approved' if approved else 'not approved'} for {st.full_name}",
         f"{row.start_date:%d %b} to {row.end_date:%d %b}")


def _pending_only(ctx, row, changed):
    if row.status != "pending":
        raise HTTPException(409, "This request has already been decided.")


RESOURCES = [
    R("student_leaves", m.StudentLeave, "student_leave", "Student leave requests", "cd",
      before=(_pupil, _student_leave, _stamp), after_create=_told_leave, before_delete=(_pending_only,),
      approval=Approval("pending", check=_decide_student_leave), order="-start_date"),
]
