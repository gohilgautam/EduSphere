"""Exams, papers and the grade scale."""
from sqlalchemy import Column, Time, UniqueConstraint

from ...core.tables import Base, InSchool, choice, day, num, ref, s


class Exam(InSchool, Base):
    __tablename__ = "exams"
    name = s(100)
    term_id = ref("terms", False)
    start_date = day()
    end_date = day()


class ExamPaper(InSchool, Base):
    __tablename__ = "exam_papers"
    __label__ = ("title",)
    title = s(300, False, readonly=True)
    exam_id = ref("exams")
    section_id = ref("sections")
    subject_id = ref("subjects")
    date = day()
    start_time = Column(Time)
    max_marks = num(default=100, minimum=1)
    pass_marks = num(default=35)
    status = choice("draft", "submitted", "approved", "rejected", "published", default="draft", readonly=True)
    __table_args__ = (UniqueConstraint("exam_id", "section_id", "subject_id"),)


class GradeBand(InSchool, Base):
    __tablename__ = "grade_bands"
    __label__ = ("grade",)
    grade = s(5)
    min_percent = num()
    description = s(60, False)
    __table_args__ = (UniqueConstraint("school_id", "grade"),)
