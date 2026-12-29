"""Staff leave requests and yearly allowances."""
from sqlalchemy import UniqueConstraint

from ...core.tables import Base, InSchool, choice, day, num, ref, text

LEAVE = ("casual", "sick", "earned", "unpaid")


class LeaveBalance(InSchool, Base):
    __tablename__ = "leave_balances"
    staff_id = ref("staff")
    year = num(minimum=2000)
    kind = choice(*LEAVE)
    days = num()
    __table_args__ = (UniqueConstraint("staff_id", "year", "kind"),)


class LeaveRequest(InSchool, Base):
    __tablename__ = "leave_requests"
    staff_id = ref("staff", optional=True, help="Leave empty for yourself")
    kind = choice(*LEAVE)
    start_date = day()
    end_date = day()
    reason = text()
    status = choice("pending", "approved", "rejected", default="pending", readonly=True)
