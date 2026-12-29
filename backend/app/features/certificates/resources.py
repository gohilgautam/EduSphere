"""Certificates and requests: lists and rules."""
from fastapi import HTTPException
from sqlalchemy import select

from ... import models as m
from ...core.notices import tell
from ...core.resource import Approval, Resource as R
from ...core.rules import _pupil


def _certificate(ctx, row, changed):
    row.issued_on = row.issued_on or ctx.today


def _certificate_no(ctx, row):
    row.serial_no = f"{ctx.school.code}-{row.issued_on:%Y}-{row.id:05d}"


def _certificate_request(ctx, row, changed):
    if ctx.role != "student" and not ctx.can("certificates", "create"):
        raise HTTPException(403, "Your role doesn't have permission to do this.")
    _pupil(ctx, row, changed)
    R = m.CertificateRequest
    if ctx.db.scalar(select(R.id).where(R.student_id == row.student_id, R.kind == row.kind, R.status == "pending")):
        raise HTTPException(409, "There is already a request like this waiting.")


def _decide_certificate(ctx, row, approved):
    if approved:
        made = m.Certificate(school_id=row.school_id, student_id=row.student_id, kind=row.kind, issued_on=ctx.today)
        ctx.db.add(made)
        ctx.db.flush()
        _certificate_no(ctx, made)
        row.certificate_id = made.id
    tell(ctx.db, row.school_id, [ctx.db.get(m.Student, row.student_id).user_id],
         f"{row.kind.capitalize()} {'ready' if approved else 'request rejected'}",
         "Collect it from the school office." if approved else "Ask the school office for the reason.")


RESOURCES = [
    R("certificates", m.Certificate, "certificates", "IDs and certificates", "cd", before=(_certificate,),
      after_create=_certificate_no, search=("serial_no",)),
    R("certificate_requests", m.CertificateRequest, "certificates", "Requests", "c", before=(_certificate_request,),
      approval=Approval("pending", "issued", _decide_certificate), create_needs="view"),
]
