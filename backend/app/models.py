"""All tables. They live in the `campusly` Postgres schema.

Column `info` drives validation and the generated forms:
  choices  allowed values            readonly  only workflows may set it
  hidden   never sent to clients     long      multi-line text
  optional filled in by a rule       min       smallest number allowed
  help     hint shown under the field
"""
from datetime import datetime, timezone

from sqlalchemy import (JSON, Boolean, Column, Date, DateTime, Float, ForeignKey, Integer, LargeBinary, MetaData,
                        Numeric, String, Text, Time, UniqueConstraint)
from sqlalchemy.orm import DeclarativeBase, declared_attr

SCHEMA = "campusly"


def now() -> datetime:
    return datetime.now(timezone.utc)


class Base(DeclarativeBase):
    metadata = MetaData(schema=SCHEMA, naming_convention={
        "ix": "ix_%(table_name)s_%(column_0_name)s", "uq": "uq_%(table_name)s_%(column_0_N_name)s",
        "fk": "fk_%(table_name)s_%(column_0_name)s", "pk": "pk_%(table_name)s"})
    __label__ = ("name",)
    id = Column(Integer, primary_key=True)
    created_at = Column(DateTime(timezone=True), default=now, nullable=False)


class InSchool:
    @declared_attr
    def school_id(cls):
        return Column(ForeignKey("schools.id"), nullable=False, index=True)


def s(n=120, req=True, **info):
    return Column(String(n), nullable=not req, info=info)


def text(req=False, **info):
    return Column(Text, nullable=not req, info={"long": True, **info})


def choice(*options, default=None, req=True, **info):
    return Column(String(30), nullable=not req, default=default, info={"choices": list(options), **info})


def ref(target, req=True, **info):
    return Column(ForeignKey(f"{target}.id"), nullable=not req, index=True, info=info)


def num(req=True, default=None, minimum=0, **info):
    return Column(Integer, nullable=not req, default=default, info={"min": minimum, **info})


def money(req=True, default=None, **info):
    return Column(Numeric(12, 2), nullable=not req, default=default, info={"min": 0, **info})


def day(req=True, **info):
    return Column(Date, nullable=not req, info=info)


def moment(req=True, **info):
    return Column(DateTime(timezone=True), nullable=not req, info=info)


def flag(default=False, **info):
    return Column(Boolean, nullable=False, default=default, info=info)


ROLES = ["super_admin", "school_admin", "principal", "vice_principal", "accountant", "teacher", "receptionist",
         "librarian", "transport_manager", "hostel_warden", "parent", "student"]
ATTENDANCE = ("present", "absent", "late", "excused")
STAFF_DAY = ("present", "absent", "late", "leave")
GENDERS = ("female", "male", "other")
AUDIENCES = ("everyone", "staff", "teachers", "parents", "students")


# --- Administration -------------------------------------------------------------------------------
class School(Base):
    __tablename__ = "schools"
    name = s()
    code = Column(String(20), nullable=False, unique=True, info={"help": "People enter this when they register."})
    motto = s(200, False)
    address = text()
    phone = s(20, False)
    email = s(200, False)
    website = s(200, False)
    logo_url = s(500, False)
    brand_color = s(7, False, help="Hex colour, for example #1f4e5f")
    currency = Column(String(3), nullable=False, default="INR")
    timezone = Column(String(50), nullable=False, default="Asia/Kolkata")
    library_fine_per_day = money(default=2)
    is_active = flag(True)
    auth_levels = Column(JSON, nullable=False, default=dict, info={"hidden": True})


class Branch(InSchool, Base):
    __tablename__ = "branches"
    name = s()
    code = s(20)
    address = text()
    phone = s(20, False)
    is_main = flag()
    __table_args__ = (UniqueConstraint("school_id", "code"),)


