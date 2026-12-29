"""Academic years and terms: lists and rules."""
from sqlalchemy import select

from ... import models as m
from ...core.resource import Resource as R


def _one_active_year(ctx, row, changed):
    if row.is_active:
        Y = m.AcademicYear
        for other in ctx.db.scalars(select(Y).where(Y.school_id == row.school_id, Y.is_active, Y.id != (row.id or 0))):
            other.is_active = False


RESOURCES = [
    R("academic_years", m.AcademicYear, "academic_years", "Academic years", before=(_one_active_year,),
      order="-start_date"),
    R("terms", m.Term, "academic_years", "Terms", order="start_date"),
]
