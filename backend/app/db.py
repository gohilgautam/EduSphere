from sqlalchemy import create_engine
from sqlalchemy.orm import Session, sessionmaker

from .config import get_settings

engine = create_engine(get_settings().sqlalchemy_url, pool_size=5, max_overflow=5, pool_pre_ping=True, pool_recycle=280)
SessionLocal = sessionmaker(engine, expire_on_commit=False)


def get_db():
    with SessionLocal() as db:
        yield db


__all__ = ["Session", "SessionLocal", "engine", "get_db"]
