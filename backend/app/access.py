"""The 56 modules, each role's default permissions, and which records each role can reach."""
from dataclasses import dataclass

from sqlalchemy import and_, exists, false, or_, select, union

from . import models as m

# One letter per action, stored in role_permissions.actions
ACTIONS = {"v": "view", "c": "create", "e": "edit", "d": "delete", "a": "approve", "r": "reject", "p": "print",
           "x": "export", "i": "import", "m": "manage permissions"}
LETTER = {name: letter for letter, name in ACTIONS.items()}
ALL = "".join(ACTIONS)


@dataclass(frozen=True)
class Module:
    no: int
    key: str
    title: str
    area: str
    about: str


_AREAS = {
    "Administration": [
        ("dashboard", "Admin dashboard", "Review attendance, fee balances and pending tasks."),
        ("school_profile", "School profile", "Maintain school details, contacts and branding."),
        ("users", "Users and roles", "Create accounts and assign roles by school."),
        ("academic_years", "Academic years and terms", "Set term dates and select the active school year."),
        ("branches", "Branch management", "Manage campuses and compare branch reports.")],
    "Student management": [
        ("admissions", "Admissions and registration", "Review applications and enroll students."),
        ("students", "Student profiles", "Update contact details and guardian relationships."),
        ("student_attendance", "Student attendance", "Mark absences, late arrivals and attendance."),
        ("promotion", "Promotion and transfer", "Move students while preserving their records."),
        ("certificates", "ID cards and certificates", "Issue student IDs and enrollment certificates."),
        ("student_leave", "Student leave", "Ask for days off and approve them."),
        ("health", "Health records", "Keep allergies, medicines and emergency contacts at hand."),
        ("behavior", "Behavior and badges", "Record praise and concerns and award badges.")],
    "Academic management": [
        ("classes", "Classes and sections", "Group students and assign class teachers."),
        ("subjects", "Subjects", "Assign subjects and teachers to each class."),
        ("timetables", "Timetables", "Schedule lessons and check for room conflicts."),
        ("homework", "Homework and assignments", "Set deadlines, collect work and give feedback."),
        ("online_learning", "Online learning", "Share lessons, study materials and class links."),
        ("examinations", "Examinations", "Set exam dates and record marks by subject."),
        ("results", "Results and report cards", "Calculate grades and publish approved results."),
        ("lesson_plans", "Lesson planner", "Plan each week and follow syllabus progress."),
        ("quizzes", "Quizzes and question bank", "Save questions, build papers and run quizzes that mark themselves."),
        ("doubts", "Questions to teachers", "Students ask about a lesson and teachers answer."),
        ("planner", "Study planner", "See homework, exams and personal tasks in one place.")],
    "Staff management": [
        ("staff", "Staff profiles", "Maintain staff details, positions and assignments."),
        ("staff_attendance", "Staff attendance", "Record workdays, absences and late arrivals."),
        ("leave", "Leave management", "Request leave, review balances and track approvals."),
        ("payroll", "Payroll and salaries", "Calculate pay and deductions and issue payslips.")],
    "Finance management": [
        ("fees", "Fees", "Set fee schedules, apply discounts and track dues."),
        ("payments", "Online payments", "Accept payments and issue electronic receipts."),
        ("ledger", "Income and expenses", "Record revenue, purchases and operating costs."),
        ("accounting", "Accounting and reports", "Reconcile transactions and prepare statements.")],
    "School operations": [
        ("library", "Library", "Manage loans, returns, overdue books and fines."),
        ("transport", "Transport and GPS tracking", "Assign routes and drivers and track school buses."),
        ("hostel", "Hostel", "Allocate rooms and record resident attendance."),
        ("inventory", "Inventory and assets", "Track stock, equipment and assigned locations."),
        ("visitors", "Visitor management", "Log visitors, hosts and arrival and departure times."),
        ("activities", "Clubs and activities", "Join clubs and sign up for events.")],
    "Communication and portals": [
        ("parent_portal", "Parent portal", "Check linked children's results, absences and fees."),
        ("student_portal", "Student portal", "View personal schedules, assignments and grades."),
        ("teacher_portal", "Teacher portal", "Manage assigned classes, attendance and marks."),
        ("notifications", "Notifications", "Send alerts by SMS, email or WhatsApp."),
        ("events", "Events and announcements", "Publish notices and update the school calendar."),
        ("messages", "Messages", "Private messages between teachers and families."),
        ("meetings", "Parent-teacher meetings", "Offer meeting times and book them."),
        ("consent", "Consent forms", "Ask parents to approve trips and activities."),
        ("helpdesk", "Complaints and suggestions", "Raise a concern and follow what happens.")],
    "Authentication and security": [
        ("login", "Login and logout", "Sign in and end the current session securely."),
        ("registration", "Registration and activation", "Activate an account after checking identity and role."),
        ("rbac", "Role-based access control", "Limit each action to the user's assigned records."),
        ("password_recovery", "Password recovery", "Reset a password with a single-use link that expires."),
        ("verification", "Email and mobile verification", "Confirm an address or number with a one-time code."),
        ("sessions", "Sessions and devices", "Review signed-in devices and end unfamiliar sessions."),
        ("logs", "Login and activity logs", "Check who signed in, changed a record or granted access."),
        ("login_protection", "Failed login protection", "Review and unlock accounts locked by failed attempts."),
        ("backup", "Backup and recovery", "Create encrypted backups and test that they restore.")],
}
MODULES: dict[str, Module] = {}
for _area, _items in _AREAS.items():
    for _key, _title, _about in _items:
        MODULES[_key] = Module(len(MODULES) + 1, _key, _title, _area, _about)