class User(Base):
    __tablename__ = "users"
    __label__ = ("full_name", "username")
    school_id = Column(ForeignKey("schools.id"), index=True)
    branch_id = ref("branches", False)
    username = Column(String(60), nullable=False, unique=True)
    full_name = s()
    role = choice(*ROLES)
    email = s(200, False)
    phone = s(20, False, help="With country code, for example +919876543210")
    status = choice("pending", "active", "rejected", "disabled", default="active", readonly=True)
    email_verified_at = moment(False, readonly=True)
    phone_verified_at = moment(False, readonly=True)
    last_login_at = moment(False, readonly=True)
    locked_until = moment(False, readonly=True)
    failed_attempts = Column(Integer, nullable=False, default=0, info={"readonly": True})
    password_hash = Column(String(255), info={"hidden": True})
    totp_secret = Column(String(255), info={"hidden": True})
    totp_confirmed = flag(hidden=True)
    totp_last_step = Column(Integer, nullable=False, default=0, info={"hidden": True})


class Picture(Base):
    """A profile picture (user_id is set) or a school logo (schools.logo_url points to it)."""
    __tablename__ = "pictures"
    user_id = Column(ForeignKey("users.id", ondelete="CASCADE"), unique=True)
    key = Column(String(32), nullable=False, unique=True)  # random, so a changed picture gets a new address
    content_type = s(30)
    data = Column(LargeBinary, nullable=False, info={"hidden": True})


class RolePermission(InSchool, Base):
    """A school's override of the default permissions for one role and module."""
    __tablename__ = "role_permissions"
    role = s(30)
    module = s(40)
    actions = s(10)
    __table_args__ = (UniqueConstraint("school_id", "role", "module"),)


class AcademicYear(InSchool, Base):
    __tablename__ = "academic_years"
    name = s(40, help="For example 2026-27")
    start_date = day()
    end_date = day()
    is_active = flag()


class Term(InSchool, Base):
    __tablename__ = "terms"
    academic_year_id = ref("academic_years")
    name = s(60)
    start_date = day()
    end_date = day()


# --- Students -------------------------------------------------------------------------------------
class SchoolClass(InSchool, Base):
    __tablename__ = "classes"
    name = s(60, help="For example Grade 5")
    level = num(default=1, help="Used for sorting")
    branch_id = ref("branches", False)


class Section(InSchool, Base):
    __tablename__ = "sections"
    class_id = ref("classes")
    name = s(60, help="Full name, for example Grade 5 A")
    capacity = num(default=40, minimum=1)
    class_teacher_id = ref("staff", False)


class Application(InSchool, Base):
    __tablename__ = "applications"
    __label__ = ("applicant_name",)
    applicant_name = s()
    date_of_birth = day(False)
    gender = choice(*GENDERS, req=False)
    class_id = ref("classes", False)
    guardian_name = s()
    guardian_phone = s(20)
    guardian_email = s(200, False)
    notes = text()
    status = choice("pending", "approved", "rejected", "enrolled", default="pending", readonly=True)


class Student(InSchool, Base):
    __tablename__ = "students"
    __label__ = ("full_name", "admission_no")
    admission_no = s(30)
    full_name = s()
    section_id = ref("sections", False)
    branch_id = ref("branches", False)
    date_of_birth = day(False)
    gender = choice(*GENDERS, req=False)
    phone = s(20, False)
    address = text()
    blood_group = s(5, False)
    admitted_on = day(False)
    status = choice("active", "transferred", "graduated", "withdrawn", default="active")
    user_id = Column(ForeignKey("users.id"), unique=True, info={"help": "The student's sign-in account"})
    __table_args__ = (UniqueConstraint("school_id", "admission_no"),)


class Guardian(InSchool, Base):
    __tablename__ = "guardians"
    student_id = ref("students")
    name = s()
    relationship = choice("mother", "father", "guardian", "other", default="guardian")
    phone = s(20, False)
    email = s(200, False)
    user_id = ref("users", False, help="Link a parent account to give it access to this child")


class StudentAttendance(InSchool, Base):
    __tablename__ = "student_attendance"
    student_id = ref("students")
    date = day()
    status = choice(*ATTENDANCE)
    note = s(200, False)
    __table_args__ = (UniqueConstraint("student_id", "date"),)


class StudentMovement(InSchool, Base):
    __tablename__ = "student_movements"
    student_id = ref("students")
    kind = choice("promotion", "section change", "transfer", "withdrawal", "graduation")
    from_section_id = ref("sections", False)
    to_section_id = ref("sections", False)
    date = day()
    note = s(300, False)


