"""Homework and the work handed in."""
from sqlalchemy import Column, Numeric, UniqueConstraint

from ...core.tables import Base, InSchool, moment, num, ref, s, text


class Assignment(InSchool, Base):
    __tablename__ = "assignments"
    __label__ = ("title",)
    title = s(200)
    section_id = ref("sections")
    subject_id = ref("subjects")
    due_at = moment()
    max_marks = num(default=10, minimum=1)
    instructions = text()
    file_id = ref("files", False)


class Submission(InSchool, Base):
    __tablename__ = "submissions"
    assignment_id = ref("assignments")
    student_id = ref("students")
    answer = text()
    file_id = ref("files", False)
    submitted_at = moment()
    marks = Column(Numeric(6, 2))
    feedback = text()
    __table_args__ = (UniqueConstraint("assignment_id", "student_id"),)
