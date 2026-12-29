"""Books, loans and reservations."""
from ...core.tables import Base, InSchool, child, choice, day, flag, money, num, ref, s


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


class BookReservation(InSchool, Base):
    __tablename__ = "book_reservations"
    book_id = child("books")
    student_id = ref("students", optional=True)
    status = choice("waiting", "ready", "collected", "cancelled", default="waiting", readonly=True)
