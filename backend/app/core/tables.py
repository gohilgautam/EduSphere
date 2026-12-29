"""What every table is built from.

Column `info` drives validation and the generated forms:
  choices  allowed values            readonly  only workflows may set it
  hidden   never sent to clients     long      multi-line text
  optional filled in by a rule       min       smallest number allowed
  help     hint shown under the field
"""
from datetime import datetime, timezone

from sqlalchemy import Boolean, Column, Date, DateTime, ForeignKey, Integer, MetaData, Numeric, String, Text
from sqlalchemy.orm import DeclarativeBase, declared_attr

SCHEMA = "campusly"


def now() -> datetime:
    return datetime.now(timezone.utc)


class Base(DeclarativeBase):
    metadata = MetaData(schema=SCHEMA, naming_convention={
        "ix": "ix_%(table_name)s_%(column_0_name)s", "uq": "uq_%(table_name)s_%(column_0_N_name)s",
        "fk": "fk_%(table_name)s_%(column_0_name)s", "pk": "pk_%(table_name)s"})
    __label__ = ("name",)
    id = Column(Integer, primary_key=True)
    created_at = Column(DateTime(timezone=True), default=now, nullable=False)


class InSchool:
    @declared_attr
    def school_id(cls):
        return Column(ForeignKey("schools.id"), nullable=False, index=True)


def s(n=120, req=True, **info):
    return Column(String(n), nullable=not req, info=info)


def text(req=False, **info):
    return Column(Text, nullable=not req, info={"long": True, **info})


def choice(*options, default=None, req=True, **info):
    return Column(String(30), nullable=not req, default=default, info={"choices": list(options), **info})


def ref(target, req=True, **info):
    return Column(ForeignKey(f"{target}.id"), nullable=not req, index=True, info=info)


def num(req=True, default=None, minimum=0, **info):
    return Column(Integer, nullable=not req, default=default, info={"min": minimum, **info})


def money(req=True, default=None, **info):
    return Column(Numeric(12, 2), nullable=not req, default=default, info={"min": 0, **info})


def day(req=True, **info):
    return Column(Date, nullable=not req, info=info)


def moment(req=True, **info):
    return Column(DateTime(timezone=True), nullable=not req, info=info)


def flag(default=False, **info):
    return Column(Boolean, nullable=False, default=default, info=info)


ROLES = ["super_admin", "school_admin", "principal", "vice_principal", "accountant", "teacher", "receptionist",
         "librarian", "transport_manager", "hostel_warden", "parent", "student"]
GENDERS = ("female", "male", "other")
AUDIENCES = ("everyone", "staff", "teachers", "parents", "students")


def child(target, req=True, **info):
    """A link whose rows go when the record they belong to is deleted."""
    return Column(ForeignKey(f"{target}.id", ondelete="CASCADE"), nullable=not req, index=True, info=info)


def by():
    """The account that made the record. A rule fills it in."""
    return ref("users", False, readonly=True)