# Everyone manages these for their own account, so they need no permission.
PERSONAL = {"login", "password_recovery", "verification", "sessions"}
PORTALS = {"parent_portal": "parent", "student_portal": "student", "teacher_portal": "teacher"}
# Backups contain every school, so no school role can be granted them.
PLATFORM_ONLY = {"backup"}
# Private to the people in them, so administrators don't get them by default.
PRIVATE = {"messages", "planner"}

_ACADEMIC = ("classes", "subjects", "timetables", "homework", "online_learning")
_STAFF_SELF = {"leave": "vc", "payroll": "v", "staff_attendance": "v", "events": "v", "notifications": "v"}

DEFAULTS: dict[str, dict[str, str]] = {
    "super_admin": {"school_profile": ALL, "users": ALL, "branches": ALL, "registration": ALL, "rbac": ALL,
                    "logs": "vx", "login_protection": "ve", "backup": ALL, "academic_years": "v",
                    "dashboard": "v"},
    "school_admin": {k: ALL for k in MODULES if k not in PORTALS and k not in PERSONAL and k not in PLATFORM_ONLY
                     and k not in PRIVATE},
    "principal": {**{k: "vpx" for k in _ACADEMIC}, **_STAFF_SELF, "dashboard": "v", "academic_years": "v",
                  "branches": "v", "staff": "vpx", "staff_attendance": "vpx", "leave": "vcar", "admissions": "var",
                  "students": "vpx", "student_attendance": "vpx", "promotion": "v", "certificates": "vp",
                  "examinations": "varpx", "results": "varpx", "events": "vced", "notifications": "vc",
                  "student_leave": "varpx", "health": "v", "behavior": "vcedpx", "lesson_plans": "vpx", "quizzes": "v",
                  "users": "vc",
                  "doubts": "v", "activities": "vced", "meetings": "vced", "consent": "vcedx", "helpdesk": "vex"},
    "vice_principal": {**{k: "vcepx" for k in _ACADEMIC}, **_STAFF_SELF, "dashboard": "v", "academic_years": "v",
                       "staff": "v", "students": "vpx", "student_attendance": "vcepx", "promotion": "v",
                       "examinations": "vcepx", "results": "vcepx", "events": "vce", "notifications": "vc",
                       "student_leave": "varpx", "health": "v", "behavior": "vcedpx", "lesson_plans": "vcepx",
                       "quizzes": "vced", "doubts": "v", "activities": "vced", "meetings": "vced",
                       "consent": "vcedx", "helpdesk": "ve"},
    "accountant": {**_STAFF_SELF, "dashboard": "v", "students": "v", "classes": "v", "staff": "v", "leave": "vc",
                   "fees": "vcedpxi", "payments": "vcepx", "ledger": "vcedpxi", "accounting": "vepx",
                   "payroll": "vcepx"},
    "teacher": {**_STAFF_SELF, "teacher_portal": "v", "students": "v", "classes": "v", "subjects": "v",
                "timetables": "v", "student_attendance": "vce", "homework": "vced", "online_learning": "vced",
                "examinations": "v", "results": "vcep", "student_leave": "var", "health": "v", "behavior": "vced",
                "lesson_plans": "vced", "quizzes": "vced", "doubts": "ve", "activities": "v", "messages": "vc",
                "meetings": "vced", "consent": "vced"},
    "receptionist": {**_STAFF_SELF, "admissions": "vcepx", "students": "v", "classes": "v", "visitors": "vcepx"},
    "librarian": {**_STAFF_SELF, "library": "vcedpxi", "students": "v", "staff": "v"},
    "transport_manager": {**_STAFF_SELF, "transport": "vcedpxi", "students": "v"},
    "hostel_warden": {**_STAFF_SELF, "hostel": "vcepx", "students": "v"},
    "parent": {"parent_portal": "v", "student_attendance": "v", "results": "vp", "fees": "v", "payments": "vcp",
               "timetables": "v", "homework": "v", "examinations": "v", "transport": "v", "events": "v",
               "notifications": "v", "student_leave": "vcd", "health": "vce", "behavior": "v", "messages": "vc",
               "meetings": "vc", "consent": "vc", "helpdesk": "vc"},
    "student": {"student_portal": "v", "student_attendance": "v", "results": "vp", "timetables": "v",
                "homework": "v", "online_learning": "v", "examinations": "v", "library": "v", "events": "v",
                "notifications": "v", "student_leave": "v", "behavior": "v", "certificates": "v", "quizzes": "v",
                "doubts": "vc", "planner": "vced", "activities": "vc", "messages": "vc"},
}

