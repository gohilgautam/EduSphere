"""Income and expense entries."""
from ...core.tables import Base, InSchool, choice, day, flag, money, s


class LedgerEntry(InSchool, Base):
    __tablename__ = "ledger_entries"
    __label__ = ("description",)
    kind = choice("income", "expense")
    category = s(60, help="For example Utilities or Donations")
    description = s(200)
    amount = money()
    date = day()
    reference = s(100, False)
    reconciled = flag(help="Matched against the bank statement")
