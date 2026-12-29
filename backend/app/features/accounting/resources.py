"""Income and expense entries: the list."""
from ... import models as m
from ...core.resource import Resource as R

RESOURCES = [
    R("ledger_entries", m.LedgerEntry, "ledger", "Entries", search=("description", "category"), order="-date"),
]
