"""Syllabus progress."""
from datetime import timedelta

from fastapi import APIRouter
from sqlalchemy import func, select

from ... import models as m
from ...core.guards import User, staff_only
from ...core.scope import scoped
from ...core.security import Ctx

router = APIRouter()


@router.get("/syllabus", tags=["lesson_plans"])
def syllabus(ctx: Ctx = User):
    """How much of each subject's plan is finished."""
    staff_only(ctx)
    ctx.need("lesson_plans")
    P = m.LessonPlan
    plans = scoped(ctx, P).subquery()
    late = (plans.c.status != "completed") & (plans.c.week_start < ctx.today - timedelta(days=7))
    rows = ctx.db.execute(select(m.Section.name, m.Subject.name, func.count(),
                                 func.count().filter(plans.c.status == "completed"), func.count().filter(late))
                          .select_from(plans).join(m.Section, m.Section.id == plans.c.section_id)
                          .join(m.Subject, m.Subject.id == plans.c.subject_id)
                          .group_by(m.Section.name, m.Subject.name).order_by(m.Section.name, m.Subject.name))
    return [{"section": a, "subject": b, "planned": n, "completed": d, "behind": x} for a, b, n, d, x in rows]