# --- Record scope ---------------------------------------------------------------------------------
# Queries for the people and classes linked to the signed-in user.
def my_students(ctx):
    if ctx.role == "student":
        return select(m.Student.id).where(m.Student.user_id == ctx.user.id)
    return select(m.Guardian.student_id).where(m.Guardian.user_id == ctx.user.id)


def my_student_sections(ctx):
    return select(m.Student.section_id).where(m.Student.id.in_(my_students(ctx)), m.Student.section_id.is_not(None))


def my_staff(ctx):
    return select(m.Staff.id).where(m.Staff.user_id == ctx.user.id)


def taught_sections(ctx):
    return union(
        select(m.TeachingAssignment.section_id).where(m.TeachingAssignment.staff_id.in_(my_staff(ctx))),
        select(m.Section.id).where(m.Section.class_teacher_id.in_(my_staff(ctx))))


def class_sections(ctx):
    """Sections where this person is the class teacher."""
    return select(m.Section.id).where(m.Section.class_teacher_id.in_(my_staff(ctx)))


def children_teachers(ctx):
    """Staff who teach the signed-in user's children."""
    sections = my_student_sections(ctx)
    return union(
        select(m.TeachingAssignment.staff_id).where(m.TeachingAssignment.section_id.in_(sections)),
        select(m.Section.class_teacher_id).where(m.Section.id.in_(sections), m.Section.class_teacher_id.is_not(None)))


def taught_students(ctx):
    return select(m.Student.id).where(m.Student.section_id.in_(taught_sections(ctx)))


def teaches(ctx, model):
    """The row's section and subject are assigned to this teacher."""
    ta = m.TeachingAssignment
    return exists().where(ta.section_id == model.section_id, ta.subject_id == model.subject_id,
                          ta.staff_id.in_(my_staff(ctx)))


