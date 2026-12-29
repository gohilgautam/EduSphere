"""Classes and sections: lists."""
from ... import models as m
from ...core.resource import Resource as R

RESOURCES = [
    R("classes", m.SchoolClass, "classes", "Classes", search=("name",), order="level"),
    R("sections", m.Section, "classes", "Sections", search=("name",), order="name"),
]
