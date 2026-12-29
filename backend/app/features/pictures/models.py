"""Stored pictures."""
from sqlalchemy import Column, ForeignKey, LargeBinary, String

from ...core.tables import Base, s


class Picture(Base):
    """A profile picture (user_id is set) or a school logo (schools.logo_url points to it)."""
    __tablename__ = "pictures"
    user_id = Column(ForeignKey("users.id", ondelete="CASCADE"), unique=True)
    key = Column(String(32), nullable=False, unique=True)  # random, so a changed picture gets a new address
    content_type = s(30)
    data = Column(LargeBinary, nullable=False, info={"hidden": True})
