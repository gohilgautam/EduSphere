"""Automatic messages: who to tell about a student, and putting a message in their inbox."""
from sqlalchemy import select

from .. import models as m


def tell(db, school_id: int, users, title: str, body: str) -> list[int]:
    """Add a message to each account's inbox. The caller commits."""
    U = m.User
    ids = list(db.scalars(select(U.id).where(U.id.in_({u for u in users if u}), U.school_id == school_id,
                                             U.status == "active")))
    if ids:
        n = m.Notification(school_id=school_id, title=title[:200], body=body, channel="in_app", audience="automatic",
                           sent=len(ids), failed=0)
        db.add(n)
        db.flush()
        db.add_all([m.Delivery(school_id=school_id, notification_id=n.id, user_id=i, status="sent") for i in ids])
    return ids


def parents_of(db, *student_ids) -> list[int]:
    G = m.Guardian
    return list(db.scalars(select(G.user_id).where(G.student_id.in_(student_ids), G.user_id.is_not(None)).distinct()))


def account_of(db, staff_id) -> int | None:
    return db.scalar(select(m.Staff.user_id).where(m.Staff.id == staff_id)) if staff_id else None


def section_students(section_id):
    return select(m.Student.id).where(m.Student.section_id == section_id, m.Student.status == "active")


def section_people(db, school_id: int, section_id: int | None, parents=True, students=False) -> set[int]:
    """Accounts of the families in a section, or in the whole school."""
    members = section_students(section_id) if section_id else \
        select(m.Student.id).where(m.Student.school_id == school_id, m.Student.status == "active")
    found = set()
    if parents:
        found |= set(db.scalars(select(m.Guardian.user_id).where(m.Guardian.student_id.in_(members),
                                                                 m.Guardian.user_id.is_not(None))))
    if students:
        found |= set(db.scalars(select(m.Student.user_id).where(m.Student.id.in_(members),
                                                                m.Student.user_id.is_not(None))))
    return found
