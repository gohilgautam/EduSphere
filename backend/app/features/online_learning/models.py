"""Lessons and materials."""
from ...core.tables import Base, InSchool, moment, ref, s, text


class Lesson(InSchool, Base):
    __tablename__ = "lessons"
    __label__ = ("title",)
    title = s(200)
    section_id = ref("sections")
    subject_id = ref("subjects")
    content = text()
    link = s(500, False, help="Video or live class link")
    starts_at = moment(False, help="For live classes")
    file_id = ref("files", False)
