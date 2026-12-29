"""Private messages between teachers and families."""
from typing import Literal

from fastapi import APIRouter, HTTPException
from pydantic import BaseModel, Field
from sqlalchemy import case, func, or_, select, update

from ... import models as m
from ...core.guards import FAMILY, User
from ...core.notices import section_people
from ...core.scope import my_student_sections, taught_students
from ...core.security import Ctx
from ..pictures.service import photos

router = APIRouter()


def _contacts(ctx: Ctx) -> dict[int, dict]:
    """The people this account may write to: a class's families for its teachers, and the reverse."""
    db, St, found = ctx.db, m.Student, {}

    def add(user_id, name, about):
        entry = found.setdefault(user_id, {"id": user_id, "name": name, "about": []})
        if about and about not in entry["about"]:
            entry["about"].append(about)

    if ctx.role == "teacher":
        students = db.execute(select(St.user_id, St.full_name, St.id, m.Section.name).join(
            m.Section, m.Section.id == St.section_id).where(St.id.in_(taught_students(ctx)), St.status == "active"))
        names = {}
        for user_id, name, student_id, section in students:
            names[student_id] = name
            if user_id:
                add(user_id, name, section)
        G = m.Guardian
        for user_id, name, student_id in db.execute(select(m.User.id, m.User.full_name, G.student_id).join(
                m.User, m.User.id == G.user_id).where(G.student_id.in_(names))):
            add(user_id, name, f"Parent of {names[student_id]}")
    elif ctx.role in FAMILY:
        T, S = m.TeachingAssignment, m.Staff
        sections = my_student_sections(ctx)
        for user_id, name, subject in db.execute(select(S.user_id, S.full_name, m.Subject.name).join(
                T, T.staff_id == S.id).join(m.Subject, m.Subject.id == T.subject_id).where(
                T.section_id.in_(sections), S.user_id.is_not(None)).order_by(m.Subject.name)):
            add(user_id, name, subject)
        for user_id, name in db.execute(select(S.user_id, S.full_name).join(
                m.Section, m.Section.class_teacher_id == S.id).where(
                m.Section.id.in_(sections), S.user_id.is_not(None))):
            add(user_id, name, "Class teacher")
    active = set(db.scalars(select(m.User.id).where(m.User.id.in_(found), m.User.status == "active")))
    return {k: v for k, v in found.items() if k in active and k != ctx.user.id}


@router.get("/chat", tags=["messages"])
def chat_list(ctx: Ctx = User):
    """Everyone this person can write to or has written with, newest conversation first."""
    ctx.need("messages")
    C, me = m.ChatMessage, ctx.user.id
    people = {k: v | {"about": ", ".join(v["about"]), "can_write": True} for k, v in _contacts(ctx).items()}
    other = case((C.sender_id == me, C.recipient_id), else_=C.sender_id)
    latest = select(func.max(C.id)).where(or_(C.sender_id == me, C.recipient_id == me)).group_by(other)
    last = {(c.recipient_id if c.sender_id == me else c.sender_id): c
            for c in ctx.db.scalars(select(C).where(C.id.in_(latest)))}
    for user in ctx.db.scalars(select(m.User).where(m.User.id.in_(last.keys() - people.keys()))):
        people[user.id] = {"id": user.id, "name": user.full_name, "about": "", "can_write": False}
    unread = dict(ctx.db.execute(select(C.sender_id, func.count()).where(
        C.recipient_id == me, C.read_at.is_(None)).group_by(C.sender_id)).all())
    faces = photos(ctx.db, people)
    for k, p in people.items():
        p |= {"photo": faces.get(k), "unread": unread.get(k, 0), "last": last[k].body[:120] if k in last else None,
              "at": last[k].created_at if k in last else None}
    return sorted(people.values(), key=lambda p: (-(p["at"].timestamp() if p["at"] else 0), p["name"]))


class ChatText(BaseModel):
    body: str = Field(min_length=1, max_length=4000, pattern=r"\S")


class ClassText(ChatText):
    to: Literal["parents", "students", "both"] = "both"


@router.get("/chat/{user_id}", tags=["messages"])
def chat_read(user_id: int, ctx: Ctx = User):
    ctx.need("messages")
    C, me = m.ChatMessage, ctx.user.id
    rows = ctx.db.scalars(select(C).where(or_((C.sender_id == me) & (C.recipient_id == user_id),
                                              (C.sender_id == user_id) & (C.recipient_id == me)))
                          .order_by(C.id.desc()).limit(200)).all()
    out = [{"id": c.id, "mine": c.sender_id == me, "body": c.body, "at": c.created_at, "read": bool(c.read_at)}
           for c in reversed(rows)]
    if any(c.recipient_id == me and c.read_at is None for c in rows):
        ctx.db.execute(update(C).where(C.sender_id == user_id, C.recipient_id == me, C.read_at.is_(None))
                       .values(read_at=m.now()))
        ctx.db.commit()
    return out


@router.post("/chat/{user_id}", status_code=201, tags=["messages"])
def chat_send(user_id: int, body: ChatText, ctx: Ctx = User):
    ctx.need("messages", "create")
    if user_id not in _contacts(ctx):
        raise HTTPException(403, "You can only write to people connected to your classes.")
    row = m.ChatMessage(school_id=ctx.need_school(), sender_id=ctx.user.id, recipient_id=user_id, body=body.body)
    ctx.db.add(row)
    ctx.db.commit()
    return {"id": row.id}


@router.post("/chat/class/{section_id}", status_code=201, tags=["messages"])
def chat_class(section_id: int, body: ClassText, ctx: Ctx = User):
    """Write to each family in a class separately, so replies stay private."""
    ctx.need("messages", "create")
    if ctx.role != "teacher":
        raise HTTPException(403, "Only teachers can write to a whole class.")
    section = ctx.get(m.Section, section_id)
    people = section_people(ctx.db, ctx.school_id, section.id, parents=body.to != "students",
                            students=body.to != "parents") & _contacts(ctx).keys()
    if not people:
        raise HTTPException(422, "Nobody in this class has an account yet.")
    ctx.db.add_all([m.ChatMessage(school_id=ctx.school_id, sender_id=ctx.user.id, recipient_id=u, body=body.body)
                    for u in people])
    ctx.db.commit()
    return {"people": len(people)}