class Certificate(InSchool, Base):
    __tablename__ = "certificates"
    __label__ = ("serial_no",)
    student_id = ref("students")
    kind = choice("id card", "enrollment certificate", "transfer certificate", "character certificate")
    serial_no = s(30, False, readonly=True)
    issued_on = day(False)
    valid_until = day(False)
    remarks = text()


# --- Academics ------------------------------------------------------------------------------------
class Subject(InSchool, Base):
    __tablename__ = "subjects"
    name = s(80)
    code = s(20)
    __table_args__ = (UniqueConstraint("school_id", "code"),)


class TeachingAssignment(InSchool, Base):
    __tablename__ = "teaching_assignments"
    section_id = ref("sections")
    subject_id = ref("subjects")
    staff_id = ref("staff")
    __table_args__ = (UniqueConstraint("section_id", "subject_id", "staff_id"),)


class Room(InSchool, Base):
    __tablename__ = "rooms"
    name = s(60)
    capacity = num(False)
    branch_id = ref("branches", False)


class TimetableSlot(InSchool, Base):
    __tablename__ = "timetable_slots"
    section_id = ref("sections")
    weekday = choice("Monday", "Tuesday", "Wednesday", "Thursday", "Friday", "Saturday", "Sunday")
    start_time = Column(Time, nullable=False)
    end_time = Column(Time, nullable=False)
    subject_id = ref("subjects")
    staff_id = ref("staff", False)
    room_id = ref("rooms", False)


class StoredFile(InSchool, Base):
    __tablename__ = "files"
    owner_id = ref("users")
    name = s(200)
    content_type = s(100)
    size = num()
    data = Column(LargeBinary, nullable=False, info={"hidden": True})


class Assignment(InSchool, Base):
    __tablename__ = "assignments"
    __label__ = ("title",)
    title = s(200)
    section_id = ref("sections")
    subject_id = ref("subjects")
    due_at = moment()
    max_marks = num(default=10, minimum=1)
    instructions = text()
    file_id = ref("files", False)


class Submission(InSchool, Base):
    __tablename__ = "submissions"
    assignment_id = ref("assignments")
    student_id = ref("students")
    answer = text()
    file_id = ref("files", False)
    submitted_at = moment()
    marks = Column(Numeric(6, 2))
    feedback = text()
    __table_args__ = (UniqueConstraint("assignment_id", "student_id"),)


class Lesson(InSchool, Base):
    __tablename__ = "lessons"
    __label__ = ("title",)
    title = s(200)
    section_id = ref("sections")
    subject_id = ref("subjects")
    content = text()
    link = s(500, False, help="Video or live class link")
    starts_at = moment(False, help="For live classes")
    file_id = ref("files", False)


class Exam(InSchool, Base):
    __tablename__ = "exams"
    name = s(100)
    term_id = ref("terms", False)
    start_date = day()
    end_date = day()


class ExamPaper(InSchool, Base):
    __tablename__ = "exam_papers"
    __label__ = ("title",)
    title = s(300, False, readonly=True)
    exam_id = ref("exams")
    section_id = ref("sections")
    subject_id = ref("subjects")
    date = day()
    start_time = Column(Time)
    max_marks = num(default=100, minimum=1)
    pass_marks = num(default=35)
    status = choice("draft", "submitted", "approved", "rejected", "published", default="draft", readonly=True)
    __table_args__ = (UniqueConstraint("exam_id", "section_id", "subject_id"),)


class Mark(InSchool, Base):
    __tablename__ = "marks"
    paper_id = ref("exam_papers")
    student_id = ref("students")
    marks = Column(Numeric(6, 2))
    absent = flag()
    remark = s(200, False)
    __table_args__ = (UniqueConstraint("paper_id", "student_id"),)


class GradeBand(InSchool, Base):
    __tablename__ = "grade_bands"
    __label__ = ("grade",)
    grade = s(5)
    min_percent = num()
    description = s(60, False)
    __table_args__ = (UniqueConstraint("school_id", "grade"),)


# --- Staff ----------------------------------------------------------------------------------------
class Staff(InSchool, Base):
    __tablename__ = "staff"
    __label__ = ("full_name", "employee_no")
    employee_no = s(30)
    full_name = s()
    position = s(80)
    department = s(80, False)
    branch_id = ref("branches", False)
    phone = s(20, False)
    email = s(200, False)
    joined_on = day(False)
    status = choice("active", "on leave", "left", default="active")
    user_id = Column(ForeignKey("users.id"), unique=True, info={"help": "The staff member's sign-in account"})
    __table_args__ = (UniqueConstraint("school_id", "employee_no"),)


