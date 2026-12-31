from datetime import timedelta

from sqlalchemy import select

from app import models as m
from app.core.security import hash_password
from app.core.config import get_settings
from app.features.auth import recovery, registration

PW = "demo-password"


def login(c, username, password=PW):
    return c.post("/api/auth/login", json={"username": username, "password": password})


def user(db, name):
    db.expire_all()
    return db.scalar(select(m.User).where(m.User.username == name))


def test_password_sign_in_and_logout(anon):
    assert anon.get("/api/meta").status_code == 401
    assert login(anon, "demo.librarian").json() == {"step": "done"}
    assert "HttpOnly" in anon.post("/api/auth/login", json={"username": "demo.librarian", "password": PW}
                                   ).headers["set-cookie"]
    old = dict(anon.cookies)
    assert anon.get("/api/meta").json()["user"]["role"] == "librarian"
    assert anon.post("/api/auth/logout").status_code == 204
    anon.cookies.update(old)
    assert anon.get("/api/meta").status_code == 401  # the server ended it, not just the browser


def test_lockout_hides_whether_the_account_exists(anon, db, as_user):
    replies = {login(anon, "nobody", "x").text}
    for _ in range(3):
        replies.add(login(anon, "demo.receptionist", "wrong").text)
    replies.add(login(anon, "demo.receptionist").text)  # right password, but locked
    assert len(replies) == 1
    u = user(db, "demo.receptionist")
    assert u.failed_attempts == 3 and u.locked_until > m.now()
    admin = as_user("school_admin")
    assert any(x["id"] == u.id for x in admin.get("/api/locked-accounts").json())
    assert admin.post(f"/api/users/{u.id}/unlock").status_code == 200
    assert login(anon, "demo.receptionist").json()["step"] == "done"


def test_everyone_signs_in_with_only_a_password(anon):
    for who in ("schooladmin", "principal", "accountant", "teacher", "parent"):
        assert login(anon, f"demo.{who}").json() == {"step": "done"}
        assert anon.get("/api/meta").status_code == 200


def test_sign_in_with_an_email_address(anon, db):
    person, other = user(db, "demo.teacher"), user(db, "demo.accountant")
    old = person.email, other.email, other.status
    try:
        person.email, other.email = "Shared@Example.com", None
        db.commit()
        assert login(anon, " shared@example.COM ").json() == {"step": "done"}
        assert anon.get("/api/meta").json()["user"]["role"] == "teacher"
        wrong = login(anon, "shared@example.com", "wrong")
        assert wrong.status_code == 401 and user(db, "demo.teacher").failed_attempts == 1
        # Someone waiting for approval can't block the address by registering with it.
        other.email, other.status = "shared@example.com", "pending"
        db.commit()
        assert login(anon, "shared@example.com").json() == {"step": "done"}
        # Two active accounts share it, so only their usernames work.
        other.status = "active"
        db.commit()
        assert login(anon, "shared@example.com").text == wrong.text
        assert login(anon, "demo.teacher").json() == {"step": "done"}
    finally:
        person.email, other.email, other.status = old
        db.commit()


def test_registration_waits_for_the_school(anon, as_user, first):
    body = {"school_code": "demo", "full_name": "New Parent", "username": "new.parent", "password": "long-enough-pw",
            "role": "parent", "student_no": " s0003 "}
    grades = {g["name"]: g["id"] for g in anon.get("/api/auth/school?code=DEMO").json()["grades"]}
    assert list(grades) == ["Grade 5", "Grade 6"]
    assert anon.post("/api/auth/register", json=body).status_code == 422  # no grade
    body["class_id"] = grades["Grade 5"]
    assert anon.post("/api/auth/register", json={**body, "role": "school_admin"}).status_code == 422
    assert anon.post("/api/auth/register", json=body).status_code == 201
    assert login(anon, "new.parent", "long-enough-pw").status_code == 403
    admin = as_user("school_admin")
    pending = next(x for x in admin.get("/api/registrations").json() if x["username"] == "new.parent")
    child = first(admin, "students", full_name="Kabir Singh")
    assert pending["child"] == {"id": child["id"], "label": "Kabir Singh (S0003)"}
    url = f"/api/registrations/{pending['id']}/approve"
    assert admin.post(url, json={"role": "school_admin"}).status_code == 403
    assert admin.post(url, json={"role": "parent", "student_id": child["id"]}).status_code == 200
    assert login(anon, "new.parent", "long-enough-pw").json()["step"] == "done"
    assert [s["full_name"] for s in anon.get("/api/portal").json()["children"] for s in [s["student"] | {
        "full_name": s["student"]["name"]}]] == ["Kabir Singh"]


