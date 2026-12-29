"""Sent messages: the list."""
from ... import models as m
from ...core.resource import Resource as R

RESOURCES = [
    R("notifications", m.Notification, "notifications", "Sent messages", "", search=("title",)),
]
