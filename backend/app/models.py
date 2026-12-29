"""Every table, from every feature. They live in the `campusly` Postgres schema.

The rest of the code reads them from here: `from app import models as m`, then `m.Student`.
"""
# flake8: noqa: F401
from .core.tables import GENDERS, ROLES, SCHEMA, Base, now
from .features.academic_years.models import AcademicYear, Term
from .features.accounting.models import LedgerEntry
from .features.activities.models import Club, ClubMember
from .features.activity_log.models import AuditLog
from .features.admissions.models import Application
from .features.attendance.models import StaffAttendance, StudentAttendance
from .features.auth.models import LoginSession, OneTimeCode, Passkey
from .features.behavior.models import Achievement, BehaviorNote
from .features.certificates.models import Certificate, CertificateRequest
from .features.classes.models import SchoolClass, Section
from .features.consent.models import ConsentForm, ConsentReply
from .features.doubts.models import Doubt
from .features.events.models import Announcement, Event, EventSignup
from .features.exams.models import Exam, ExamPaper, GradeBand
from .features.fees.models import FeeStructure, Invoice
from .features.files.models import StoredFile
from .features.health.models import HealthRecord
from .features.helpdesk.models import Complaint
from .features.homework.models import Assignment, Submission
from .features.hostel.models import Hostel, HostelAllocation, HostelAttendance, HostelRoom
from .features.inventory.models import Asset, Item, StockMovement
from .features.leave.models import LeaveBalance, LeaveRequest
from .features.lesson_plans.models import LessonPlan
from .features.library.models import Book, BookReservation, Loan
from .features.meetings.models import MeetingSlot
from .features.messages.models import ChatMessage
from .features.notifications.models import Delivery, Notification
from .features.online_learning.models import Lesson
from .features.payments.models import Payment
from .features.payroll.models import Payslip, SalaryStructure
from .features.pictures.models import Picture
from .features.planner.models import StudyTask
from .features.quizzes.models import PaperQuestion, Question, Quiz, QuizAttempt, QuizQuestion
from .features.results.models import Mark, ReportRemark
from .features.schools.models import Branch, School
from .features.staff.models import Staff
from .features.student_leave.models import StudentLeave
from .features.students.models import Guardian, Student, StudentMovement
from .features.subjects.models import Subject, TeachingAssignment
from .features.timetables.models import Room, Substitution, TimetableSlot
from .features.transport.models import Driver, Route, RouteStudent, Vehicle, VehiclePosition
from .features.users.models import ChildClaim, RolePermission, User
from .features.visitors.models import Visitor
