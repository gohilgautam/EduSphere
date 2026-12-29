"""Picture addresses."""
from sqlalchemy import select

from ... import models as m


def url(key: str) -> str:
    return f"/api/pictures/{key}"


def photos(db, user_ids) -> dict[int, str]:
    """The profile picture address of each user who has one."""
    P = m.Picture
    return {uid: url(key) for uid, key in db.execute(select(P.user_id, P.key).where(P.user_id.in_(user_ids)))}
