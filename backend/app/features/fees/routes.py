"""Billing a class."""
from fastapi import APIRouter
from sqlalchemy import select

from ... import models as m
from ...core.guards import User
from ...core.security import Ctx

router = APIRouter()


@router.post("/fee-structures/{fee_id}/bill", tags=["fees"])
def bill_class(fee_id: int, ctx: Ctx = User):
    """Create this fee's invoice for every active student in the class who doesn't have one."""
    ctx.need("fees", "create")
    fee = ctx.get(m.FeeStructure, fee_id, lock=True)
    I = m.Invoice
    billed = select(I.student_id).where(I.fee_structure_id == fee.id)
    students = ctx.db.scalars(select(m.Student.id).join(m.Section, m.Section.id == m.Student.section_id).where(
        m.Section.class_id == fee.class_id, m.Student.status == "active", m.Student.id.not_in(billed))).all()
    for sid in students:
        ctx.db.add(I(school_id=fee.school_id, student_id=sid, fee_structure_id=fee.id, title=fee.name,
                     amount=fee.amount, due_date=fee.due_date, discount=0, paid=0, status="unpaid"))
    ctx.log("bill class", "fee_structures", fee.id, {"invoices": len(students)})
    ctx.db.commit()
    return {"created": len(students)}
