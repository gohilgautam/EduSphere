"""Marks and report card remarks."""
from sqlalchemy import Column, Numeric, UniqueConstraint

from ...core.tables import Base, InSchool, by, flag, ref, s, text


class Mark(InSchool, Base):
    __tablename__ = "marks"
    paper_id = ref("exam_papers")
    student_id = ref("students")
    marks = Column(Numeric(6, 2))
    absent = flag()
    remark = s(200, False)
    __table_args__ = (UniqueConstraint("paper_id", "student_id"),)


class ReportRemark(InSchool, Base):
    __tablename__ = "report_remarks"
    student_id = ref("students")
    exam_id = ref("exams")
    remark = text(True)
    created_by_id = by()
    __table_args__ = (UniqueConstraint("student_id", "exam_id", "created_by_id"),)
