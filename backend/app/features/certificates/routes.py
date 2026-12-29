"""The digital ID card."""
import hmac

import segno
from fastapi import APIRouter, HTTPException

from ... import models as m
from ...core.config import get_settings
from ...core.guards import User, pupil, staff_only
from ...core.security import Ctx, digest
from ..pictures.service import photos

router = APIRouter()


def _seal(student_id: int) -> str:
    return digest(f"id-card:{student_id}")[:20]


@router.get("/id-card", tags=["certificates"])
def id_card(ctx: Ctx = User):
    st = pupil(ctx)
    section = ctx.db.get(m.Section, st.section_id) if st.section_id else None
    link = f"{get_settings().site_url}/id/{st.id}-{_seal(st.id)}"
    return {"name": st.full_name, "number": st.admission_no, "section": section.name if section else None,
            "date_of_birth": st.date_of_birth, "blood_group": st.blood_group, "status": st.status,
            "photo": photos(ctx.db, [ctx.user.id]).get(ctx.user.id),
            "qr": segno.make(link, error="m", micro=False).svg_data_uri(scale=6, border=2, light="#fff")}


@router.get("/id-card/{code}", tags=["certificates"])
def check_id(code: str, ctx: Ctx = User):
    """What staff see after scanning a card. The code alone shows nothing to anyone else."""
    staff_only(ctx)
    ctx.need("students")
    number, _, seal = code.partition("-")
    st = ctx.db.get(m.Student, int(number)) if number.isascii() and number.isdigit() and len(number) < 10 else None
    if st is None or st.school_id != ctx.school_id or not hmac.compare_digest(seal.encode(), _seal(st.id).encode()):
        raise HTTPException(404, "This card isn't valid at this school.")
    section = ctx.db.get(m.Section, st.section_id) if st.section_id else None
    return {"name": st.full_name, "number": st.admission_no, "section": section.name if section else None,
            "status": st.status, "photo": photos(ctx.db, [st.user_id]).get(st.user_id) if st.user_id else None}
