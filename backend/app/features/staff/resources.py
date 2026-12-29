"""Staff: the list."""
from ... import models as m
from ...core.resource import Resource as R
from ...core.rules import _account

RESOURCES = [
    R("staff", m.Staff, "staff", "Staff", before=(_account(exclude=("student", "parent", "super_admin")),),
      search=("full_name", "employee_no", "position"), order="full_name"),
]
