"""Lesson plans: the list."""
from ... import models as m
from ...core.resource import Resource as R
from ...core.rules import _owned, _stamp

RESOURCES = [
    R("lesson_plans", m.LessonPlan, "lesson_plans", "Lesson plans", before=(_owned, _stamp), before_delete=(_owned,),
      search=("topic",), order="-week_start"),
]