class StaffAttendance(InSchool, Base):
    __tablename__ = "staff_attendance"
    staff_id = ref("staff")
    date = day()
    status = choice(*STAFF_DAY)
    note = s(200, False)
    __table_args__ = (UniqueConstraint("staff_id", "date"),)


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


class SalaryStructure(InSchool, Base):
    __tablename__ = "salary_structures"
    staff_id = Column(ForeignKey("staff.id"), nullable=False, unique=True)
    basic = money()
    allowances = money(default=0)
    deductions = money(default=0)


class Payslip(InSchool, Base):
    __tablename__ = "payslips"
    staff_id = ref("staff")
    month = s(7)
    basic = money()
    allowances = money(default=0)
    deductions = money(default=0)
    unpaid_leave = money(default=0)
    net = money()
    status = choice("pending", "approved", "rejected", "paid", default="pending", readonly=True)
    paid_on = day(False, readonly=True)
    __table_args__ = (UniqueConstraint("staff_id", "month"),)


# --- Finance --------------------------------------------------------------------------------------
class FeeStructure(InSchool, Base):
    __tablename__ = "fee_structures"
    name = s(100, help="For example Term 1 tuition")
    class_id = ref("classes")
    amount = money()
    due_date = day()


class Invoice(InSchool, Base):
    __tablename__ = "invoices"
    __label__ = ("title",)
    student_id = ref("students")
    fee_structure_id = ref("fee_structures", False)
    title = s(120)
    amount = money()
    discount = money(default=0)
    paid = money(default=0, readonly=True)
    due_date = day()
    status = choice("unpaid", "part paid", "paid", default="unpaid", readonly=True)
    __table_args__ = (UniqueConstraint("student_id", "fee_structure_id"),)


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


# --- Operations -----------------------------------------------------------------------------------
class Book(InSchool, Base):
    __tablename__ = "books"
    __label__ = ("title",)
    title = s(200)
    author = s(120, False)
    isbn = s(20, False)
    category = s(60, False)
    shelf = s(30, False)
    copies = num(default=1)


class Loan(InSchool, Base):
    __tablename__ = "loans"
    book_id = ref("books")
    student_id = ref("students", False, help="Choose a student or a staff member")
    staff_id = ref("staff", False)
    loaned_on = day(False)
    due_on = day()
    returned_on = day(False, readonly=True)
    fine = money(default=0, readonly=True)
    fine_paid = flag()


class Driver(InSchool, Base):
    __tablename__ = "drivers"
    name = s()
    phone = s(20)
    license_no = s(40)
    license_expires_on = day(False)


class Vehicle(InSchool, Base):
    __tablename__ = "vehicles"
    __label__ = ("registration_no",)
    registration_no = s(20)
    model = s(60, False)
    capacity = num(default=40, minimum=1)
    __table_args__ = (UniqueConstraint("school_id", "registration_no"),)


class Route(InSchool, Base):
    __tablename__ = "routes"
    name = s(100)
    vehicle_id = ref("vehicles", False)
    driver_id = ref("drivers", False)
    stops = text(help="One stop per line, with the time")


class RouteStudent(InSchool, Base):
    __tablename__ = "route_students"
    route_id = ref("routes")
    student_id = ref("students")
    stop = s(100, False)
    __table_args__ = (UniqueConstraint("route_id", "student_id"),)


class VehiclePosition(InSchool, Base):
    __tablename__ = "vehicle_positions"
    vehicle_id = ref("vehicles")
    latitude = Column(Float, nullable=False)
    longitude = Column(Float, nullable=False)
    speed_kmh = Column(Float)
    recorded_at = moment()


class Hostel(InSchool, Base):
    __tablename__ = "hostels"
    name = s(100)
    kind = choice("girls", "boys", "mixed", default="mixed")
    warden_id = ref("users", False)
    address = text()


class HostelRoom(InSchool, Base):
    __tablename__ = "hostel_rooms"
    hostel_id = ref("hostels")
    name = s(40)
    beds = num(default=2, minimum=1)


