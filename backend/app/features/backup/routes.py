"""Downloading and testing backups."""
from datetime import datetime

from fastapi import APIRouter, HTTPException, UploadFile
from fastapi.responses import Response

from ...core.guards import User
from ...core.security import Ctx
from . import service as backup

router = APIRouter()


@router.post("/backup", tags=["backup"])
def make_backup(ctx: Ctx = User):
    ctx.need("backup", "create")
    ctx.log("backup created")
    ctx.db.commit()
    blob, _ = backup.create()
    return Response(blob, media_type="application/octet-stream", headers={
        "Content-Disposition": f'attachment; filename="{datetime.now():%Y-%m-%d-%H%M}.campusly-backup"'})


@router.post("/backup/verify", tags=["backup"])
def verify_backup(file: UploadFile, ctx: Ctx = User):
    ctx.need("backup", "approve")
    try:
        result = backup.verify(file.file.read())
    except backup.BadBackup as e:
        raise HTTPException(422, str(e)) from e
    ctx.log("backup tested", changes={"rows": result["rows"]})
    ctx.db.commit()
    return result
