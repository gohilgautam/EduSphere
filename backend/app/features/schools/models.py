"""Schools and their branches."""
from sqlalchemy import JSON, Column, String, UniqueConstraint

from ...core.tables import Base, InSchool, flag, money, s, text


class School(Base):
    __tablename__ = "schools"
    name = s()
    code = Column(String(20), nullable=False, unique=True, info={"help": "People enter this when they register."})
    motto = s(200, False)
    address = text()
    phone = s(20, False)
    email = s(200, False)
    website = s(200, False)
    logo_url = s(500, False)
    brand_color = s(7, False, help="Hex colour, for example #1f4e5f")
    currency = Column(String(3), nullable=False, default="INR")
    timezone = Column(String(50), nullable=False, default="Asia/Kolkata")
    library_fine_per_day = money(default=2)
    is_active = flag(True)
    auth_levels = Column(JSON, nullable=False, default=dict, info={"hidden": True})


class Branch(InSchool, Base):
    __tablename__ = "branches"
    name = s()
    code = s(20)
    address = text()
    phone = s(20, False)
    is_main = flag()
    __table_args__ = (UniqueConstraint("school_id", "code"),)
