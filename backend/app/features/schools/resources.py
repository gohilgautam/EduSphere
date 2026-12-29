"""Schools and branches: lists and rules."""
from fastapi import HTTPException

from ... import models as m
from ...core.resource import Resource as R, bad


def _school(ctx, row, changed):
    if ctx.role != "super_admin" and (row.id is None or {"is_active", "code"} & changed.keys()):
        raise HTTPException(403, "Only a super administrator can create, rename the code of, or deactivate a school.")
    from zoneinfo import available_timezones
    if row.timezone and row.timezone not in available_timezones():
        bad("Unknown time zone. Use a name such as Asia/Kolkata.")


RESOURCES = [
    R("schools", m.School, "school_profile", "Schools", before=(_school,), search=("name", "code"), order="name"),
    R("branches", m.Branch, "branches", "Branches", search=("name", "code"), order="name"),
]
