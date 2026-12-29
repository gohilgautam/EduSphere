"""Checks that several features make before they answer."""
from fastapi import Depends, HTTPException
from sqlalchemy import select

from .. import models as m
from .security import Ctx, get_ctx

User = Depends(get_ctx)
FAMILY = ("student", "parent")


def staff_only(ctx: Ctx):
    if ctx.role in FAMILY:
        raise HTTPException(403, "Your role doesn't have permission to do this.")


def pupil(ctx: Ctx) -> m.Student:
    """The signed-in student's own record."""
    if ctx.role != "student":
        raise HTTPException(403, "Only students can do this.")
    st = ctx.db.scalar(select(m.Student).where(m.Student.user_id == ctx.user.id))
    if st is None:
        raise HTTPException(409, "Your account isn't linked to a student record yet. Ask the school office to link it.")
    return st
