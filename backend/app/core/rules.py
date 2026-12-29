"""Rules that several features share."""
from fastapi import HTTPException

from .. import models as m
from .resource import bad
from .scope import my_students


def _account(*roles, exclude=()):
    def rule(ctx, row, changed):
        if row.user_id and "user_id" in changed:
            role = ctx.db.get(m.User, row.user_id).role
            if (roles and role not in roles) or role in exclude:
                bad(f"That account has the role {role.replace('_', ' ')}, so it can't be linked here.")
    return rule


def _own_file(ctx, row, changed):
    if row.file_id and "file_id" in changed and ctx.db.get(m.StoredFile, row.file_id).owner_id != ctx.user.id:
        bad("Upload the file yourself before attaching it.")


def _stamp(ctx, row, changed):
    if row.id is None:
        row.created_by_id = ctx.user.id


def _owned(ctx, row, changed):
    """Teachers share these lists, but each changes only their own entries."""
    if row.id and ctx.role == "teacher" and row.created_by_id != ctx.user.id:
        raise HTTPException(403, "Only the person who added this can change it.")


def _pupil(ctx, row, changed):
    """Fill in the student for families, who may have only one."""
    if row.student_id is None and ctx.role in ("student", "parent"):
        mine = ctx.db.scalars(my_students(ctx)).all()
        if len(mine) == 1:
            row.student_id = mine[0]
    if row.student_id is None:
        bad("Choose a student.")
