"""Visitors."""
from ...core.tables import Base, InSchool, moment, s


class Visitor(InSchool, Base):
    __tablename__ = "visitors"
    name = s()
    phone = s(20, False)
    host = s(120, help="Who they are visiting")
    purpose = s(200)
    badge_no = s(20, False)
    arrived_at = moment(False, help="Leave empty for now")
    departed_at = moment(False, readonly=True)
