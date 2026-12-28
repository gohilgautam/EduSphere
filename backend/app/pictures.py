"""Profile pictures and school logos. The browser shrinks them before sending, so they stay small."""
import secrets
from datetime import timedelta

from fastapi import APIRouter, Depends, HTTPException, UploadFile
from fastapi.responses import Response
from sqlalchemy import delete, select

from . import models as m
from .security import Ctx, get_ctx

router = APIRouter(tags=["pictures"])
MAX_BYTES = 1_000_000


def url(key: str) -> str:
    return f"/api/pictures/{key}"


def photos(db, user_ids) -> dict[int, str]:
    """The profile picture address of each user who has one."""
    P = m.Picture
    return {uid: url(key) for uid, key in db.execute(select(P.user_id, P.key).where(P.user_id.in_(user_ids)))}


def _read(file: UploadFile) -> tuple[str, bytes]:
    data = file.file.read(MAX_BYTES + 1)
    if len(data) > MAX_BYTES:
        raise HTTPException(413, "The picture is larger than 1 MB.")
    # Trust the bytes, not the name or type the browser sent. SVG is left out because it can hold scripts.
    kind = ("image/png" if data.startswith(b"\x89PNG\r\n\x1a\n") else "image/jpeg" if data.startswith(b"\xff\xd8\xff")
            else "image/webp" if data[:4] == b"RIFF" and data[8:12] == b"WEBP" else None)
    if kind is None:
        raise HTTPException(422, "Choose a PNG, JPEG or WebP picture.")
    return kind, data


@router.post("/auth/photo")
def set_photo(file: UploadFile, ctx: Ctx = Depends(get_ctx)):
    """Everyone may change their own picture, whatever their role."""
    kind, data = _read(file)
    row = ctx.db.scalar(select(m.Picture).where(m.Picture.user_id == ctx.user.id)) or m.Picture(user_id=ctx.user.id)
    row.key, row.content_type, row.data = secrets.token_hex(16), kind, data
    ctx.db.add(row)
    ctx.log("profile picture changed", "users", ctx.user.id)
    ctx.db.commit()
    return {"url": url(row.key)}


@router.delete("/auth/photo", status_code=204)
def remove_photo(ctx: Ctx = Depends(get_ctx)):
    ctx.db.execute(delete(m.Picture).where(m.Picture.user_id == ctx.user.id))
    ctx.log("profile picture removed", "users", ctx.user.id)
    ctx.db.commit()


@router.post("/pictures", status_code=201)
def upload_logo(file: UploadFile, ctx: Ctx = Depends(get_ctx)):
    """Store a school logo. Saving the school with the returned address puts it to use."""
    if not (ctx.can("school_profile", "edit") or ctx.can("school_profile", "create")):
        raise HTTPException(403, "Your role doesn't have permission to do this.")
    kind, data = _read(file)
    P, S = m.Picture, m.School
    # Clear out logos that were replaced, or uploaded in a form that was never saved.
    used = select(S.id).where(S.logo_url == "/api/pictures/" + P.key).exists()
    ctx.db.execute(delete(P).where(P.user_id.is_(None), P.created_at < m.now() - timedelta(days=1), ~used)
                   .execution_options(synchronize_session=False))
    row = P(key=secrets.token_hex(16), content_type=kind, data=data)
    ctx.db.add(row)
    ctx.db.commit()
    return {"url": url(row.key)}


@router.get("/pictures/{key}")
def picture(key: str, ctx: Ctx = Depends(get_ctx)):
    row = ctx.db.scalar(select(m.Picture).where(m.Picture.key == key))
    if row and row.user_id and row.user_id != ctx.user.id and ctx.role != "super_admin":
        if ctx.db.get(m.User, row.user_id).school_id != ctx.user.school_id:
            row = None
    if row is None:
        raise HTTPException(404, "Picture not found.")
    return Response(row.data, media_type=row.content_type, headers={"Cache-Control": "private, max-age=86400"})
