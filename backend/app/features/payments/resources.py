"""Payments and receipts: the list."""
from ... import models as m
from ...core.resource import Resource as R

RESOURCES = [
    R("payments", m.Payment, "payments", "Payments and receipts", "", search=("receipt_no", "reference")),
]
