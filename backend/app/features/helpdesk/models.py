"""Complaints and suggestions."""
from ...core.tables import Base, InSchool, by, choice, s, text


class Complaint(InSchool, Base):
    __tablename__ = "complaints"
    __label__ = ("subject",)
    kind = choice("complaint", "suggestion", default="complaint")
    subject = s(200)
    details = text(True)
    status = choice("open", "in progress", "resolved", default="open", readonly=True)
    reply = text(readonly=True)
    created_by_id = by()
