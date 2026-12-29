"""Students, guardians and movements between classes."""
from sqlalchemy import Column, ForeignKey, UniqueConstraint

from ...core.tables import GENDERS, Base, InSchool, choice, day, ref, s, text


class Student(InSchool, Base):
    __tablename__ = "students"
    __label__ = ("full_name", "admission_no")
    admission_no = s(30)
    full_name = s()
    section_id = ref("sections", False)
    branch_id = ref("branches", False)
    date_of_birth = day(False)
    gender = choice(*GENDERS, req=False)
    phone = s(20, False)
    address = text()
    blood_group = s(5, False)
    admitted_on = day(False)
    status = choice("active", "transferred", "graduated", "withdrawn", default="active")
    user_id = Column(ForeignKey("users.id"), unique=True, info={"help": "The student's sign-in account"})
    __table_args__ = (UniqueConstraint("school_id", "admission_no"),)


class Guardian(InSchool, Base):
    __tablename__ = "guardians"
    student_id = ref("students")
    name = s()
    relationship = choice("mother", "father", "guardian", "other", default="guardian")
    phone = s(20, False)
    email = s(200, False)
    user_id = ref("users", False, help="Link a parent account to give it access to this child")


class StudentMovement(InSchool, Base):
    __tablename__ = "student_movements"
    student_id = ref("students")
    kind = choice("promotion", "section change", "transfer", "withdrawal", "graduation")
    from_section_id = ref("sections", False)
    to_section_id = ref("sections", False)
    date = day()
    note = s(300, False)
