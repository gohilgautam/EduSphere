"""Promotion, transfer and leaving."""
from typing import Literal

from fastapi import APIRouter, HTTPException
from pydantic import BaseModel, Field
from sqlalchemy import func, select

from ... import models as m
from ...core.guards import User
from ...core.scope import scoped
from ...core.security import Ctx

router = APIRouter()


def _room_in(ctx, section, adding):
    n = ctx.db.scalar(select(func.count()).where(m.Student.section_id == section.id, m.Student.status == "active"))
    if n + adding > section.capacity:
        raise HTTPException(409, f"{section.name} has {max(section.capacity - n, 0)} free places.")


class Move(BaseModel):
    kind: Literal["promotion", "section change", "transfer", "withdrawal", "graduation"]
    student_ids: list[int] = Field(min_length=1, max_length=500)
    to_section_id: int | None = None
    note: str | None = Field(None, max_length=300)


@router.post("/students/move", tags=["students"])
def move_students(body: Move, ctx: Ctx = User):
    ctx.need("promotion", "create")
    leaving = {"transfer": "transferred", "withdrawal": "withdrawn", "graduation": "graduated"}.get(body.kind)
    section = None
    if not leaving:
        if not body.to_section_id:
            raise HTTPException(422, "Choose the new section.")
        section = ctx.get(m.Section, body.to_section_id, lock=True)
    ids = set(body.student_ids)
    students = ctx.db.scalars(scoped(ctx, m.Student).where(m.Student.id.in_(ids), m.Student.status == "active")
                              .with_for_update(of=m.Student)).all()
    if len(students) != len(ids):
        raise HTTPException(404, "Some of those students aren't active or weren't found.")
    if section:
        students = [st for st in students if st.section_id != section.id]
        _room_in(ctx, section, len(students))
    for st in students:
        ctx.db.add(m.StudentMovement(school_id=st.school_id, student_id=st.id, kind=body.kind, date=ctx.today,
                                     from_section_id=st.section_id, to_section_id=section.id if section else None,
                                     note=body.note))
        if section:
            st.section_id = section.id
        else:
            st.status, st.section_id = leaving, None
    ctx.log(body.kind, "students", None, {"students": sorted(st.id for st in students)})
    ctx.db.commit()
    return {"moved": len(students)}
