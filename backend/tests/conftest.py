"""Tests run against a throwaway database on the server in TEST_DATABASE_URL. Never point it at production."""
import argparse
import os
import secrets

import psycopg
import pytest

ADMIN_URL = os.environ.get("TEST_DATABASE_URL")
if not ADMIN_URL or "render.com" in ADMIN_URL:
    raise SystemExit("Set TEST_DATABASE_URL to a local Postgres server, for example "
                     "postgresql://postgres@localhost/postgres")
NAME = "campusly_test_" + secrets.token_hex(4)
os.environ |= {"DATABASE_URL": ADMIN_URL.rsplit("/", 1)[0] + "/" + NAME, "JWT_SECRET": "t" * 64,
               "SCHOOL_API_KEY": "gps-key", "FRONTEND_URL": "http://localhost:5173", "RAZORPAY_KEY_SECRET": "rzp",
               "RAZORPAY_KEY_ID": "rzp_id", "RENDER_EXTERNAL_URL": "", "PUBLIC_URL": "", "BACKUP_KEY": "",
               "RESEND_API_KEY": "", "TWILIO_ACCOUNT_SID": ""}

from app.core.config import Settings  # noqa: E402

Settings.model_config["env_file"] = None  # blank values above would fall back to .env, and send real messages


@pytest.fixture(scope="session", autouse=True)
def database():
    with psycopg.connect(ADMIN_URL, autocommit=True) as c:
        c.execute(f'CREATE DATABASE "{NAME}"')
    from sqlalchemy import text

    from app import cli
    from app.core.db import engine
    from app.models import SCHEMA, Base
    with engine.begin() as conn:
        conn.execute(text(f'CREATE SCHEMA "{SCHEMA}"'))
    Base.metadata.create_all(engine)
    cli.demo(argparse.Namespace(password="demo-password"))
    cli.init(argparse.Namespace(school="Other School", code="other"))
    yield
    engine.dispose()
    with psycopg.connect(ADMIN_URL, autocommit=True) as c:
        c.execute(f'DROP DATABASE "{NAME}" WITH (FORCE)')


@pytest.fixture
def db():
    from app.core.db import SessionLocal
    with SessionLocal() as session:
        yield session


@pytest.fixture(scope="session")
def as_user():
    """as_user('teacher') -> a signed-in client. Accepts a demo role or a username."""
    from fastapi.testclient import TestClient
    from sqlalchemy import select

    from app import models as m
    from app.core.db import SessionLocal
    from app.main import app
    from app.core.security import COOKIE, make_token
    cache = {}

    def make(who):
        if who not in cache:
            with SessionLocal() as s:
                user = s.scalar(select(m.User).where(
                    m.User.username == (f"demo.{who.replace('_', '')}" if who in m.ROLES else who)))
                session = m.LoginSession(user_id=user.id, level=4, last_seen_at=m.now(), device="test",
                                         expires_at=m.now().replace(year=2100))
                s.add(session)
                s.commit()
                client = TestClient(app)
                client.cookies.set(COOKIE, make_token("session", 60, sid=session.id), path="/api")
            cache[who] = client
        return cache[who]
    return make


@pytest.fixture
def anon():
    from fastapi.testclient import TestClient

    from app.main import app
    return TestClient(app)


@pytest.fixture(scope="session")
def first():
    """first(client, 'students', full_name='...') -> the first matching record."""
    def find(client, key, **filters):
        r = client.get(f"/api/r/{key}", params=filters)
        assert r.status_code == 200, r.text
        assert r.json()["items"], f"no {key} for {filters}"
        return r.json()["items"][0]
    return find
