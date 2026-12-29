"""Which records each role can reach."""
from sqlalchemy import and_, exists, false, or_, select, union

from .. import models as m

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
