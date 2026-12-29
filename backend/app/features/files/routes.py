"""Uploading and downloading files."""
from fastapi import APIRouter, HTTPException, UploadFile
from fastapi.responses import Response

from ... import models as m
from ...core.guards import User
from ...core.scope import scoped
from ...core.security import Ctx

router = APIRouter()


@router.post("/files", status_code=201, tags=["files"])
def upload(file: UploadFile, ctx: Ctx = User):
    ctx.need_school()
    if not (ctx.can("homework") or ctx.can("online_learning", "create")):
        raise HTTPException(403, "Your role doesn't have permission to do this.")
    data = file.file.read(5_000_001)
    if len(data) > 5_000_000:
        raise HTTPException(413, "The file is larger than 5 MB.")
    row = m.StoredFile(school_id=ctx.school_id, owner_id=ctx.user.id, name=(file.filename or "file")[-200:],
                       content_type=(file.content_type or "application/octet-stream")[:100], size=len(data), data=data)
    ctx.db.add(row)
    ctx.db.commit()
    return {"id": row.id, "name": row.name}


@router.get("/files/{file_id}", tags=["files"])
def download(file_id: int, ctx: Ctx = User):
    row = ctx.db.get(m.StoredFile, file_id)
    links = (("homework", m.Assignment), ("homework", m.Submission), ("online_learning", m.Lesson))
    if row is None or row.school_id != ctx.school_id or not (row.owner_id == ctx.user.id or any(
            ctx.can(mod) and ctx.db.scalar(scoped(ctx, M).where(M.file_id == file_id).with_only_columns(M.id).limit(1))
            for mod, M in links)):
        raise HTTPException(404, "File not found.")
    from urllib.parse import quote
    return Response(row.data, media_type="application/octet-stream",
                    headers={"Content-Disposition": f"attachment; filename*=UTF-8''{quote(row.name)}"})
