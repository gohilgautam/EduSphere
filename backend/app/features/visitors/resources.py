"""Visitors: the list and its rules."""
from ... import models as m
from ...core.resource import Resource as R


def _visitor(ctx, row, changed):
    row.arrived_at = row.arrived_at or m.now()


RESOURCES = [
    R("visitors", m.Visitor, "visitors", "Visitors", before=(_visitor,), search=("name", "host"),
      order="-arrived_at"),
]
