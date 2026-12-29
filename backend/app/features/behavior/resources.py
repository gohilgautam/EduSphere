"""Behavior notes and badges: lists and rules."""
from ... import models as m
from ...core.notices import parents_of, tell
from ...core.resource import Resource as R
from ...core.rules import _owned, _stamp


def _told_note(ctx, row):
    if row.shared:
        st = ctx.db.get(m.Student, row.student_id)
        tell(ctx.db, row.school_id, parents_of(ctx.db, st.id), f"New note about {st.full_name}", row.note)


def _achievement(ctx, row, changed):
    row.awarded_on = row.awarded_on or ctx.today


def _told_badge(ctx, row):
    st = ctx.db.get(m.Student, row.student_id)
    tell(ctx.db, row.school_id, {st.user_id, *parents_of(ctx.db, st.id)}, f"{st.full_name} earned a badge", row.title)


RESOURCES = [
    R("behavior_notes", m.BehaviorNote, "behavior", "Behavior notes", before=(_owned, _stamp),
      after_create=_told_note, before_delete=(_owned,)),
    R("achievements", m.Achievement, "behavior", "Awarded badges", before=(_owned, _achievement, _stamp),
      after_create=_told_badge, before_delete=(_owned,), search=("title",)),
]
