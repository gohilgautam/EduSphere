"""Students' questions to teachers."""
from ...core.tables import Base, InSchool, by, child, choice, ref, text


class Doubt(InSchool, Base):
    __tablename__ = "doubts"
    __label__ = ("question",)
    question = text(True)
    subject_id = ref("subjects")
    lesson_id = child("lessons", False)
    student_id = ref("students", readonly=True)
    section_id = ref("sections", readonly=True)
    status = choice("open", "answered", default="open", readonly=True)
    answer = text(readonly=True)
    answered_by_id = by()
