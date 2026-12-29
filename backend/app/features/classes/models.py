"""Classes and sections."""
from ...core.tables import Base, InSchool, num, ref, s


class SchoolClass(InSchool, Base):
    __tablename__ = "classes"
    name = s(60, help="For example Grade 5")
    level = num(default=1, help="Used for sorting")
    branch_id = ref("branches", False)


class Section(InSchool, Base):
    __tablename__ = "sections"
    class_id = ref("classes")
    name = s(60, help="Full name, for example Grade 5 A")
    capacity = num(default=40, minimum=1)
    class_teacher_id = ref("staff", False)