def test_parent_must_know_the_grade_and_student_id(anon, db, monkeypatch):
    monkeypatch.setattr(registration, "client_ip", lambda request: "203.0.113.9")
    grades = {g["name"]: g["id"] for g in anon.get("/api/auth/school?code=demo").json()["grades"]}
    assert anon.get("/api/auth/school?code=nope").status_code == 422
    body = {"school_code": "demo", "class_id": grades["Grade 5"], "student_no": "S0004"}

    def check(**change):
        return anon.post("/api/auth/register/child", json=body | change)
    assert check().status_code == 204
    wrong = [check(class_id=grades["Grade 6"]), check(student_no="S9999"), check(school_code="other")]
    assert {r.status_code for r in wrong} == {422} and len({r.text for r in wrong}) == 1
    person = {"full_name": "Wrong Parent", "username": "wrong.parent", "password": "long-enough-pw", "role": "parent"}
    assert anon.post("/api/auth/register", json=body | person | {"student_no": "S9999"}).status_code == 422
    assert user(db, "wrong.parent") is None
    for _ in range(registration.CHILD_TRIES - 4):
        assert check(student_no="S9999").status_code == 422
    assert check().status_code == 429  # even the right answer waits


def test_rejected_parent_leaves_no_claim(anon, as_user, db):
    grade = anon.get("/api/auth/school?code=demo").json()["grades"][0]["id"]
    body = {"school_code": "demo", "class_id": grade, "student_no": "S0004", "full_name": "Not Family",
            "username": "not.family", "password": "long-enough-pw", "role": "parent"}
    assert anon.post("/api/auth/register", json=body).status_code == 201
    uid = user(db, "not.family").id
    claims = select(m.ChildClaim).where(m.ChildClaim.user_id == uid)
    assert db.scalar(claims) and not db.scalar(select(m.Guardian).where(m.Guardian.user_id == uid))
    assert as_user("school_admin").post(f"/api/registrations/{uid}/reject", json={"role": "parent"}).status_code == 200
    db.expire_all()
    assert db.scalar(claims) is None


def test_reset_link_works_once_and_ends_sessions(anon, as_user, db):
    login(anon, "demo.student")
    u = user(db, "demo.student")
    link = as_user("school_admin").post(f"/api/users/{u.id}/reset-link").json()["link"]
    token = link.split("#")[1]
    body = {"token": token, "password": "a-brand-new-password"}
    assert anon.post("/api/auth/reset", json=body).status_code == 200
    assert anon.post("/api/auth/reset", json=body).status_code == 400
    assert anon.get("/api/meta").status_code == 401
    assert login(anon, "demo.student", "a-brand-new-password").json()["step"] == "done"


def test_forgotten_password_emails_a_link(anon, db, monkeypatch):
    def forgot(email):
        return anon.post("/api/auth/forgot", json={"email": email})
    sent = []
    monkeypatch.setattr(recovery, "try_send", lambda channel, to, subject, body: sent.append((to, body)))
    u = user(db, "demo.accountant")
    old = u.email, u.password_hash
    try:
        u.email = "Money@Example.com"
        db.commit()
        off = forgot("money@example.com").json()
        assert not sent and off["message"] == "" and "higher authority" in off["warning"]  # email isn't set up
        monkeypatch.setattr(get_settings(), "resend_api_key", "key")
        monkeypatch.setattr(get_settings(), "email_from", "school@example.com")
        assert "emailed you a link" in forgot(" money@example.COM ").json()["message"]
        unknown = forgot("nobody@example.com").json()
        assert unknown["message"] == "" and "isn't registered" in unknown["warning"]
        assert [to for to, _ in sent] == ["Money@Example.com"]
        token = sent[0][1].split("/reset#")[1].split()[0]
        assert anon.post("/api/auth/reset", json={"token": token, "password": "a-brand-new-password"}).status_code == 200
        assert login(anon, "money@example.com", "a-brand-new-password").json() == {"step": "done"}
        u = user(db, "demo.accountant")
        u.status = "disabled"
        db.commit()
        assert "isn't registered" in forgot("money@example.com").json()["warning"] and len(sent) == 1
        u.status = "active"
        db.commit()
        monkeypatch.setattr(recovery, "try_send", lambda *a: "provider returned 403")
        assert "couldn't send" in forgot("money@example.com").json()["warning"]
        for _ in range(recovery.UNKNOWN_TRIES - 2):
            assert forgot("nobody@example.com").status_code == 200
        assert forgot("nobody@example.com").status_code == 429
    finally:
        u = user(db, "demo.accountant")
        u.email, u.password_hash, u.status = *old, "active"
        db.commit()


