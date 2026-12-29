"""Announcements, events and sign-ups: lists."""
from ... import models as m
from ...core.resource import Resource as R

RESOURCES = [
    R("announcements", m.Announcement, "events", "Announcements", search=("title",)),
    R("events", m.Event, "events", "Calendar", search=("title",), order="-starts_at"),
    R("event_signups", m.EventSignup, "events", "Sign-ups", ""),
]