class HostelAllocation(InSchool, Base):
    __tablename__ = "hostel_allocations"
    room_id = ref("hostel_rooms")
    student_id = ref("students")
    start_date = day(False)
    end_date = day(False, readonly=True)


class HostelAttendance(InSchool, Base):
    __tablename__ = "hostel_attendance"
    student_id = ref("students")
    date = day()
    status = choice("present", "absent", "late", "excused")
    note = s(200, False)
    __table_args__ = (UniqueConstraint("student_id", "date"),)


class Item(InSchool, Base):
    __tablename__ = "items"
    name = s(100)
    category = s(60, False)
    unit = s(20, False)
    location = s(100, False)
    quantity = Column(Integer, nullable=False, default=0, info={"readonly": True})
    reorder_level = num(default=0)


class StockMovement(InSchool, Base):
    __tablename__ = "stock_movements"
    item_id = ref("items")
    change = Column(Integer, nullable=False, info={"help": "Positive to add stock, negative to issue it"})
    reason = s(200)
    date = day(False)


class Asset(InSchool, Base):
    __tablename__ = "assets"
    __label__ = ("name", "tag")
    name = s(100)
    tag = s(40)
    location = s(100, False)
    assigned_to = s(100, False)
    condition = choice("good", "needs repair", "in repair", "retired", default="good")
    purchased_on = day(False)
    cost = money(False)
    __table_args__ = (UniqueConstraint("school_id", "tag"),)


class Visitor(InSchool, Base):
    __tablename__ = "visitors"
    name = s()
    phone = s(20, False)
    host = s(120, help="Who they are visiting")
    purpose = s(200)
    badge_no = s(20, False)
    arrived_at = moment(False, help="Leave empty for now")
    departed_at = moment(False, readonly=True)


# --- Communication --------------------------------------------------------------------------------
class Announcement(InSchool, Base):
    __tablename__ = "announcements"
    __label__ = ("title",)
    title = s(200)
    body = text(True)
    audience = choice(*AUDIENCES, default="everyone")
    publish_on = day(False)


class Event(InSchool, Base):
    __tablename__ = "events"
    __label__ = ("title",)
    title = s(200)
    starts_at = moment()
    ends_at = moment(False)
    location = s(120, False)
    description = text()
    audience = choice(*AUDIENCES, default="everyone")
    signup = flag(help="Students can sign up")
    places = num(False, minimum=1, help="For sign-up. Leave empty for no limit")


class Notification(InSchool, Base):
    __tablename__ = "notifications"
    __label__ = ("title",)
    title = s(200)
    body = text(True)
    channel = choice("in_app", "email", "sms", "whatsapp")
    audience = s(40)
    sent = num(default=0)
    failed = num(default=0)


class Delivery(InSchool, Base):
    __tablename__ = "deliveries"
    notification_id = ref("notifications")
    user_id = ref("users")
    status = choice("sent", "failed")
    error = s(300, False)
    read_at = moment(False)


# --- Classroom and family life --------------------------------------------------------------------
def child(target, req=True, **info):
    """A link whose rows go when the record they belong to is deleted."""
    return Column(ForeignKey(f"{target}.id", ondelete="CASCADE"), nullable=not req, index=True, info=info)


def by():
    """The account that made the record. A rule fills it in."""
    return ref("users", False, readonly=True)


class ChildClaim(InSchool, Base):
    """The child a parent named when registering. The school checks it, then activation links the two."""
    __tablename__ = "child_claims"
    user_id = Column(ForeignKey("users.id", ondelete="CASCADE"), nullable=False, unique=True)
    student_id = child("students")


class StudentLeave(InSchool, Base):
    __tablename__ = "student_leaves"
    student_id = ref("students", optional=True)
    start_date = day()
    end_date = day()
    reason = text(True)
    status = choice("pending", "approved", "rejected", default="pending", readonly=True)
    created_by_id = by()


class HealthRecord(InSchool, Base):
    __tablename__ = "health_records"
    student_id = Column(ForeignKey("students.id"), nullable=False, unique=True, info={"optional": True})
    allergies = text()
    conditions = text()
    medicines = text()
    emergency_name = s()
    emergency_phone = s(20)
    doctor = s(120, False)
    doctor_phone = s(20, False)


