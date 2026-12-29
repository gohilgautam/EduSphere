"""Columns, readable names and form fields, worked out from the tables."""
from datetime import date, datetime, time
from decimal import Decimal

from sqlalchemy import select

from .. import models as m
from ..features.pictures.service import photos
from .registry import MODEL_BY_TABLE

SYSTEM = {"id", "created_at", "school_id"}


def columns(model):
    return [c for c in model.__table__.columns if not c.info.get("hidden")]


def writable(model):
    return [c for c in columns(model) if c.name not in SYSTEM and not c.info.get("readonly")]


def target_of(col):
    fk = next(iter(col.foreign_keys), None)
    return MODEL_BY_TABLE[fk.column.table.name] if fk else None


def label(row) -> str:
    first, *rest = [str(getattr(row, f) or "") for f in row.__label__]
    extra = " ".join(x for x in rest if x)
    return f"{first} ({extra})" if extra else first


def plain(value):
    if isinstance(value, Decimal):
        return float(value)
    return value


def as_dict(row) -> dict:
    return {c.name: plain(getattr(row, c.name)) for c in columns(type(row))}


def with_labels(db, rows) -> list[dict]:
    """Rows as dicts, plus `_labels` holding a readable name for each foreign key."""
    out = [as_dict(r) for r in rows]
    if not rows:
        return out
    for col in columns(type(rows[0])):
        target = target_of(col)
        if target is None or col.name == "school_id" or not hasattr(target, target.__label__[0]):
            continue
        ids = {d[col.name] for d in out if d[col.name] is not None}
        if not ids:
            continue
        cols = [getattr(target, f) for f in target.__label__]
        names = {}
        for rid, first, *rest in db.execute(select(target.id, *cols).where(target.id.in_(ids))):
            extra = " ".join(str(x) for x in rest if x)
            names[rid] = f"{first} ({extra})" if extra else str(first)
        for d in out:
            if d[col.name] in names:
                d.setdefault("_labels", {})[col.name] = names[d[col.name]]
    if isinstance(rows[0], (m.User, m.Staff, m.Student)):
        owner = "id" if isinstance(rows[0], m.User) else "user_id"
        found = photos(db, {d[owner] for d in out if d[owner] is not None})
        for d in out:
            if d[owner] in found:
                d["_photo"] = found[d[owner]]
    return out


def field_specs(model) -> list[dict]:
    kinds = {bool: "bool", int: "int", float: "decimal", Decimal: "decimal", date: "date", datetime: "datetime",
             time: "time", str: "string", dict: "json"}
    specs = []
    for c in columns(model):
        if c.name in ("id", "school_id", "created_at"):
            continue
        target = target_of(c)
        kind = "file" if target is m.StoredFile else "ref" if target else "choice" if "choices" in c.info else \
            "text" if c.info.get("long") else kinds[c.type.python_type]
        name = c.name.removesuffix("_id") if target else c.name
        default = c.default.arg if c.default is not None and c.default.is_scalar else None
        specs.append({"name": c.name, "label": name.replace("_", " ").capitalize(), "type": kind,
                      "required": not c.nullable and c.default is None and not c.info.get("optional"),
                      "readonly": bool(c.info.get("readonly")),
                      "choices": c.info.get("choices"), "ref": target.__tablename__ if target else None,
                      "default": plain(default), "help": c.info.get("help")})
    return specs