def my_hostels(ctx):
    return select(m.Hostel.id).where(m.Hostel.warden_id == ctx.user.id)


def my_hostel_rooms(ctx):
    return select(m.HostelRoom.id).where(m.HostelRoom.hostel_id.in_(my_hostels(ctx)))


def my_residents(ctx):
    a = m.HostelAllocation
    return select(a.student_id).where(a.room_id.in_(my_hostel_rooms(ctx)), a.end_date.is_(None))


def _audience(*names):
    return lambda ctx, M: M.audience.in_(("everyone", *names))


def _published(ctx):
    return select(m.ExamPaper.id).where(m.ExamPaper.status == "published")


def _homework(ctx):
    return select(m.Assignment.id).where(teaches(ctx, m.Assignment))


def _by_student(ctx, M):
    return M.student_id.in_(my_students(ctx))


def _by_section(ctx, M):
    return M.section_id.in_(my_student_sections(ctx))


def _taught(ctx, M):
    return M.student_id.in_(taught_students(ctx))


def _mine(ctx, M):
    return M.created_by_id == ctx.user.id


# Families and teachers reach only what is listed here. Anything missing is hidden.
FAMILY = {
    m.Student: lambda ctx, M: M.id.in_(my_students(ctx)),
    m.StudentAttendance: _by_student, m.Invoice: _by_student, m.Payment: _by_student, m.Loan: _by_student,
    m.Certificate: _by_student, m.Submission: _by_student, m.RouteStudent: _by_student,
    m.TimetableSlot: _by_section, m.Assignment: _by_section, m.Lesson: _by_section, m.ExamPaper: _by_section,
    m.Mark: lambda ctx, M: and_(M.student_id.in_(my_students(ctx)), M.paper_id.in_(_published(ctx))),
    m.Route: lambda ctx, M: M.id.in_(select(m.RouteStudent.route_id).where(_by_student(ctx, m.RouteStudent))),
    m.VehiclePosition: lambda ctx, M: M.vehicle_id.in_(
        select(m.Route.vehicle_id).where(FAMILY[m.Route](ctx, m.Route), m.Route.vehicle_id.is_not(None))),
    m.Exam: lambda ctx, M: M.id.in_(select(m.ExamPaper.exam_id).where(_by_section(ctx, m.ExamPaper))),
    m.GradeBand: None, m.Book: None, m.Club: None,
    m.StudentLeave: _by_student, m.HealthRecord: _by_student, m.Achievement: _by_student, m.ConsentReply: _by_student,
    m.Doubt: _by_student, m.StudyTask: _by_student, m.BookReservation: _by_student, m.ClubMember: _by_student,
    m.EventSignup: _by_student, m.CertificateRequest: _by_student, m.Complaint: _mine,
    m.BehaviorNote: lambda ctx, M: and_(_by_student(ctx, M), M.shared),
    m.Quiz: lambda ctx, M: and_(_by_section(ctx, M), M.status == "published"),
    m.ConsentForm: lambda ctx, M: or_(M.section_id.is_(None), _by_section(ctx, M)),
    m.MeetingSlot: lambda ctx, M: or_(_by_student(ctx, M), and_(
        M.student_id.is_(None), M.date >= ctx.today, M.staff_id.in_(children_teachers(ctx)))),
}
TEACHER = {
    m.Student: lambda ctx, M: M.section_id.in_(taught_sections(ctx)),
    m.Guardian: lambda ctx, M: M.student_id.in_(taught_students(ctx)),
    m.StudentAttendance: lambda ctx, M: M.student_id.in_(taught_students(ctx)),
    m.Section: lambda ctx, M: M.id.in_(taught_sections(ctx)),
    m.TeachingAssignment: lambda ctx, M: M.section_id.in_(taught_sections(ctx)),
    m.TimetableSlot: lambda ctx, M: or_(M.section_id.in_(taught_sections(ctx)), M.staff_id.in_(my_staff(ctx))),
    m.Assignment: teaches, m.Lesson: teaches, m.ExamPaper: teaches,
    m.Submission: lambda ctx, M: M.assignment_id.in_(_homework(ctx)),
    m.Mark: lambda ctx, M: M.paper_id.in_(select(m.ExamPaper.id).where(teaches(ctx, m.ExamPaper))),
    m.SchoolClass: None, m.Subject: None, m.Room: None, m.Exam: None, m.GradeBand: None, m.Term: None,
    m.Club: None, m.LessonPlan: teaches, m.Quiz: teaches, m.Doubt: teaches,
    m.HealthRecord: _taught, m.BehaviorNote: _taught, m.Achievement: _taught, m.ReportRemark: _taught,
    m.ConsentReply: _taught, m.EventSignup: _taught,
    m.StudentLeave: lambda ctx, M: M.student_id.in_(
        select(m.Student.id).where(m.Student.section_id.in_(class_sections(ctx)))),
    m.ClubMember: lambda ctx, M: or_(_taught(ctx, M), M.club_id.in_(
        select(m.Club.id).where(m.Club.staff_id.in_(my_staff(ctx))))),
    m.ConsentForm: lambda ctx, M: or_(M.section_id.is_(None), M.section_id.in_(taught_sections(ctx))),
    m.MeetingSlot: lambda ctx, M: M.staff_id.in_(my_staff(ctx)),
    m.Substitution: lambda ctx, M: M.staff_id.in_(my_staff(ctx)),
    m.Question: lambda ctx, M: M.subject_id.in_(
        select(m.TeachingAssignment.subject_id).where(m.TeachingAssignment.staff_id.in_(my_staff(ctx)))),
}
WARDEN = {
    m.Hostel: lambda ctx, M: M.id.in_(my_hostels(ctx)),
    m.HostelRoom: lambda ctx, M: M.hostel_id.in_(my_hostels(ctx)),
    m.HostelAllocation: lambda ctx, M: M.room_id.in_(my_hostel_rooms(ctx)),
    m.HostelAttendance: lambda ctx, M: M.student_id.in_(my_residents(ctx)),
}
# Staff see their own rows here unless they manage the module.
OWN_STAFF = {m.StaffAttendance: "staff_attendance", m.LeaveRequest: "leave", m.LeaveBalance: "leave",
             m.Payslip: "payroll", m.SalaryStructure: "payroll"}
