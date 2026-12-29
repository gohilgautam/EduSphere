"""The 56 modules and each role's default permissions."""
from dataclasses import dataclass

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
