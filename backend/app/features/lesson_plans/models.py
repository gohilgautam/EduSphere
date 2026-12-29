"""Lesson plans."""
from ...core.tables import Base, InSchool, by, choice, day, ref, s, text


class LessonPlan(InSchool, Base):
    __tablename__ = "lesson_plans"
    __label__ = ("topic",)
    topic = s(200)
    section_id = ref("sections")
    subject_id = ref("subjects")
    week_start = day(help="Any day in the week you plan to teach it")
    status = choice("planned", "in progress", "completed", default="planned")
    objectives = text()
    activities = text()
    created_by_id = by()