class BehaviorNote(InSchool, Base):
    __tablename__ = "behavior_notes"
    student_id = ref("students")
    kind = choice("praise", "concern", default="praise")
    note = text(True)
    shared = flag(True, help="Families can read it")
    created_by_id = by()


class Achievement(InSchool, Base):
    __tablename__ = "achievements"
    __label__ = ("title",)
    student_id = ref("students")
    title = s(100)
    kind = choice("attendance", "homework", "academics", "activities", "conduct", default="activities")
    reason = s(300, False)
    awarded_on = day(False)
    created_by_id = by()


class ChatMessage(InSchool, Base):
    __tablename__ = "chat_messages"
    sender_id = ref("users")
    recipient_id = ref("users")
    body = text(True)
    read_at = moment(False)


class MeetingSlot(InSchool, Base):
    __tablename__ = "meeting_slots"
    staff_id = ref("staff", readonly=True)
    date = day()
    start_time = Column(Time, nullable=False)
    end_time = Column(Time, nullable=False)
    place = s(120, False)
    student_id = ref("students", False, readonly=True)
    booked_by_id = by()
    topic = s(300, False, readonly=True)
    __table_args__ = (UniqueConstraint("staff_id", "date", "start_time"),)


class ConsentForm(InSchool, Base):
    __tablename__ = "consent_forms"
    __label__ = ("title",)
    title = s(200)
    details = text(True)
    section_id = ref("sections", False, help="Leave empty for the whole school")
    due_on = day()
    created_by_id = by()


class ConsentReply(InSchool, Base):
    __tablename__ = "consent_replies"
    form_id = child("consent_forms")
    student_id = ref("students")
    answer = choice("agreed", "declined")
    signed_name = s()
    created_by_id = by()
    __table_args__ = (UniqueConstraint("form_id", "student_id"),)


class Complaint(InSchool, Base):
    __tablename__ = "complaints"
    __label__ = ("subject",)
    kind = choice("complaint", "suggestion", default="complaint")
    subject = s(200)
    details = text(True)
    status = choice("open", "in progress", "resolved", default="open", readonly=True)
    reply = text(readonly=True)
    created_by_id = by()


class LessonPlan(InSchool, Base):
    __tablename__ = "lesson_plans"
    __label__ = ("topic",)
    topic = s(200)
    section_id = ref("sections")
    subject_id = ref("subjects")
    week_start = day(help="Any day in the week you plan to teach it")
    status = choice("planned", "in progress", "completed", default="planned")
    objectives = text()
    activities = text()
    created_by_id = by()


class Question(InSchool, Base):
    __tablename__ = "questions"
    __label__ = ("question",)
    question = text(True)
    subject_id = ref("subjects")
    kind = choice("multiple choice", "written", default="multiple choice")
    option_a = s(300, False)
    option_b = s(300, False)
    option_c = s(300, False)
    option_d = s(300, False)
    answer = choice("a", "b", "c", "d", req=False, help="The right option, for multiple choice")
    marks = num(default=1, minimum=1)
    topic = s(100, False)
    difficulty = choice("easy", "medium", "hard", default="medium")
    created_by_id = by()


class Quiz(InSchool, Base):
    __tablename__ = "quizzes"
    __label__ = ("title",)
    title = s(200)
    section_id = ref("sections")
    subject_id = ref("subjects")
    minutes = num(default=15, minimum=1, help="Time each student gets")
    opens_at = moment()
    closes_at = moment()
    status = choice("draft", "published", default="draft", readonly=True)
    created_by_id = by()


class QuizQuestion(InSchool, Base):
    __tablename__ = "quiz_questions"
    quiz_id = child("quizzes")
    question_id = ref("questions")
    position = num()
    __table_args__ = (UniqueConstraint("quiz_id", "question_id"),)


class QuizAttempt(InSchool, Base):
    __tablename__ = "quiz_attempts"
    quiz_id = ref("quizzes")
    student_id = ref("students")
    started_at = moment()
    submitted_at = moment(False)
    answers = Column(JSON, nullable=False, default=dict)
    score = num(False)
    out_of = num(False)
    __table_args__ = (UniqueConstraint("quiz_id", "student_id"),)


