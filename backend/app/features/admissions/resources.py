"""Applications: the list."""
from ... import models as m
from ...core.resource import Approval, Resource as R

RESOURCES = [
    R("applications", m.Application, "admissions", "Applications", search=("applicant_name", "guardian_name"),
      approval=Approval("pending")),
]
