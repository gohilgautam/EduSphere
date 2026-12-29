"""Joining clubs and signing up for events."""
from typing import Literal

from fastapi import APIRouter, HTTPException
from sqlalchemy import func, select

from ... import models as m
from ...core.guards import User, pupil
from ...core.scope import scoped
from ...core.security import Ctx
from ...records.fields import with_labels

router = APIRouter()


@router.get("/activities", tags=["activities"])
def activities(ctx: Ctx = User):
    """Clubs and events a student can join."""
    st = pupil(ctx)
    ctx.need("activities")
    C, J, E, S = m.Club, m.ClubMember, m.Event, m.EventSignup
    joined = set(ctx.db.scalars(select(J.club_id).where(J.student_id == st.id)))
    going = set(ctx.db.scalars(select(S.event_id).where(S.student_id == st.id)))
    members = dict(ctx.db.execute(select(J.club_id, func.count()).where(J.school_id == st.school_id)
                                  .group_by(J.club_id)).all())
    guests = dict(ctx.db.execute(select(S.event_id, func.count()).where(S.school_id == st.school_id)
                                 .group_by(S.event_id)).all())
    clubs = ctx.db.scalars(scoped(ctx, C).order_by(C.name)).all()
    events = ctx.db.scalars(scoped(ctx, E).where(E.signup, E.starts_at > m.now()).order_by(E.starts_at)).all()

    def left(row, count):
        return None if row.places is None else max(row.places - count.get(row.id, 0), 0)
    return {"clubs": [r | {"joined": c.id in joined, "members": members.get(c.id, 0), "left": left(c, members)}
                      for r, c in zip(with_labels(ctx.db, clubs), clubs)],
            "events": [r | {"joined": e.id in going, "members": guests.get(e.id, 0), "left": left(e, guests)}
                       for r, e in zip(with_labels(ctx.db, events), events)]}


JOIN = {"clubs": (m.Club, m.ClubMember, "club_id"), "events": (m.Event, m.EventSignup, "event_id")}


@router.post("/activities/{kind}/{row_id}/{step}", tags=["activities"])
def join(kind: Literal["clubs", "events"], row_id: int, step: Literal["join", "leave"], ctx: Ctx = User):
    st = pupil(ctx)
    ctx.need("activities", "create")
    Thing, Link, key = JOIN[kind]
    thing = ctx.get(Thing, row_id, lock=True)
    row = ctx.db.scalar(select(Link).where(getattr(Link, key) == thing.id, Link.student_id == st.id))
    if step == "leave":
        if row:
            ctx.db.delete(row)
    elif row is None:
        if kind == "events" and (not thing.signup or thing.starts_at <= m.now()) or kind == "clubs" and not thing.is_open:
            raise HTTPException(409, "Sign-up is closed.")
        if thing.places is not None and ctx.db.scalar(
                select(func.count()).where(getattr(Link, key) == thing.id)) >= thing.places:
            raise HTTPException(409, "There are no places left.")
        ctx.db.add(Link(school_id=st.school_id, student_id=st.id, **{key: thing.id}))
    ctx.db.commit()
    return {"joined": step == "join"}
