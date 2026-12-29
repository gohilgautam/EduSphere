"""Consent forms and replies."""
from sqlalchemy import UniqueConstraint

from ...core.tables import Base, InSchool, by, child, choice, day, ref, s, text


class ConsentForm(InSchool, Base):
    __tablename__ = "consent_forms"
    __label__ = ("title",)
    title = s(200)
    details = text(True)
    section_id = ref("sections", False, help="Leave empty for the whole school")
    due_on = day()
    created_by_id = by()


class ConsentReply(InSchool, Base):
    __tablename__ = "consent_replies"
    form_id = child("consent_forms")
    student_id = ref("students")
    answer = choice("agreed", "declined")
    signed_name = s()
    created_by_id = by()
    __table_args__ = (UniqueConstraint("form_id", "student_id"),)
