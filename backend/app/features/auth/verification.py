"""Confirming an email address or phone number."""
from typing import Literal

from fastapi import APIRouter, Depends, HTTPException
from pydantic import BaseModel, Field

from ... import models as m
from ...core.config import get_settings
from ...core.messaging import try_send
from ...core.security import Ctx, digest, get_ctx
from .codes import issue, six_digits, use_code

router = APIRouter(prefix="/auth", tags=["sign-in"])


class Channel(BaseModel):
    channel: Literal["email", "sms"]


class Confirm(Channel):
    code: str = Field(max_length=12)


@router.post("/verify/send")
def verify_send(body: Channel, ctx: Ctx = Depends(get_ctx)):
    if not get_settings().channels[body.channel]:
        raise HTTPException(503, f"{body.channel.upper() if body.channel == 'sms' else 'Email'} isn't set up yet.")
    target = ctx.user.email if body.channel == "email" else ctx.user.phone
    if not target:
        raise HTTPException(422, "Your account has no address or number. Ask the school to add one.")
    code = six_digits()
    issue(ctx.db, f"verify_{body.channel}", digest(code), 10, ctx.user, target)
    ctx.db.commit()
    if try_send(body.channel, target, "Your Campusly code", f"{code} is your verification code."):
        raise HTTPException(502, "The code couldn't be sent. Try again shortly.")
    return {"message": "Code sent."}


@router.post("/verify/confirm", status_code=204)
def verify_confirm(body: Confirm, ctx: Ctx = Depends(get_ctx)):
    row = use_code(ctx.db, ctx.user, f"verify_{body.channel}", body.code)
    if row is None or row.target != (ctx.user.email if body.channel == "email" else ctx.user.phone):
        raise HTTPException(400, "That code is wrong or has expired.")
    setattr(ctx.user, "email_verified_at" if body.channel == "email" else "phone_verified_at", m.now())
    ctx.log(f"{body.channel} verified")
    ctx.db.commit()
