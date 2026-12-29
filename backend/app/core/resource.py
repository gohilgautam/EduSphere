"""How a feature describes the lists it shows, and the rules that run before a row is saved.

A rule is before(ctx, row, changed): `changed` maps field -> old value. On create, `row.id` is None.
"""
from dataclasses import dataclass
from typing import Callable

from fastapi import HTTPException


def bad(message: str):
    raise HTTPException(422, message)


@dataclass(frozen=True)
class Approval:
    waiting: str
    approved: str = "approved"
    check: Callable | None = None


@dataclass(frozen=True)
class Resource:
    key: str
    model: type
    module: str
    title: str
    write: str = "ced"  # generic create, edit, delete
    before: tuple = ()
    after_create: Callable | None = None
    approval: Approval | None = None
    search: tuple[str, ...] = ()
    order: str = "-id"
    tab: bool = True  # shown as a tab in the module page
    create_needs: str = "create"  # stricter where the module's create permission means something smaller
    before_delete: tuple = ()
