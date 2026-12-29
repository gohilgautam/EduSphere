"""Announcements, events and sign-ups."""
from sqlalchemy import UniqueConstraint

from ...core.tables import AUDIENCES, Base, InSchool, child, choice, day, flag, moment, num, ref, s, text


class Announcement(InSchool, Base):
    __tablename__ = "announcements"
    __label__ = ("title",)
    title = s(200)
    body = text(True)
    audience = choice(*AUDIENCES, default="everyone")
    publish_on = day(False)


class Event(InSchool, Base):
    __tablename__ = "events"
    __label__ = ("title",)
    title = s(200)
    starts_at = moment()
    ends_at = moment(False)
    location = s(120, False)
    description = text()
    audience = choice(*AUDIENCES, default="everyone")
    signup = flag(help="Students can sign up")
    places = num(False, minimum=1, help="For sign-up. Leave empty for no limit")


class EventSignup(InSchool, Base):
    __tablename__ = "event_signups"
    event_id = child("events")
    student_id = ref("students")
    __table_args__ = (UniqueConstraint("event_id", "student_id"),)
