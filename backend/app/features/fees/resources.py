"""Fee schedules and invoices: lists and rules."""
from ... import models as m
from ...core.resource import Resource as R, bad


def _invoice(ctx, row, changed):
    if row.discount > row.amount:
        bad("The discount can't be larger than the amount.")
    settle(row)


def settle(inv, allow_overpaid=False):
    due = inv.amount - (inv.discount or 0)
    paid = inv.paid or 0
    if paid > due and not allow_overpaid:
        bad("This invoice has already been paid more than that.")
    inv.status = "paid" if paid >= due else "part paid" if paid else "unpaid"


RESOURCES = [
    R("invoices", m.Invoice, "fees", "Invoices", before=(_invoice,), search=("title",), order="-due_date"),
    R("fee_structures", m.FeeStructure, "fees", "Fee schedules", search=("name",), order="-due_date"),
]
