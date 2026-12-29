"""Uploaded files."""
from sqlalchemy import Column, LargeBinary

from ...core.tables import Base, InSchool, num, ref, s


class StoredFile(InSchool, Base):
    __tablename__ = "files"
    owner_id = ref("users")
    name = s(200)
    content_type = s(100)
    size = num()
    data = Column(LargeBinary, nullable=False, info={"hidden": True})
