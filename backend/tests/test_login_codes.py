import re
from datetime import timedelta

import pytest
from sqlalchemy import delete, select

from app import models as m
from app.core.config import get_settings
from app.core.security import hash_password
from app.features.auth import login as login_routes

PW = "demo-password"


@pytest.fixture
def mail(monkeypatch, db):
    """Email switched on, with messages kept here instead of sent. Restores the administrator afterwards."""
    cfg, sent = get_settings(), []
    monkeypatch.setattr(cfg, "resend_api_key", "x")
    monkeypatch.setattr(cfg, "email_from", "a@example.com")
    monkeypatch.setattr(login_routes, "try_send", lambda channel, to, subject, body: sent.append((to, body)))
    u = db.scalar(select(m.User).where(m.User.username == "demo.schooladmin"))
    before = u.email, u.email_verified_at, u.password_hash
    u.email, u.password_hash = "admin@example.com", hash_password(PW)
    db.commit()
    yield sent
    db.expire_all()
    u.email, u.email_verified_at, u.password_hash = before
    u.failed_attempts, u.locked_until = 0, None
    db.execute(delete(m.OneTimeCode).where(m.OneTimeCode.user_id == u.id))
    db.commit()


def login(c, who="demo.schooladmin"):
    return c.post("/api/auth/login", json={"username": who, "password": PW})


def verify(c, token, code):
    return c.post("/api/auth/login/verify", json={"token": token, "code": code})


def code_in(sent):
    return re.search(r"\b\d{6}\b", sent[-1][1])[0]


def wrong(sent):
    return "000000" if code_in(sent) != "000000" else "111111"


def a_minute_later(db):
    for row in db.scalars(select(m.OneTimeCode).where(m.OneTimeCode.purpose == "login")):
        row.created_at -= timedelta(seconds=61)
    db.commit()


def test_admin_needs_the_emailed_code(anon, mail):
    r = login(anon).json()
    assert (r["step"], r["email"], r["wait"]) == ("code", "ad***@example.com", 60)
    assert mail[0][0] == "admin@example.com" and code_in(mail) not in str(r)
    assert anon.get("/api/meta").status_code == 401  # the password alone isn't enough
    code = code_in(mail)
    assert verify(anon, r["token"], code).json() == {"step": "done"}
    assert anon.get("/api/meta").status_code == 200
    anon.cookies.clear()
    assert verify(anon, r["token"], code).status_code == 400  # each code works once


def test_other_roles_still_use_only_a_password(anon, mail):
    assert login(anon, "demo.accountant").json() == {"step": "done"} and not mail


def test_three_tries_even_with_a_new_code(anon, mail, db):
    token = login(anon).json()["token"]
    assert "2 tries left" in verify(anon, token, wrong(mail)).text
    a_minute_later(db)
    assert anon.post("/api/auth/login/resend", json={"token": token}).status_code == 200
    assert "1 try left" in verify(anon, token, wrong(mail)).text
    assert verify(anon, token, wrong(mail)).status_code == 429
    assert verify(anon, token, code_in(mail)).status_code == 401  # too late for the right one
    assert login(anon).status_code == 401  # paused for 15 minutes


def test_resend_waits_a_minute(anon, mail, db):
    token = login(anon).json()["token"]
    first = code_in(mail)
    assert 0 < anon.post("/api/auth/login/resend", json={"token": token}).json()["wait"] <= 60
    login(anon)
    assert len(mail) == 1
    a_minute_later(db)
    assert anon.post("/api/auth/login/resend", json={"token": token}).json()["wait"] == 60
    assert len(mail) == 2
    if first != code_in(mail):
        assert verify(anon, token, first).status_code == 400  # only the newest code works
    assert verify(anon, token, code_in(mail)).status_code == 200


def test_expired_code_bad_token_and_changed_password(anon, mail, db):
    token = login(anon).json()["token"]
    assert verify(anon, token + "x", code_in(mail)).status_code == 401
    row = db.scalar(select(m.OneTimeCode).where(m.OneTimeCode.purpose == "login"))
    row.expires_at = m.now()
    db.commit()
    assert "expired" in verify(anon, token, code_in(mail)).text
    token = login(anon).json()["token"]
    db.expire_all()
    db.scalar(select(m.User).where(m.User.username == "demo.schooladmin")).password_hash = hash_password("changed-it")
    db.commit()
    assert verify(anon, token, code_in(mail)).status_code == 401


def test_failed_email_can_be_retried_at_once(anon, mail, monkeypatch):
    works = login_routes.try_send
    monkeypatch.setattr(login_routes, "try_send", lambda *a: "provider returned 403")
    assert login(anon).status_code == 502 and anon.get("/api/meta").status_code == 401
    monkeypatch.setattr(login_routes, "try_send", works)
    assert login(anon).json()["step"] == "code" and len(mail) == 1


def test_codes_can_be_switched_off(anon, mail, monkeypatch):
    monkeypatch.setattr(get_settings(), "admin_login_codes", False)
    assert login(anon).json() == {"step": "done"} and not mail
