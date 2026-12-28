"""Which tables each module exposes, and the rules that run before a row is saved."""
from dataclasses import dataclass
from typing import Callable

from fastapi import HTTPException
from sqlalchemy import func, or_, select

from . import models as m


def bad(message: str):
    raise HTTPException(422, message)


# --- Rules ----------------------------------------------------------------------------------------
# before(ctx, row, changed): `changed` maps field -> old value. On create, `row.id` is None.
def _user(ctx, u, changed):
    if u.role in ("super_admin", "school_admin") or changed.get("role") in ("super_admin", "school_admin"):
        if ctx.role != "super_admin":
            raise HTTPException(403, "Only a super administrator can manage administrator accounts.")
    if u.id == ctx.user.id and "role" in changed:
        raise HTTPException(403, "You can't change your own role.")
    if u.role == "super_admin" and (u.id is None or "role" in changed):  # `init` creates the only one
        raise HTTPException(409, "There can be only one super administrator.")
    u.username = u.username.strip().lower()
    u.email = u.email.strip().lower() if u.email else None
    if u.role == "super_admin":
        u.school_id = None
    elif u.school_id is None:
        bad("Choose a school first.")
    if "email" in changed:
        u.email_verified_at = None
    if "phone" in changed:
        u.phone_verified_at = None


def _school(ctx, row, changed):
    if ctx.role != "super_admin" and (row.id is None or {"is_active", "code"} & changed.keys()):
        raise HTTPException(403, "Only a super administrator can create, rename the code of, or deactivate a school.")
    from zoneinfo import available_timezones
    if row.timezone and row.timezone not in available_timezones():
        bad("Unknown time zone. Use a name such as Asia/Kolkata.")


def _one_active_year(ctx, row, changed):
    if row.is_active:
        Y = m.AcademicYear
        for other in ctx.db.scalars(select(Y).where(Y.school_id == row.school_id, Y.is_active, Y.id != (row.id or 0))):
            other.is_active = False


def _account(*roles, exclude=()):
    def rule(ctx, row, changed):
        if row.user_id and "user_id" in changed:
            role = ctx.db.get(m.User, row.user_id).role
            if (roles and role not in roles) or role in exclude:
                bad(f"That account has the role {role.replace('_', ' ')}, so it can't be linked here.")
    return rule


def _timetable(ctx, row, changed):
    if row.end_time <= row.start_time:
        bad("The end time must be after the start time.")
    T = m.TimetableSlot
    # One writer at a time per school, so two people can't book the same room together.
    ctx.db.execute(select(m.School.id).where(m.School.id == row.school_id).with_for_update())
    same = [("section_id", "This class"), ("room_id", "This room"), ("staff_id", "This teacher")]
    for clash in ctx.db.scalars(select(T).where(
            T.school_id == row.school_id, T.id != (row.id or 0), T.weekday == row.weekday,
            T.start_time < row.end_time, T.end_time > row.start_time,
            or_(*[getattr(T, f) == getattr(row, f) for f, _ in same if getattr(row, f)]))):
        who = next(label for f, label in same if getattr(row, f) and getattr(row, f) == getattr(clash, f))
        raise HTTPException(409, f"{who} already has a lesson on {row.weekday} from "
                                 f"{clash.start_time:%H:%M} to {clash.end_time:%H:%M}.")


def _paper(ctx, row, changed):
    if row.id and row.status in ("submitted", "approved", "published"):
        raise HTTPException(409, "This paper has been submitted, so it can't be edited.")
    if row.pass_marks > row.max_marks:
        bad("Pass marks can't be higher than maximum marks.")
    get = ctx.db.get
    row.title = f"{get(m.Exam, row.exam_id).name} · {get(m.Subject, row.subject_id).name} · " \
                f"{get(m.Section, row.section_id).name}"


