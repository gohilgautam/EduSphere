"""Students, guardians and movements: lists."""
from ... import models as m
from ...core.resource import Resource as R
from ...core.rules import _account

RESOURCES = [
    R("students", m.Student, "students", "Students", before=(_account("student"),),
      search=("full_name", "admission_no"), order="full_name"),
    R("guardians", m.Guardian, "students", "Guardians", before=(_account("parent"),), search=("name", "phone"),
      order="name"),
    R("student_movements", m.StudentMovement, "promotion", "Movement history", "", order="-date"),
]