def test_expired_reset_link(anon, as_user, db):
    u = user(db, "demo.parent")
    token = as_user("school_admin").post(f"/api/users/{u.id}/reset-link").json()["link"].split("#")[1]
    row = db.scalar(select(m.OneTimeCode).where(m.OneTimeCode.user_id == u.id, m.OneTimeCode.used_at.is_(None)))
    row.expires_at = m.now() - timedelta(seconds=1)
    db.commit()
    assert anon.post("/api/auth/reset", json={"token": token, "password": "another-password"}).status_code == 400


def test_other_sites_cannot_write(anon):
    r = anon.post("/api/auth/login", json={"username": "a", "password": "b"}, headers={"origin": "https://evil.test"})
    assert r.status_code == 403


def test_sessions_belong_to_their_owner(as_user):
    mine = as_user("principal").get("/api/auth/account").json()["sessions"][0]["id"]
    assert as_user("teacher").delete(f"/api/auth/sessions/{mine}").status_code == 404


def test_admins_edit_their_own_profile(as_user, anon, db):
    admin = as_user("schooladmin")
    before = admin.get("/api/auth/account").json()
    assert before["can_edit"] and before["school"] == "Other School"
    body = {"full_name": "New Name", "username": "schooladmin", "email": None, "phone": "+91 98765 43210"}

    def put(**change):
        return admin.put("/api/auth/profile", json=body | change).status_code
    assert put() == 204
    assert put(email="me@example.com") == 400  # needs the current password
    assert put(email="me@example.com", current_password="wrong") == 400
    u = user(db, "schooladmin")
    u.password_hash, u.failed_attempts = hash_password(PW), 0
    db.commit()
    assert put(email="Me@Example.com", current_password=PW) == 204
    assert put(email="me@example.com", username="demo.teacher", current_password=PW) == 409
    assert put(email="not an email", current_password=PW) == 422
    assert put(email="me@example.com", username="New.Admin", current_password=PW) == 204
    now = admin.get("/api/auth/account").json()
    assert (now["full_name"], now["username"], now["email"]) == ("New Name", "new.admin", "me@example.com")
    assert login(anon, "new.admin").json() == {"step": "done"}
    assert user(db, "new.admin").role == "school_admin"


def test_other_roles_cannot_edit_their_profile(as_user):
    body = {"full_name": "X Y", "username": "xyz"}
    assert as_user("teacher").put("/api/auth/profile", json=body).status_code == 403
    assert as_user("teacher").get("/api/auth/account").json()["can_edit"] is False


def test_admins_set_passwords(as_user, anon, db):
    admin, boss = as_user("school_admin"), as_user("superadmin")
    new = {"password": "set-by-the-admin"}
    librarian, principal = user(db, "demo.librarian").id, user(db, "demo.principal").id
    school_admin, own = user(db, "demo.schooladmin").id, user(db, "superadmin").id
    login(anon, "demo.librarian")
    assert admin.put(f"/api/users/{librarian}/password", json={"password": "short"}).status_code == 422
    assert admin.put(f"/api/users/{librarian}/password", json=new).status_code == 204
    assert anon.get("/api/meta").status_code == 401  # signed out everywhere
    assert login(anon, "demo.librarian").status_code == 401
    assert login(anon, "demo.librarian", new["password"]).json() == {"step": "done"}
    # Only the super administrator can do this to an administrator, and only within reach.
    assert as_user("teacher").put(f"/api/users/{principal}/password", json=new).status_code == 403
    assert admin.put(f"/api/users/{school_admin}/password", json=new).status_code == 403
    assert admin.put(f"/api/users/{own}/password", json=new).status_code == 404
    assert boss.put(f"/api/users/{own}/password", json=new).status_code == 409
    assert boss.put(f"/api/users/{school_admin}/password", json=new).status_code == 204
    assert login(anon, "demo.schooladmin", new["password"]).json() == {"step": "done"}
