"""Students' own tasks."""
from ...core.tables import Base, InSchool, day, flag, ref, s, text


class StudyTask(InSchool, Base):
    __tablename__ = "study_tasks"
    __label__ = ("title",)
    title = s(200)
    due_on = day()
    remind_on = day(False, help="Shown under the bell from this day. Without one, from the day before")
    notes = text()
    done = flag()
    student_id = ref("students", readonly=True)