AUDIENCE = {m.Announcement, m.Event}


def scoped(ctx, model, stmt=None):
    """Limit a query on `model` to the rows this user may see."""
    stmt = select(model) if stmt is None else stmt
    if model is m.School:
        return stmt if ctx.school_id is None else stmt.where(m.School.id == ctx.school_id)
    if ctx.school_id is not None:
        stmt = stmt.where(model.school_id == ctx.school_id)
    elif ctx.role != "super_admin":
        return stmt.where(false())

    if model in AUDIENCE:
        if ctx.can("events", "edit"):
            return stmt
        names = {"student": ("students",), "parent": ("parents",), "teacher": ("staff", "teachers")}
        stmt = stmt.where(_audience(*names.get(ctx.role, ("staff",)))(ctx, model))
        if model is m.Announcement:
            stmt = stmt.where(or_(model.publish_on.is_(None), model.publish_on <= ctx.today))
        return stmt
    if model in OWN_STAFF:
        module = OWN_STAFF[model]
        manages = ctx.role not in ("student", "parent") and any(
            ctx.can(module, a) for a in ("edit", "approve", "export"))
        return stmt if manages else stmt.where(model.staff_id.in_(my_staff(ctx)))

    rules = {"student": FAMILY, "parent": FAMILY, "teacher": TEACHER}.get(ctx.role)
    if rules is not None:
        if model not in rules:
            return stmt.where(false())
        rule = rules[model]
        return stmt if rule is None else stmt.where(rule(ctx, model))
    if ctx.role == "hostel_warden" and model in WARDEN:
        return stmt.where(WARDEN[model](ctx, model))
    return stmt
