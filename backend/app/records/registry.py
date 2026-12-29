"""Every list in the app, collected from the features."""
from .. import models as m
from ..core.resource import Resource
from ..core.scope import AUDIENCE, FAMILY, OWN_STAFF, TEACHER
from ..features.academic_years import resources as academic_years
from ..features.accounting import resources as accounting
from ..features.activities import resources as activities
from ..features.activity_log import resources as activity_log
from ..features.admissions import resources as admissions
from ..features.attendance import resources as attendance
from ..features.behavior import resources as behavior
from ..features.certificates import resources as certificates
from ..features.classes import resources as classes
from ..features.consent import resources as consent
from ..features.doubts import resources as doubts
from ..features.events import resources as events
from ..features.exams import resources as exams
from ..features.fees import resources as fees
from ..features.health import resources as health
from ..features.helpdesk import resources as helpdesk
from ..features.homework import resources as homework
from ..features.hostel import resources as hostel
from ..features.inventory import resources as inventory
from ..features.leave import resources as leave
from ..features.lesson_plans import resources as lesson_plans
from ..features.library import resources as library
from ..features.meetings import resources as meetings
from ..features.notifications import resources as notifications
from ..features.online_learning import resources as online_learning
from ..features.payments import resources as payments
from ..features.payroll import resources as payroll
from ..features.planner import resources as planner
from ..features.quizzes import resources as quizzes
from ..features.results import resources as results
from ..features.schools import resources as schools
from ..features.staff import resources as staff
from ..features.student_leave import resources as student_leave
from ..features.students import resources as students
from ..features.subjects import resources as subjects
from ..features.timetables import resources as timetables
from ..features.transport import resources as transport
from ..features.users import resources as users
from ..features.visitors import resources as visitors

_LIST: list[Resource] = [
    *schools.RESOURCES, *users.RESOURCES, *academic_years.RESOURCES, *admissions.RESOURCES, *students.RESOURCES,
    *attendance.RESOURCES, *certificates.RESOURCES, *student_leave.RESOURCES, *health.RESOURCES,
    *behavior.RESOURCES, *classes.RESOURCES, *subjects.RESOURCES, *timetables.RESOURCES, *homework.RESOURCES,
    *online_learning.RESOURCES, *exams.RESOURCES, *results.RESOURCES, *lesson_plans.RESOURCES, *quizzes.RESOURCES,
    *doubts.RESOURCES, *planner.RESOURCES, *staff.RESOURCES, *leave.RESOURCES, *payroll.RESOURCES, *fees.RESOURCES,
    *payments.RESOURCES, *accounting.RESOURCES, *library.RESOURCES, *transport.RESOURCES, *hostel.RESOURCES,
    *inventory.RESOURCES, *visitors.RESOURCES, *notifications.RESOURCES, *events.RESOURCES, *activities.RESOURCES,
    *meetings.RESOURCES, *consent.RESOURCES, *helpdesk.RESOURCES, *activity_log.RESOURCES]
RESOURCES: dict[str, Resource] = {r.key: r for r in _LIST}
MODEL_BY_TABLE = {mapper.class_.__tablename__: mapper.class_ for mapper in m.Base.registry.mappers}


def may_add(ctx, res: Resource) -> bool:
    if res.model in (m.Doubt, m.StudyTask):
        return ctx.role == "student" and ctx.can(res.module, "create")
    if res.create_needs == "view":  # students ask for these, and the office can add them
        return ctx.role == "student" or ctx.can(res.module, "create")
    return ctx.can(res.module, res.create_needs)


# Lists that a role may not read even with the module's view permission.
def visible(ctx, res: Resource) -> bool:
    if not ctx.can(res.module):
        return False
    if res.model is m.Notification:
        return ctx.can("notifications", "create")
    if ctx.role in ("student", "parent", "teacher"):
        rules = TEACHER if ctx.role == "teacher" else FAMILY
        return res.model in rules or res.model in AUDIENCE or (ctx.role == "teacher" and res.model in OWN_STAFF)
    return True
