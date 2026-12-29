"""Every group of requests the API answers."""
from .records import routes as records, transfer
from .features.accounting import routes as accounting
from .features.activities import routes as activities
from .features.admissions import routes as admissions
from .features.attendance import routes as attendance
from .features.auth import account, login, recovery, registration, verification
from .features.backup import routes as backup
from .features.behavior import routes as behavior
from .features.certificates import routes as certificates
from .features.consent import routes as consent
from .features.dashboard import routes as dashboard
from .features.doubts import routes as doubts
from .features.fees import routes as fees
from .features.files import routes as files
from .features.helpdesk import routes as helpdesk
from .features.homework import routes as homework
from .features.hostel import routes as hostel
from .features.lesson_plans import routes as lesson_plans
from .features.library import routes as library
from .features.meetings import routes as meetings
from .features.messages import routes as messages
from .features.notifications import routes as notifications
from .features.payments import routes as payments
from .features.payroll import routes as payroll
from .features.pictures import routes as pictures
from .features.planner import routes as planner
from .features.portal import routes as portal
from .features.printing import routes as printing
from .features.quizzes import questions, routes as quizzes
from .features.results import marks, report_cards, support
from .features.schools import routes as schools
from .features.students import routes as students
from .features.timetables import routes as timetables
from .features.transport import routes as transport
from .features.users import accounts, permissions, register, registrations
from .features.visitors import routes as visitors

# Checked in this order. `records` comes last because its addresses match almost anything under /r.
ROUTERS = [module.router for module in (
    login, registration, recovery, account, verification, pictures, dashboard, accounts, register, registrations,
    permissions, admissions, students, attendance, marks, report_cards, files, homework, payroll, fees, payments,
    accounting, schools, library, visitors, hostel, transport, notifications, portal, printing, backup, messages,
    meetings, consent, helpdesk, doubts, questions, quizzes, lesson_plans, support, timetables, activities,
    behavior, certificates, planner, transfer, records)]
