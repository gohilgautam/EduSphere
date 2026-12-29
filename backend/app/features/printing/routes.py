"""Printed certificates, payslips and receipts."""
from datetime import date
from typing import Literal

from fastapi import APIRouter, HTTPException

from ... import models as m
from ...core.guards import User
from ...core.security import Ctx

router = APIRouter()


@router.get("/print/{kind}/{row_id}", tags=["app"])
def print_document(kind: Literal["certificates", "payslips", "payments"], row_id: int, ctx: Ctx = User):
    module, model = {"certificates": ("certificates", m.Certificate), "payslips": ("payroll", m.Payslip),
                     "payments": ("payments", m.Payment)}[kind]
    ctx.need(module)
    row = ctx.get(model, row_id)
    own_payslip = kind == "payslips" and ctx.db.get(m.Staff, row.staff_id).user_id == ctx.user.id
    if not own_payslip:
        ctx.need(module, "print")
    school = ctx.db.get(m.School, row.school_id)
    doc = {"school": {k: getattr(school, k) for k in ("name", "motto", "address", "phone", "email", "logo_url",
                                                      "currency")}, "body": None, "layout": "document"}
    cash = lambda v: f"{school.currency} {v:,.2f}"  # noqa: E731
    if kind == "payslips":
        staff = ctx.db.get(m.Staff, row.staff_id)
        return doc | {"title": f"Payslip for {date.fromisoformat(row.month + '-01'):%B %Y}", "number": None, "fields": [
            ["Name", staff.full_name], ["Employee number", staff.employee_no], ["Position", staff.position],
            ["Basic pay", cash(row.basic)], ["Allowances", cash(row.allowances)],
            ["Deductions", cash(row.deductions)], ["Unpaid leave", cash(row.unpaid_leave)],
            ["Net pay", cash(row.net)], ["Status", row.status.capitalize()]]}
    st = ctx.db.get(m.Student, row.student_id)
    section = ctx.db.get(m.Section, st.section_id) if st.section_id else None
    if kind == "payments":
        if row.status != "received":
            raise HTTPException(409, "This payment hasn't been received yet.")
        inv = ctx.db.get(m.Invoice, row.invoice_id)
        return doc | {"title": "Fee receipt", "number": row.receipt_no, "fields": [
            ["Student", st.full_name], ["Admission number", st.admission_no], ["For", inv.title],
            ["Amount received", cash(row.amount)], ["Method", row.method.capitalize()],
            ["Reference", row.reference or "None"], ["Date", f"{row.paid_at:%d %B %Y}"],
            ["Balance on this invoice", cash(max(inv.amount - inv.discount - inv.paid, 0))]]}
    fields = [["Name", st.full_name], ["Admission number", st.admission_no],
              ["Class", section.name if section else "None"],
              ["Date of birth", f"{st.date_of_birth:%d %B %Y}" if st.date_of_birth else "Not recorded"]]
    if row.valid_until:
        fields.append(["Valid until", f"{row.valid_until:%d %B %Y}"])
    if row.kind == "id card":
        return doc | {"title": "Student ID", "number": row.serial_no, "layout": "card",
                      "fields": fields + [["Blood group", st.blood_group or "Not recorded"]]}
    enrolled = f"{st.admitted_on:%d %B %Y}" if st.admitted_on else "their admission date"
    body = {"enrollment certificate": f"This is to certify that {st.full_name} has been enrolled at {school.name} "
                                      f"since {enrolled}.",
            "transfer certificate": f"This is to certify that {st.full_name} studied at {school.name} from {enrolled}. "
                                    "This certificate is issued for transfer to another school.",
            "character certificate": f"This is to certify that {st.full_name}, enrolled at {school.name} since "
                                     f"{enrolled}, has been of good conduct."}[row.kind]
    return doc | {"title": row.kind.capitalize(), "number": row.serial_no, "fields": fields +
                  [["Issued on", f"{row.issued_on:%d %B %Y}"]], "body": " ".join(filter(None, [body, row.remarks]))}
