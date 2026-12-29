"""What may be sent when creating or editing a row of each list."""
from decimal import Decimal
from typing import Any, Literal

from pydantic import BaseModel, ConfigDict, Field, create_model
from sqlalchemy import String, Text

from ..core.resource import Resource
from .fields import writable
from .registry import RESOURCES


def _py_type(col):
    info = col.info
    if "choices" in info:
        return Literal[tuple(info["choices"])]
    limits = {}
    if isinstance(col.type, String) and not isinstance(col.type, Text):
        limits["max_length"] = col.type.length
    if isinstance(col.type, String) and not col.nullable:
        limits["min_length"] = 1
    if "min" in info:
        limits["ge"] = info["min"]
    kind = col.type.python_type
    if kind is int:
        limits["le"] = 2_147_483_647
        limits.setdefault("ge", -2_147_483_648)
    if kind is Decimal:
        limits |= {"max_digits": col.type.precision, "decimal_places": col.type.scale}
        limits.setdefault("ge", 0)
    from typing import Annotated
    return Annotated[kind, Field(**limits)] if limits else kind


class _In(BaseModel):
    model_config = ConfigDict(extra="forbid", str_strip_whitespace=True)


def _input_model(res: Resource, partial: bool):
    fields: dict[str, Any] = {}
    for c in writable(res.model):
        kind = _py_type(c)
        required = not c.nullable and c.default is None and not partial and not c.info.get("optional")
        if c.nullable:
            kind = kind | None
        fields[c.name] = (kind, ... if required else None)
    return create_model(f"{res.model.__name__}{'Edit' if partial else 'Create'}", __base__=_In, **fields)


CREATE = {r.key: _input_model(r, False) for r in RESOURCES.values()}
EDIT = {r.key: _input_model(r, True) for r in RESOURCES.values()}
