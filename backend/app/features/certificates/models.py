"""Certificates and requests for them."""
from sqlalchemy import Column, ForeignKey

from ...core.tables import Base, InSchool, choice, day, ref, s, text


class Certificate(InSchool, Base):
    __tablename__ = "certificates"
    __label__ = ("serial_no",)
    student_id = ref("students")
    kind = choice("id card", "enrollment certificate", "transfer certificate", "character certificate")
    serial_no = s(30, False, readonly=True)
    issued_on = day(False)
    valid_until = day(False)
    remarks = text()


class CertificateRequest(InSchool, Base):
    __tablename__ = "certificate_requests"
    student_id = ref("students", optional=True)
    kind = choice("id card", "enrollment certificate", "transfer certificate", "character certificate")
    reason = s(300, False)
    status = choice("pending", "issued", "rejected", default="pending", readonly=True)
    certificate_id = Column(ForeignKey("certificates.id", ondelete="SET NULL"), index=True, info={"readonly": True})
