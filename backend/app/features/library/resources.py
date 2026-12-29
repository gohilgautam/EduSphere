"""Books, loans and reservations: lists and rules."""
from fastapi import HTTPException
from sqlalchemy import func, select

from ... import models as m
from ...core.notices import tell
from ...core.resource import Resource as R, bad
from ...core.rules import _pupil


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
        R = m.BookReservation
        kept = ctx.db.scalars(select(R).where(R.book_id == book.id, R.status.in_(("ready", "waiting")))).all()
        mine = next((r for r in kept if row.student_id and r.student_id == row.student_id), None)
        if out >= book.copies:
            raise HTTPException(409, "Every copy of this book is on loan.")
        if out + sum(r.status == "ready" for r in kept if r is not mine) >= book.copies:
            raise HTTPException(409, "The copies on the shelf are kept for students who reserved them.")
        if mine:
            mine.status = "collected"


def _reservation(ctx, row, changed):
    if ctx.role != "student" and not ctx.can("library", "edit"):
        raise HTTPException(403, "Your role doesn't have permission to do this.")
    _pupil(ctx, row, changed)
    R, book = m.BookReservation, ctx.db.scalar(select(m.Book).where(m.Book.id == row.book_id).with_for_update())
    if ctx.db.scalar(select(R.id).where(R.book_id == book.id, R.student_id == row.student_id,
                                        R.status.in_(("waiting", "ready")))):
        raise HTTPException(409, "This book is already reserved for this student.")
    if ctx.db.scalar(select(m.Loan.id).where(m.Loan.book_id == book.id, m.Loan.student_id == row.student_id,
                                             m.Loan.returned_on.is_(None)).limit(1)):
        raise HTTPException(409, "This student already has the book.")
    if copies_free(ctx.db, book) > 0:
        raise HTTPException(409, "A copy is on the shelf, so there is no need to reserve it.")


def copies_free(db, book) -> int:
    """Copies that are neither on loan nor kept for someone."""
    R, L = m.BookReservation, m.Loan
    out = db.scalar(select(func.count()).where(L.book_id == book.id, L.returned_on.is_(None)))
    return book.copies - out - db.scalar(select(func.count()).where(R.book_id == book.id, R.status == "ready"))


def offer_copies(db, book):
    """Give free copies to the people who have waited longest."""
    R = m.BookReservation
    free = copies_free(db, book)
    for r in db.scalars(select(R).where(R.book_id == book.id, R.status == "waiting").order_by(R.id)
                        .limit(max(free, 0))).all():
        r.status = "ready"
        tell(db, r.school_id, [db.get(m.Student, r.student_id).user_id], f"Your book is ready: {book.title}",
             "Collect it from the library.")


RESOURCES = [
    R("loans", m.Loan, "library", "Loans", before=(_loan,)),
    R("books", m.Book, "library", "Books", search=("title", "author", "isbn"), order="title"),
    R("book_reservations", m.BookReservation, "library", "Reservations", "c", before=(_reservation,),
      create_needs="view"),
]
