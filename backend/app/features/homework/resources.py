"""Homework and handed-in work: lists."""
from ... import models as m
from ...core.resource import Resource as R
from ...core.rules import _own_file

RESOURCES = [
    R("assignments", m.Assignment, "homework", "Assignments", before=(_own_file,), search=("title",),
      order="-due_at"),
    R("submissions", m.Submission, "homework", "Submitted work", "", order="-submitted_at"),
]
