"""Academic years and terms."""
from ...core.tables import Base, InSchool, day, flag, ref, s


class AcademicYear(InSchool, Base):
    __tablename__ = "academic_years"
    name = s(40, help="For example 2026-27")
    start_date = day()
    end_date = day()
    is_active = flag()


class Term(InSchool, Base):
    __tablename__ = "terms"
    academic_year_id = ref("academic_years")
    name = s(60)
    start_date = day()
    end_date = day()
