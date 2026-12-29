"""Stock and assets: lists and rules."""
from sqlalchemy import select

from ... import models as m
from ...core.resource import Resource as R, bad


def _stock(ctx, row, changed):
    item = ctx.db.scalar(select(m.Item).where(m.Item.id == row.item_id).with_for_update())
    if item.quantity + row.change < 0:
        bad(f"Only {item.quantity} in stock.")
    item.quantity += row.change
    row.date = row.date or ctx.today


RESOURCES = [
    R("items", m.Item, "inventory", "Stock", search=("name", "category"), order="name"),
    R("stock_movements", m.StockMovement, "inventory", "Stock movements", "c", before=(_stock,)),
    R("assets", m.Asset, "inventory", "Assets", search=("name", "tag"), order="name"),
]
