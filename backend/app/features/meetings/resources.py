"""Meeting times: the list and its rules."""
from fastapi import HTTPException

from ... import models as m
from ...core.resource import Resource as R


def _free_slot(ctx, row, changed):
    if row.student_id:
        raise HTTPException(409, "This time is booked. Cancel the booking first.")


RESOURCES = [
    R("meeting_slots", m.MeetingSlot, "meetings", "Meeting times", "d", before_delete=(_free_slot,), order="date"),
]
