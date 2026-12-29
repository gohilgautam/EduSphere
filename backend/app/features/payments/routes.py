"""Recording payments at the office and online."""
import hashlib
import hmac
from decimal import Decimal
from typing import Literal

import httpx
from fastapi import APIRouter, HTTPException
from pydantic import BaseModel, Field

from ... import models as m
from ...core.config import get_settings
from ...core.guards import User
from ...core.security import Ctx
from ..fees.resources import settle

router = APIRouter()


class PayIn(BaseModel):
    amount: Decimal = Field(gt=0, max_digits=12, decimal_places=2)
    method: Literal["cash", "cheque", "bank transfer", "upi", "card"]
    reference: str | None = Field(None, max_length=100)


def _receive(ctx, inv, payment):
    ctx.db.flush()
    payment.status, payment.paid_at = "received", m.now()
    payment.receipt_no = f"{ctx.db.get(m.School, inv.school_id).code}-R{payment.id:06d}"
    inv.paid += payment.amount


@router.post("/invoices/{invoice_id}/pay", status_code=201, tags=["fees"])
def record_payment(invoice_id: int, body: PayIn, ctx: Ctx = User):
    if ctx.role in ("student", "parent"):
        raise HTTPException(403, "The school office records these payments.")
    ctx.need("payments", "create")
    inv = ctx.get(m.Invoice, invoice_id, lock=True)
    due = inv.amount - inv.discount - inv.paid
    if body.amount > due:
        raise HTTPException(422, f"Only {due} is due on this invoice.")
    p = m.Payment(school_id=inv.school_id, invoice_id=inv.id, student_id=inv.student_id, amount=body.amount,
                  method=body.method, reference=body.reference)
    ctx.db.add(p)
    _receive(ctx, inv, p)
    settle(inv)
    ctx.log("payment", "payments", p.id, {"amount": str(p.amount), "method": p.method})
    ctx.db.commit()
    return {"id": p.id, "receipt_no": p.receipt_no}


def _razorpay(method, path, **kw):
    cfg = get_settings()
    if not (cfg.razorpay_key_id and cfg.razorpay_key_secret):
        raise HTTPException(503, "Online payments aren't set up yet.")
    try:
        r = httpx.request(method, f"https://api.razorpay.com/v1/{path}", timeout=20,
                          auth=(cfg.razorpay_key_id, cfg.razorpay_key_secret), **kw)
        r.raise_for_status()
    except httpx.HTTPError as e:
        raise HTTPException(502, "The payment provider didn't respond. Try again shortly.") from e
    return r.json()


@router.post("/invoices/{invoice_id}/checkout", tags=["fees"])
def checkout(invoice_id: int, ctx: Ctx = User):
    ctx.need("payments", "create")
    inv = ctx.get(m.Invoice, invoice_id, lock=True)
    due = inv.amount - inv.discount - inv.paid
    if due <= 0:
        raise HTTPException(409, "This invoice is already paid.")
    school = ctx.db.get(m.School, inv.school_id)
    order = _razorpay("POST", "orders", json={"amount": int(due * 100), "currency": school.currency,
                                              "receipt": f"invoice-{inv.id}"})
    p = m.Payment(school_id=inv.school_id, invoice_id=inv.id, student_id=inv.student_id, amount=due, method="online",
                  reference=order["id"], status="started")
    ctx.db.add(p)
    ctx.db.commit()
    return {"payment_id": p.id, "order_id": order["id"], "amount": order["amount"], "currency": order["currency"],
            "key": get_settings().razorpay_key_id, "name": school.name, "description": inv.title}


class Paid(BaseModel):
    razorpay_payment_id: str | None = None
    razorpay_signature: str | None = None


@router.post("/payments/{payment_id}/confirm", tags=["fees"])
def confirm_payment(payment_id: int, body: Paid, ctx: Ctx = User):
    """Check the provider's signature or, when the browser closed early, ask the provider directly."""
    ctx.need("payments")
    p = ctx.get(m.Payment, payment_id, lock=True)
    if p.status == "received":
        return {"receipt_no": p.receipt_no}
    if body.razorpay_signature:
        expected = hmac.new(get_settings().razorpay_key_secret.encode(),
                            f"{p.reference}|{body.razorpay_payment_id}".encode(), hashlib.sha256).hexdigest()
        paid = bool(get_settings().razorpay_key_secret) and hmac.compare_digest(expected, body.razorpay_signature)
    else:
        paid = any(x["status"] == "captured" for x in _razorpay("GET", f"orders/{p.reference}/payments")["items"])
    if not paid:
        raise HTTPException(409, "The provider hasn't confirmed this payment.")
    inv = ctx.db.get(m.Invoice, p.invoice_id, with_for_update=True)
    _receive(ctx, inv, p)
    settle(inv, allow_overpaid=True)  # the money has arrived, so record it even if the office was also paid
    ctx.log("online payment", "payments", p.id, {"amount": str(p.amount)})
    ctx.db.commit()
    return {"receipt_no": p.receipt_no}
