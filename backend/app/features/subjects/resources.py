"""Subjects and subject teachers: lists."""
from ... import models as m
from ...core.resource import Resource as R

RESOURCES = [
    R("subjects", m.Subject, "subjects", "Subjects", search=("name", "code"), order="name"),
    R("teaching_assignments", m.TeachingAssignment, "subjects", "Subject teachers"),
]