def _leave(ctx, row, changed):
    mine = ctx.db.scalar(select(m.Staff.id).where(m.Staff.user_id == ctx.user.id))
    row.staff_id = row.staff_id or mine
    if row.staff_id is None:
        bad("Your account isn't linked to a staff record. Ask the school office to link it.")
    if row.staff_id != mine and not ctx.can("leave", "edit"):
        bad("Choose your own staff record.")
    if row.id and row.status != "pending":
        raise HTTPException(409, "This request has already been decided.")
    check_leave_balance(ctx, row)


def leave_days(start, end):
    return (end - start).days + 1


def leave_used(ctx, staff_id, kind, year, skip=0):
    L = m.LeaveRequest
    rows = ctx.db.scalars(select(L).where(L.staff_id == staff_id, L.kind == kind, L.status == "approved", L.id != skip,
                                          func.extract("year", L.start_date) == year))
    return sum(leave_days(r.start_date, r.end_date) for r in rows)


def check_leave_balance(ctx, row):
    if row.end_date < row.start_date:
        bad("The end date can't be before the start date.")
    if row.kind == "unpaid":
        return
    B, year = m.LeaveBalance, row.start_date.year
    allowed = ctx.db.scalar(select(B.days).where(B.staff_id == row.staff_id, B.kind == row.kind, B.year == year))
    if allowed is None:
        return  # the school hasn't set a limit
    left = allowed - leave_used(ctx, row.staff_id, row.kind, year, row.id or 0)
    if leave_days(row.start_date, row.end_date) > left:
        bad(f"Only {left} days of {row.kind} leave are left in {year}.")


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


def _loan(ctx, row, changed):
    if bool(row.student_id) == bool(row.staff_id):
        bad("Choose either a student or a staff member.")
    row.loaned_on = row.loaned_on or ctx.today
    if row.due_on < row.loaned_on:
        bad("The due date can't be before the loan date.")
    if row.returned_on is None and (row.id is None or "book_id" in changed):
        book = ctx.db.scalar(select(m.Book).where(m.Book.id == row.book_id).with_for_update())
        out = ctx.db.scalar(select(func.count()).where(m.Loan.book_id == book.id, m.Loan.returned_on.is_(None),
                                                       m.Loan.id != (row.id or 0)))
        if out >= book.copies:
            raise HTTPException(409, "Every copy of this book is on loan.")


def _allocation(ctx, row, changed):
    A = m.HostelAllocation
    row.start_date = row.start_date or ctx.today
    room = ctx.db.scalar(select(m.HostelRoom).where(m.HostelRoom.id == row.room_id).with_for_update())
    current = select(func.count()).where(A.end_date.is_(None), A.id != (row.id or 0))
    if ctx.db.scalar(current.where(A.room_id == room.id)) >= room.beds:
        raise HTTPException(409, "This room is full.")
    if ctx.db.scalar(current.where(A.student_id == row.student_id)):
        raise HTTPException(409, "This student already has a room. End that stay first.")


def _stock(ctx, row, changed):
    item = ctx.db.scalar(select(m.Item).where(m.Item.id == row.item_id).with_for_update())
    if item.quantity + row.change < 0:
        bad(f"Only {item.quantity} in stock.")
    item.quantity += row.change
    row.date = row.date or ctx.today


def _visitor(ctx, row, changed):
    row.arrived_at = row.arrived_at or m.now()


def _certificate(ctx, row, changed):
    row.issued_on = row.issued_on or ctx.today


def _certificate_no(ctx, row):
    row.serial_no = f"{ctx.school.code}-{row.issued_on:%Y}-{row.id:05d}"


def _own_file(ctx, row, changed):
    if row.file_id and "file_id" in changed and ctx.db.get(m.StoredFile, row.file_id).owner_id != ctx.user.id:
        bad("Upload the file yourself before attaching it.")


# --- Approvals ------------------------------------------------------------------------------------
def _decide_leave(ctx, row, approved):
    if ctx.db.get(m.Staff, row.staff_id).user_id == ctx.user.id:
        raise HTTPException(403, "Someone else must decide your own leave request.")
    if approved:
        check_leave_balance(ctx, row)


