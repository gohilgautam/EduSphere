"""Students' own tasks: the list and its rules."""
from fastapi import HTTPException

from ... import models as m
from ...core.resource import Resource as R
from ...core.rules import _pupil


def _study_task(ctx, row, changed):
    if ctx.role != "student":
        raise HTTPException(403, "Only students keep a study planner.")
    _pupil(ctx, row, changed)


RESOURCES = [
    R("study_tasks", m.StudyTask, "planner", "Tasks", before=(_study_task,), search=("title",), order="due_on"),
]
