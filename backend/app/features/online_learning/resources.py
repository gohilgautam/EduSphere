"""Lessons and materials: the list."""
from ... import models as m
from ...core.resource import Resource as R
from ...core.rules import _own_file

RESOURCES = [
    R("lessons", m.Lesson, "online_learning", "Lessons and materials", before=(_own_file,), search=("title",)),
]
