"""Complaints and suggestions: the list."""
from ... import models as m
from ...core.resource import Resource as R
from ...core.rules import _stamp

RESOURCES = [
    R("complaints", m.Complaint, "helpdesk", "Complaints", "c", before=(_stamp,),
      search=("subject",)),
]
