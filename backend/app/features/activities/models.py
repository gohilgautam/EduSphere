"""Clubs and their members."""
from sqlalchemy import UniqueConstraint

from ...core.tables import Base, InSchool, child, flag, num, ref, s, text


class Club(InSchool, Base):
    __tablename__ = "clubs"
    name = s()
    about = text()
    staff_id = ref("staff", False, help="Who runs it")
    meets = s(120, False, help="For example, Fridays at 3:00 PM")
    places = num(False, minimum=1, help="Leave empty for no limit")
    is_open = flag(True, help="Students can join")


class ClubMember(InSchool, Base):
    __tablename__ = "club_members"
    club_id = child("clubs")
    student_id = ref("students")
    __table_args__ = (UniqueConstraint("club_id", "student_id"),)
