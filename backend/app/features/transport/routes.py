"""GPS positions of buses."""
import secrets
from datetime import timedelta

from fastapi import APIRouter, Depends, HTTPException, Header
from pydantic import BaseModel, Field
from sqlalchemy import select
from sqlalchemy.orm import Session

from ... import models as m
from ...core.config import get_settings
from ...core.db import get_db
from ...core.guards import User
from ...core.scope import scoped
from ...core.security import Ctx
from ...records.fields import with_labels

router = APIRouter()


class Ping(BaseModel):
    school_code: str = Field(max_length=20)
    registration_no: str = Field(max_length=20)
    latitude: float = Field(ge=-90, le=90)
    longitude: float = Field(ge=-180, le=180)
    speed_kmh: float | None = Field(None, ge=0, le=300)


@router.post("/gps/positions", status_code=201, tags=["transport"])
def gps_ping(body: Ping, x_api_key: str = Header(), db: Session = Depends(get_db)):
    """Called by trackers on buses, with the School_API_Key in the X-API-Key header."""
    key = get_settings().school_api_key
    if not key or not secrets.compare_digest(x_api_key.encode(), key.encode()):
        raise HTTPException(401, "Wrong API key.")
    V, Pos = m.Vehicle, m.VehiclePosition
    vehicle = db.scalar(select(V).join(m.School, m.School.id == V.school_id).where(
        m.School.code == body.school_code, V.registration_no == body.registration_no))
    if vehicle is None:
        raise HTTPException(404, "Vehicle not found.")
    db.query(Pos).where(Pos.vehicle_id == vehicle.id, Pos.recorded_at < m.now() - timedelta(days=7)).delete()
    db.add(Pos(school_id=vehicle.school_id, vehicle_id=vehicle.id, latitude=body.latitude, longitude=body.longitude,
               speed_kmh=body.speed_kmh, recorded_at=m.now()))
    db.commit()
    return {"ok": True}


@router.get("/transport/live", tags=["transport"])
def live(ctx: Ctx = User):
    """The latest position of each bus."""
    ctx.need("transport")
    Pos = m.VehiclePosition
    rows = ctx.db.scalars(scoped(ctx, Pos).distinct(Pos.vehicle_id)
                          .order_by(Pos.vehicle_id, Pos.recorded_at.desc())).all()
    return with_labels(ctx.db, rows)
