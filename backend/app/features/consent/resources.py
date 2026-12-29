"""Consent forms and replies: lists and rules."""
from ... import models as m
from ...core.notices import section_people, tell
from ...core.resource import Resource as R, bad
from ...core.rules import _owned, _stamp


def _consent(ctx, row, changed):
    if ctx.role == "teacher" and row.section_id is None:
        bad("Choose one of your sections.")


def _told_consent(ctx, row):
    tell(ctx.db, row.school_id, section_people(ctx.db, row.school_id, row.section_id), f"Please sign: {row.title}",
         f"Answer by {row.due_on:%d %b %Y} under Consent forms.")


RESOURCES = [
    R("consent_forms", m.ConsentForm, "consent", "Consent forms", before=(_owned, _consent, _stamp),
      after_create=_told_consent, before_delete=(_owned,), search=("title",), order="-due_on", create_needs="edit"),
    R("consent_replies", m.ConsentReply, "consent", "Replies", ""),
]
