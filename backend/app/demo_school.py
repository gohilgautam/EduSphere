"""A separate demo school with sample records."""
import secrets
import sys
from datetime import date, time, timedelta
from decimal import Decimal

from sqlalchemy import select

from . import models as m
from .core.db import SessionLocal
from .core.security import hash_password


def demo(args):
    """Fill a separate demo school with sample records and one account per role."""
    with SessionLocal() as db:
        if db.scalar(select(m.School.id).where(m.School.code == "DEMO")):
            sys.exit("The demo school already exists.")
        password = args.password or secrets.token_urlsafe(9)
        password_hash = hash_password(password)
        today = date.today()
        school = m.School(name="Riverside Demo School", code="DEMO", motto="Learn, grow, belong",
                          address="12 River Road", phone="+910000000000", email="office@example.com", auth_levels={})
        db.add(school)
        db.flush()

        def add(model, /, **kw):
            row = model(school_id=school.id, **kw)
            db.add(row)
            db.flush()
            return row

        main = add(m.Branch, name="Main campus", code="MAIN", is_main=True)
        north = add(m.Branch, name="North campus", code="NORTH")
        users = {}
        names = {"school_admin": "Anita Desai", "principal": "Rohan Mehta", "vice_principal": "Leela Iyer",
                 "accountant": "Vikram Shah", "teacher": "Priya Nair", "receptionist": "Sara Khan",
                 "librarian": "Dev Patel", "transport_manager": "Arjun Rao", "hostel_warden": "Meera Joshi",
                 "parent": "Kavita Sharma", "student": "Aarav Sharma"}
        for role, name in names.items():
            users[role] = add(m.User, username=f"demo.{role.replace('_', '')}", full_name=name, role=role,
                              status="active", password_hash=password_hash)
        staff = {}
        for i, role in enumerate(r for r in names if r not in ("parent", "student")):
            staff[role] = add(m.Staff, employee_no=f"E{i + 1:03}", full_name=names[role], branch_id=main.id,
                              position=role.replace("_", " ").capitalize(), user_id=users[role].id,
                              joined_on=today - timedelta(days=900), status="active")
            add(m.SalaryStructure, staff_id=staff[role].id, basic=Decimal(30000 + 4000 * i), allowances=Decimal(6000),
                deductions=Decimal(1800))
            add(m.LeaveBalance, staff_id=staff[role].id, year=today.year, kind="casual", days=12)
        year = add(m.AcademicYear, name=f"{today.year}-{today.year % 100 + 1}", start_date=today - timedelta(days=180),
                   end_date=today + timedelta(days=185), is_active=True)
        term = add(m.Term, academic_year_id=year.id, name="Term 2", start_date=today - timedelta(days=60),
                   end_date=today + timedelta(days=60))
        subjects = [add(m.Subject, name=n, code=c) for n, c in (("Mathematics", "MAT"), ("English", "ENG"),
                                                                ("Science", "SCI"))]
        room = add(m.Room, name="Room 101", capacity=40, branch_id=main.id)
        first = ["Aarav Sharma", "Diya Sharma", "Kabir Singh", "Isha Verma", "Rehan Ali", "Tara Bose", "Neel Kapoor",
                 "Zoya Sheikh", "Om Kulkarni", "Riya Das", "Yash Gupta", "Mira Pillai"]
        students = []
        for g, branch in ((5, main), (6, north)):
            cls = add(m.SchoolClass, name=f"Grade {g}", level=g, branch_id=branch.id)
            sec = add(m.Section, class_id=cls.id, name=f"Grade {g} A", capacity=30,
                      class_teacher_id=staff["teacher"].id if g == 5 else None)
            fee = add(m.FeeStructure, name="Term 2 tuition", class_id=cls.id, amount=Decimal(12000),
                      due_date=today - timedelta(days=5) if g == 5 else today + timedelta(days=20))
            for i in range(6):
                n = len(students)
                st = add(m.Student, admission_no=f"S{n + 1:04}", full_name=first[n], section_id=sec.id,
                         branch_id=branch.id, gender=("male", "female")[n % 2], status="active",
                         date_of_birth=date(today.year - g - 5, i + 1, 10), admitted_on=today - timedelta(days=400),
                         user_id=users["student"].id if n == 0 else None)
                students.append(st)
                add(m.Invoice, student_id=st.id, fee_structure_id=fee.id, title=fee.name, amount=fee.amount,
                    due_date=fee.due_date, discount=0, paid=0, status="unpaid")
                for back in range(1, 11):
                    d = today - timedelta(days=back)
                    if d.weekday() < 6:
                        add(m.StudentAttendance, student_id=st.id, date=d,
                            status="absent" if (n + back) % 9 == 0 else "late" if (n + back) % 7 == 0 else "present")
            if g == 5:
                exam = add(m.Exam, name="Mid-term exam", term_id=term.id, start_date=today - timedelta(days=20),
                           end_date=today - timedelta(days=15))
                for j, sub in enumerate(subjects):
                    add(m.TeachingAssignment, section_id=sec.id, subject_id=sub.id, staff_id=staff["teacher"].id)
                    paper = add(m.ExamPaper, exam_id=exam.id, section_id=sec.id, subject_id=sub.id,
                                date=exam.start_date + timedelta(days=j), max_marks=100, pass_marks=35,
                                title=f"{exam.name} · {sub.name} · {sec.name}", status="published" if j < 2 else "draft")
                    if j < 2:
                        for k, st in enumerate(students):
                            add(m.Mark, paper_id=paper.id, student_id=st.id, marks=Decimal(58 + (k * 11 + j * 7) % 40))
                    for wd in ("Monday", "Tuesday", "Wednesday", "Thursday", "Friday", "Saturday"):
                        add(m.TimetableSlot, section_id=sec.id, subject_id=sub.id, staff_id=staff["teacher"].id,
                            room_id=room.id, weekday=wd, start_time=time(9 + j), end_time=time(9 + j, 45))
                add(m.Assignment, title="Fractions worksheet", section_id=sec.id, subject_id=subjects[0].id,
                    due_at=m.now() + timedelta(days=4), max_marks=20, instructions="Answer all ten questions.")
        for st in students[:2]:
            add(m.Guardian, student_id=st.id, name="Kavita Sharma", relationship="mother", user_id=users["parent"].id)
        add(m.Application, applicant_name="Ananya Roy", guardian_name="Sunil Roy", guardian_phone="+910000000001",
            status="pending")
        add(m.LeaveRequest, staff_id=staff["teacher"].id, kind="casual", start_date=today + timedelta(days=7),
            end_date=today + timedelta(days=8), reason="Family event", status="pending")
        book = add(m.Book, title="The Jungle Book", author="Rudyard Kipling", copies=2)
        add(m.Loan, book_id=book.id, student_id=students[0].id, loaned_on=today - timedelta(days=20),
            due_on=today - timedelta(days=6), fine=0)
        bus = add(m.Vehicle, registration_no="KA01AB1234", model="School bus", capacity=40)
        driver = add(m.Driver, name="Ramesh Kumar", phone="+910000000002", license_no="KA0120200001")
        route = add(m.Route, name="Lake View route", vehicle_id=bus.id, driver_id=driver.id, stops="Lake View 7:40")
        add(m.RouteStudent, route_id=route.id, student_id=students[0].id, stop="Lake View")
        hostel = add(m.Hostel, name="Ganga House", kind="mixed", warden_id=users["hostel_warden"].id)
        hroom = add(m.HostelRoom, hostel_id=hostel.id, name="G-1", beds=2)
        add(m.HostelAllocation, room_id=hroom.id, student_id=students[2].id, start_date=today - timedelta(days=90))
        add(m.Item, name="Whiteboard markers", unit="box", quantity=3, reorder_level=5, location="Store room")
        add(m.LedgerEntry, kind="expense", category="Utilities", description="Electricity", amount=Decimal(8400),
            date=today)
        add(m.Announcement, title="Sports day on Friday", body="Students should come in sports uniform.",
            audience="everyone")
        db.commit()
    print(f"Demo school ready (code DEMO). Every account uses the password: {password}\n")
    for u in users.values():
        print(f"  {u.username}")
