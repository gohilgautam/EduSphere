"""Payments and receipts."""
from ...core.tables import Base, InSchool, choice, flag, moment, money, ref, s


class Payment(InSchool, Base):
    __tablename__ = "payments"
    __label__ = ("receipt_no",)
    receipt_no = s(30, False)
    invoice_id = ref("invoices")
    student_id = ref("students")
    amount = money()
    method = choice("cash", "cheque", "bank transfer", "upi", "card", "online")
    reference = s(100, False)
    status = choice("started", "received", default="received")
    paid_at = moment(False)
    reconciled = flag()
