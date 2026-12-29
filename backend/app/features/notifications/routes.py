"""Sending messages, and the inbox."""
from typing import Literal

from fastapi import APIRouter, BackgroundTasks, HTTPException
from pydantic import BaseModel, Field
from sqlalchemy import or_, select

from ... import models as m
from ...core.config import get_settings
from ...core.db import SessionLocal
from ...core.guards import User
from ...core.messaging import try_send
from ...core.security import Ctx

router = APIRouter()


class Notice(BaseModel):
    title: str = Field(min_length=1, max_length=200)
    body: str = Field(min_length=1, max_length=4000)
    channel: Literal["in_app", "email", "sms", "whatsapp"]
    audience: Literal["everyone", "staff", "teachers", "parents", "students"] = "everyone"
    section_id: int | None = None


def _deliver(notification_id: int, people: list[tuple[int, str | None]], channel, title, body):
    with SessionLocal() as db:
        n = db.get(m.Notification, notification_id)
        for user_id, address in people:
            error = try_send(channel, address, title, body if channel == "email" else f"{title}\n{body}")
            db.add(m.Delivery(school_id=n.school_id, notification_id=n.id, user_id=user_id, error=error,
                              status="failed" if error else "sent"))
            n.failed, n.sent = n.failed + bool(error), n.sent + (not error)
            db.commit()


@router.post("/notifications/send", status_code=201, tags=["notifications"])
def notify(body: Notice, tasks: BackgroundTasks, ctx: Ctx = User):
    ctx.need("notifications", "create")
    school_id = ctx.need_school()
    if not get_settings().channels[body.channel]:
        raise HTTPException(503, f"The {body.channel} channel isn't set up yet.")
    U, St, G = m.User, m.Student, m.Guardian
    stmt = select(U).where(U.school_id == school_id, U.status == "active")
    family = {"students": ["student"], "parents": ["parent"], "teachers": ["teacher"]}
    if body.audience == "staff":
        stmt = stmt.where(U.role.not_in(["student", "parent"]))
    elif body.audience in family:
        stmt = stmt.where(U.role.in_(family[body.audience]))
    audience = body.audience
    if body.section_id:
        section = ctx.get(m.Section, body.section_id)
        members = select(St.id).where(St.section_id == section.id, St.status == "active")
        stmt = stmt.where(or_(U.id.in_(select(St.user_id).where(St.id.in_(members), St.user_id.is_not(None))),
                              U.id.in_(select(G.user_id).where(G.student_id.in_(members), G.user_id.is_not(None)))))
        audience = f"{body.audience} in {section.name}"[:40]
    people = [(u.id, u.email if body.channel == "email" else u.phone) for u in ctx.db.scalars(stmt)]
    if not people:
        raise HTTPException(422, "Nobody with an account matches that audience.")
    n = m.Notification(school_id=school_id, title=body.title, body=body.body, channel=body.channel, audience=audience,
                       sent=0, failed=0)
    ctx.db.add(n)
    ctx.db.flush()
    if body.channel == "in_app":
        n.sent = len(people)
        ctx.db.add_all([m.Delivery(school_id=school_id, notification_id=n.id, user_id=uid, status="sent")
                        for uid, _ in people])
    ctx.log("notify", "notifications", n.id, {"channel": body.channel, "people": len(people)})
    ctx.db.commit()
    if body.channel != "in_app":
        tasks.add_task(_deliver, n.id, people, body.channel, body.title, body.body)
    return {"people": len(people)}


@router.get("/inbox", tags=["notifications"])
def inbox(ctx: Ctx = User):
    D, N = m.Delivery, m.Notification
    rows = ctx.db.execute(select(D, N).join(N, N.id == D.notification_id).where(D.user_id == ctx.user.id)
                          .order_by(D.id.desc()).limit(50))
    return [{"id": d.id, "title": n.title, "body": n.body, "at": n.created_at, "read": bool(d.read_at)}
            for d, n in rows]


@router.post("/inbox/read", status_code=204, tags=["notifications"])
def mark_read(ctx: Ctx = User):
    D = m.Delivery
    ctx.db.query(D).where(D.user_id == ctx.user.id, D.read_at.is_(None)).update({"read_at": m.now()})
    ctx.db.commit()