def _decide_payslip(ctx, row, approved):
    if ctx.db.get(m.Staff, row.staff_id).user_id == ctx.user.id:
        raise HTTPException(403, "Someone else must decide your own payslip.")


def _decide_user(ctx, row, approved):
    _user(ctx, row, {})


@dataclass(frozen=True)
class Approval:
    waiting: str
    approved: str = "approved"
    check: Callable | None = None


# --- Registry -------------------------------------------------------------------------------------
@dataclass(frozen=True)
class Resource:
    key: str
    model: type
    module: str
    title: str
    write: str = "ced"  # generic create, edit, delete
    before: tuple = ()
    after_create: Callable | None = None
    approval: Approval | None = None
    search: tuple[str, ...] = ()
    order: str = "-id"
    tab: bool = True  # shown as a tab in the module page
    create_needs: str = "create"  # stricter where the module's create permission means something smaller


R = Resource
_LIST = [
    R("schools", m.School, "school_profile", "Schools", before=(_school,), search=("name", "code"), order="name"),
    R("users", m.User, "users", "Accounts", before=(_user,), search=("full_name", "username", "email"),
      approval=Approval("pending", "active", _decide_user), order="full_name"),
    R("academic_years", m.AcademicYear, "academic_years", "Academic years", before=(_one_active_year,),
      order="-start_date"),
    R("terms", m.Term, "academic_years", "Terms", order="start_date"),
    R("branches", m.Branch, "branches", "Branches", search=("name", "code"), order="name"),

    R("applications", m.Application, "admissions", "Applications", search=("applicant_name", "guardian_name"),
      approval=Approval("pending")),
    R("students", m.Student, "students", "Students", before=(_account("student"),),
      search=("full_name", "admission_no"), order="full_name"),
    R("guardians", m.Guardian, "students", "Guardians", before=(_account("parent"),), search=("name", "phone"),
      order="name"),
    R("student_attendance", m.StudentAttendance, "student_attendance", "Attendance records", "", order="-date"),
    R("student_movements", m.StudentMovement, "promotion", "Movement history", "", order="-date"),
    R("certificates", m.Certificate, "certificates", "IDs and certificates", "cd", before=(_certificate,),
      after_create=_certificate_no, search=("serial_no",)),

    R("classes", m.SchoolClass, "classes", "Classes", search=("name",), order="level"),
    R("sections", m.Section, "classes", "Sections", search=("name",), order="name"),
    R("subjects", m.Subject, "subjects", "Subjects", search=("name", "code"), order="name"),
    R("teaching_assignments", m.TeachingAssignment, "subjects", "Subject teachers"),
    R("rooms", m.Room, "timetables", "Rooms", search=("name",), order="name"),
    R("timetable_slots", m.TimetableSlot, "timetables", "Lessons", before=(_timetable,), order="start_time"),
    R("assignments", m.Assignment, "homework", "Assignments", before=(_own_file,), search=("title",),
      order="-due_at"),
    R("submissions", m.Submission, "homework", "Submitted work", "", order="-submitted_at"),
    R("lessons", m.Lesson, "online_learning", "Lessons and materials", before=(_own_file,), search=("title",)),
    R("exams", m.Exam, "examinations", "Exams", search=("name",), order="-start_date"),
    R("exam_papers", m.ExamPaper, "examinations", "Papers", before=(_paper,), search=("title",), order="-date",
      approval=Approval("submitted")),
    R("marks", m.Mark, "results", "Marks", ""),
    R("grade_bands", m.GradeBand, "examinations", "Grade scale", order="-min_percent"),

    R("staff", m.Staff, "staff", "Staff", before=(_account(exclude=("student", "parent", "super_admin")),),
      search=("full_name", "employee_no", "position"), order="full_name"),
    R("staff_attendance", m.StaffAttendance, "staff_attendance", "Attendance records", "", order="-date"),
    R("leave_requests", m.LeaveRequest, "leave", "Leave requests", before=(_leave,),
      approval=Approval("pending", check=_decide_leave), order="-start_date"),
    R("leave_balances", m.LeaveBalance, "leave", "Yearly allowance", order="-year", create_needs="edit"),
    R("payslips", m.Payslip, "payroll", "Payslips", "", approval=Approval("pending", check=_decide_payslip),
      order="-month"),
    R("salary_structures", m.SalaryStructure, "payroll", "Salaries"),

    R("invoices", m.Invoice, "fees", "Invoices", before=(_invoice,), search=("title",), order="-due_date"),
    R("fee_structures", m.FeeStructure, "fees", "Fee schedules", search=("name",), order="-due_date"),
    R("payments", m.Payment, "payments", "Payments and receipts", "", search=("receipt_no", "reference")),
    R("ledger_entries", m.LedgerEntry, "ledger", "Entries", search=("description", "category"), order="-date"),

    R("loans", m.Loan, "library", "Loans", before=(_loan,)),
    R("books", m.Book, "library", "Books", search=("title", "author", "isbn"), order="title"),
    R("routes", m.Route, "transport", "Routes", search=("name",), order="name"),
    R("route_students", m.RouteStudent, "transport", "Riders"),
    R("vehicles", m.Vehicle, "transport", "Vehicles", search=("registration_no",), order="registration_no"),
    R("drivers", m.Driver, "transport", "Drivers", search=("name",), order="name"),
    R("vehicle_positions", m.VehiclePosition, "transport", "GPS positions", "", order="-recorded_at", tab=False),
    R("hostel_allocations", m.HostelAllocation, "hostel", "Room allocation", "cd", before=(_allocation,)),
    R("hostel_rooms", m.HostelRoom, "hostel", "Rooms", search=("name",), order="name"),
    R("hostels", m.Hostel, "hostel", "Hostels", search=("name",), order="name"),
    R("hostel_attendance", m.HostelAttendance, "hostel", "Attendance records", "", order="-date"),
    R("items", m.Item, "inventory", "Stock", search=("name", "category"), order="name"),
    R("stock_movements", m.StockMovement, "inventory", "Stock movements", "c", before=(_stock,)),
    R("assets", m.Asset, "inventory", "Assets", search=("name", "tag"), order="name"),
    R("visitors", m.Visitor, "visitors", "Visitors", before=(_visitor,), search=("name", "host"),
      order="-arrived_at"),

    R("notifications", m.Notification, "notifications", "Sent messages", "", search=("title",)),
    R("announcements", m.Announcement, "events", "Announcements", search=("title",)),
    R("events", m.Event, "events", "Calendar", search=("title",), order="-starts_at"),
    R("audit_logs", m.AuditLog, "logs", "Activity", "", search=("username", "action", "entity")),
]
RESOURCES: dict[str, Resource] = {r.key: r for r in _LIST}
BY_MODEL = {r.model: r for r in _LIST}
BY_TABLE = {r.model.__tablename__: r for r in _LIST}
MODEL_BY_TABLE = {mapper.class_.__tablename__: mapper.class_ for mapper in m.Base.registry.mappers}

# Lists that a role may not read even with the module's view permission.
def visible(ctx, res: Resource) -> bool:
    if not ctx.can(res.module):
        return False
    if res.model is m.Notification:
        return ctx.can("notifications", "create")
    if ctx.role in ("student", "parent", "teacher"):
        from .access import AUDIENCE, FAMILY, OWN_STAFF, TEACHER
        rules = TEACHER if ctx.role == "teacher" else FAMILY
        return res.model in rules or res.model in AUDIENCE or (ctx.role == "teacher" and res.model in OWN_STAFF)
    return True


__all__ = ["RESOURCES", "Approval", "Resource", "bad"]
