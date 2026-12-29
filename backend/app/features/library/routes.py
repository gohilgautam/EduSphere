"""Returning books and cancelling reservations."""
from fastapi import APIRouter, HTTPException
from sqlalchemy import select

from ... import models as m
from ...core.guards import User
from ...core.security import Ctx
from ...records.fields import with_labels
from .resources import offer_copies

router = APIRouter()


@router.post("/loans/{loan_id}/return", tags=["library"])
def return_book(loan_id: int, ctx: Ctx = User):
    ctx.need("library", "edit")
    loan = ctx.get(m.Loan, loan_id, lock=True)
    if loan.returned_on:
        raise HTTPException(409, "This book has already been returned.")
    late = max((ctx.today - loan.due_on).days, 0)
    loan.returned_on, loan.fine = ctx.today, late * ctx.db.get(m.School, loan.school_id).library_fine_per_day
    ctx.db.flush()
    offer_copies(ctx.db, ctx.db.scalar(select(m.Book).where(m.Book.id == loan.book_id).with_for_update()))
    ctx.log("return book", "loans", loan.id, {"days_late": late})
    ctx.db.commit()
    return {"days_late": late, "fine": float(loan.fine)}


@router.post("/reservations/{reservation_id}/cancel", tags=["library"])
def cancel_reservation(reservation_id: int, ctx: Ctx = User):
    if ctx.role != "student":
        ctx.need("library", "edit")
    ctx.need("library")
    book_id = ctx.get(m.BookReservation, reservation_id).book_id
    book = ctx.db.scalar(select(m.Book).where(m.Book.id == book_id).with_for_update())
    row = ctx.get(m.BookReservation, reservation_id, lock=True)
    if row.status not in ("waiting", "ready"):
        raise HTTPException(409, f"This reservation is already {row.status}.")
    row.status = "cancelled"
    ctx.db.flush()
    offer_copies(ctx.db, book)
    ctx.db.commit()
    return with_labels(ctx.db, [row])[0]
