"""Behavior notes and badges."""
from ...core.tables import Base, InSchool, by, choice, day, flag, ref, s, text


class BehaviorNote(InSchool, Base):
    __tablename__ = "behavior_notes"
    student_id = ref("students")
    kind = choice("praise", "concern", default="praise")
    note = text(True)
    shared = flag(True, help="Families can read it")
    created_by_id = by()


class Achievement(InSchool, Base):
    __tablename__ = "achievements"
    __label__ = ("title",)
    student_id = ref("students")
    title = s(100)
    kind = choice("attendance", "homework", "academics", "activities", "conduct", default="activities")
    reason = s(300, False)
    awarded_on = day(False)
    created_by_id = by()