class PaperQuestion(InSchool, Base):
    __tablename__ = "paper_questions"
    paper_id = child("exam_papers")
    question_id = ref("questions")
    position = num()
    __table_args__ = (UniqueConstraint("paper_id", "question_id"),)


class Substitution(InSchool, Base):
    __tablename__ = "substitutions"
    slot_id = child("timetable_slots")
    date = day()
    staff_id = ref("staff")
    __table_args__ = (UniqueConstraint("slot_id", "date"),)


class ReportRemark(InSchool, Base):
    __tablename__ = "report_remarks"
    student_id = ref("students")
    exam_id = ref("exams")
    remark = text(True)
    created_by_id = by()
    __table_args__ = (UniqueConstraint("student_id", "exam_id", "created_by_id"),)


class Doubt(InSchool, Base):
    __tablename__ = "doubts"
    __label__ = ("question",)
    question = text(True)
    subject_id = ref("subjects")
    lesson_id = child("lessons", False)
    student_id = ref("students", readonly=True)
    section_id = ref("sections", readonly=True)
    status = choice("open", "answered", default="open", readonly=True)
    answer = text(readonly=True)
    answered_by_id = by()


class StudyTask(InSchool, Base):
    __tablename__ = "study_tasks"
    __label__ = ("title",)
    title = s(200)
    due_on = day()
    remind_on = day(False, help="Shown under the bell from this day. Without one, from the day before")
    notes = text()
    done = flag()
    student_id = ref("students", readonly=True)


class BookReservation(InSchool, Base):
    __tablename__ = "book_reservations"
    book_id = child("books")
    student_id = ref("students", optional=True)
    status = choice("waiting", "ready", "collected", "cancelled", default="waiting", readonly=True)


class Club(InSchool, Base):
    __tablename__ = "clubs"
    name = s()
    about = text()
    staff_id = ref("staff", False, help="Who runs it")
    meets = s(120, False, help="For example, Fridays at 3:00 PM")
    places = num(False, minimum=1, help="Leave empty for no limit")
    is_open = flag(True, help="Students can join")


class ClubMember(InSchool, Base):
    __tablename__ = "club_members"
    club_id = child("clubs")
    student_id = ref("students")
    __table_args__ = (UniqueConstraint("club_id", "student_id"),)


class EventSignup(InSchool, Base):
    __tablename__ = "event_signups"
    event_id = child("events")
    student_id = ref("students")
    __table_args__ = (UniqueConstraint("event_id", "student_id"),)


class CertificateRequest(InSchool, Base):
    __tablename__ = "certificate_requests"
    student_id = ref("students", optional=True)
    kind = choice("id card", "enrollment certificate", "transfer certificate", "character certificate")
    reason = s(300, False)
    status = choice("pending", "issued", "rejected", default="pending", readonly=True)
    certificate_id = Column(ForeignKey("certificates.id", ondelete="SET NULL"), index=True, info={"readonly": True})


# --- Security -------------------------------------------------------------------------------------
class LoginSession(Base):
    __tablename__ = "login_sessions"
    user_id = ref("users")
    level = num()
    ip = s(60, False)
    device = s(300, False)
    last_seen_at = moment()
    expires_at = moment()
    revoked_at = moment(False)


class Passkey(Base):
    """No longer used, like the totp columns and auth_levels. Kept so the table and older backups stay valid."""
    __tablename__ = "passkeys"
    user_id = ref("users")
    name = s(80)
    rp_id = s(200)
    credential_id = Column(LargeBinary, nullable=False, unique=True)
    public_key = Column(LargeBinary, nullable=False)
    sign_count = Column(Integer, nullable=False, default=0)


class OneTimeCode(Base):
    """SMS codes, reset links, and contact checks. Each works once."""
    __tablename__ = "one_time_codes"
    user_id = ref("users", False)
    purpose = s(20)
    secret = s(200)
    target = s(200, False)
    attempts = num(default=0)
    expires_at = moment()
    used_at = moment(False)


class AuditLog(Base):
    __tablename__ = "audit_logs"
    school_id = Column(ForeignKey("schools.id"), index=True)
    user_id = ref("users", False)
    username = s(60, False)
    action = s(40)
    entity = s(60, False)
    entity_id = Column(Integer)
    changes = Column(JSON)
    ip = s(60, False)
