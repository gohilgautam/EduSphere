"""Subjects and who teaches them."""
from sqlalchemy import UniqueConstraint

from ...core.tables import Base, InSchool, ref, s


class Subject(InSchool, Base):
    __tablename__ = "subjects"
    name = s(80)
    code = s(20)
    __table_args__ = (UniqueConstraint("school_id", "code"),)


class TeachingAssignment(InSchool, Base):
    __tablename__ = "teaching_assignments"
    section_id = ref("sections")
    subject_id = ref("subjects")
    staff_id = ref("staff")
    __table_args__ = (UniqueConstraint("section_id", "subject_id", "staff_id"),)
