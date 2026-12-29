"""Stock and assets."""
from sqlalchemy import Column, Integer, UniqueConstraint

from ...core.tables import Base, InSchool, choice, day, money, num, ref, s


class Item(InSchool, Base):
    __tablename__ = "items"
    name = s(100)
    category = s(60, False)
    unit = s(20, False)
    location = s(100, False)
    quantity = Column(Integer, nullable=False, default=0, info={"readonly": True})
    reorder_level = num(default=0)


class StockMovement(InSchool, Base):
    __tablename__ = "stock_movements"
    item_id = ref("items")
    change = Column(Integer, nullable=False, info={"help": "Positive to add stock, negative to issue it"})
    reason = s(200)
    date = day(False)


class Asset(InSchool, Base):
    __tablename__ = "assets"
    __label__ = ("name", "tag")
    name = s(100)
    tag = s(40)
    location = s(100, False)
    assigned_to = s(100, False)
    condition = choice("good", "needs repair", "in repair", "retired", default="good")
    purchased_on = day(False)
    cost = money(False)
    __table_args__ = (UniqueConstraint("school_id", "tag"),)
