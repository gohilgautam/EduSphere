"""What each role may do in a school."""
from typing import Literal

from fastapi import APIRouter, HTTPException
from pydantic import BaseModel, Field
from sqlalchemy import select

from ... import models as m
from ...core.guards import User
from ...core.modules import ACTIONS, DEFAULTS, MODULES, PERSONAL, PLATFORM_ONLY, PORTALS
from ...core.security import Ctx

router = APIRouter()


GRANTABLE = [k for k in MODULES if k not in PERSONAL and k not in PORTALS and k not in PLATFORM_ONLY]
SCHOOL_ROLES = [r for r in m.ROLES if r != "super_admin"]


@router.get("/permissions", tags=["accounts"])
def permissions(ctx: Ctx = User):
    ctx.need("rbac")
    ctx.need_school()
    grid = {r: {k: DEFAULTS[r].get(k, "") for k in GRANTABLE} for r in SCHOOL_ROLES}
    for p in ctx.db.scalars(select(m.RolePermission).where(m.RolePermission.school_id == ctx.school_id)):
        if p.role in grid and p.module in grid[p.role]:
            grid[p.role][p.module] = p.actions
    return {"actions": ACTIONS, "modules": [{"key": k, "title": MODULES[k].title, "area": MODULES[k].area}
                                            for k in GRANTABLE], "grid": grid}


class Grant(BaseModel):
    role: Literal[tuple(SCHOOL_ROLES)]  # type: ignore[valid-type]
    module: Literal[tuple(GRANTABLE)]  # type: ignore[valid-type]
    actions: str = Field(max_length=10)


@router.put("/permissions", tags=["accounts"])
def set_permission(body: Grant, ctx: Ctx = User):
    ctx.need("rbac", "manage permissions")
    school_id = ctx.need_school()
    if set(body.actions) - set(ACTIONS):
        raise HTTPException(422, "Unknown action.")
    if body.role == ctx.role or (body.role == "school_admin" and ctx.role != "super_admin"):
        raise HTTPException(403, "You can't change permissions for your own role or for administrators.")
    P = m.RolePermission
    row = ctx.db.scalar(select(P).where(P.school_id == school_id, P.role == body.role, P.module == body.module))
    old = row.actions if row else DEFAULTS[body.role].get(body.module, "")
    added = set(body.actions) - set(old)
    if ctx.role != "super_admin" and any(not ctx.can(body.module, ACTIONS[a]) for a in added):
        raise HTTPException(403, "You can only grant permissions that you have yourself.")
    if row is None:
        row = P(school_id=school_id, role=body.role, module=body.module)
        ctx.db.add(row)
    row.actions = "".join(a for a in ACTIONS if a in body.actions)
    ctx.log("permission change", "role_permissions", None, {f"{body.role}/{body.module}": [old, row.actions]})
    ctx.db.commit()
    return {"actions": row.actions}
