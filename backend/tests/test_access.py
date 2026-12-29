import pytest
from sqlalchemy import select

from app import models as m
from app.records.registry import RESOURCES


def test_modules_and_roles():
    from app.core.modules import DEFAULTS, MODULES
    assert len(MODULES) == 56 and set(DEFAULTS) == set(m.ROLES) and len(m.ROLES) == 12


@pytest.mark.parametrize("role", [r for r in m.ROLES if r != "super_admin"])
def test_every_list_loads_or_is_refused(as_user, role):
    """No role gets a server error, and the menu matches what the API allows."""
    c = as_user(role)
    shown = {x["key"] for mod in c.get("/api/meta").json()["modules"] for x in mod["lists"]}
    for key in RESOURCES:
        r = c.get(f"/api/r/{key}")
        assert r.status_code == (200 if key in shown else 403), (key, r.text)


def test_families_see_only_their_own(as_user):
    parent = as_user("parent")
    children = parent.get("/api/portal").json()["children"]
    assert {c["student"]["name"] for c in children} == {"Aarav Sharma", "Diya Sharma"}
    ids = {c["id"] for c in children}
    assert {i["student_id"] for i in parent.get("/api/r/invoices").json()["items"]} == ids
    assert {i["student_id"] for i in parent.get("/api/r/student_attendance?size=200").json()["items"]} == ids
    admin = as_user("school_admin")
    others = [s for s in admin.get("/api/r/students?size=200").json()["items"] if s["id"] not in ids]
    assert parent.get(f"/api/report-card/{others[0]['id']}").status_code == 404
    inv = next(i for i in admin.get("/api/r/invoices?size=200").json()["items"] if i["student_id"] not in ids)
    assert parent.get(f"/api/r/invoices/{inv['id']}").status_code == 404
    assert as_user("student").get("/api/r/invoices").status_code == 403


def test_teachers_reach_only_their_classes(as_user, first):
    t, admin = as_user("teacher"), as_user("school_admin")
    five, six = (first(admin, "sections", name=n) for n in ("Grade 5 A", "Grade 6 A"))
    assert {s["section_id"] for s in t.get("/api/r/students?size=200").json()["items"]} == {five["id"]}
    today = t.get("/api/meta").json()["today"]
    assert t.get(f"/api/attendance/student?date={today}&section_id={six['id']}").json() == []
    outsider = first(admin, "students", section_id=six["id"])
    body = {"date": today, "section_id": six["id"], "entries": [{"id": outsider["id"], "status": "present"}]}
    assert t.put("/api/attendance/student", json=body).status_code == 403
    maths = first(admin, "subjects", code="MAT")
    hw = {"title": "X", "subject_id": maths["id"], "due_at": "2099-01-01T10:00:00Z"}
    assert t.post("/api/r/assignments", json=hw | {"section_id": six["id"]}).status_code == 403
    assert t.post("/api/r/assignments", json=hw | {"section_id": five["id"]}).status_code == 201
    assert t.post("/api/r/grade_bands", json={"grade": "Z", "min_percent": 0}).status_code == 403


def test_schools_are_isolated(as_user, first, db):
    a, b = as_user("school_admin"), as_user("schooladmin")
    student = first(a, "students")
    assert b.get("/api/r/students").json()["total"] == 0
    assert b.get(f"/api/r/students/{student['id']}").status_code == 404
    assert b.patch(f"/api/r/students/{student['id']}", json={"full_name": "x"}).status_code == 404
    # Another school's id can't be smuggled in as a reference either.
    assert b.post("/api/r/guardians", json={"student_id": student["id"], "name": "x"}).status_code == 422
    assert [s["code"] for s in b.get("/api/r/schools").json()["items"]] == ["OTHER"]
    assert b.get("/api/r/students", headers={"x-school-id": str(student["id"])}).json()["total"] == 0
    demo = db.scalar(select(m.School.id).where(m.School.code == "DEMO"))
    assert b.get("/api/meta", headers={"x-school-id": str(demo)}).json()["school"]["code"] == "OTHER"


def test_nobody_promotes_themselves(as_user, first, db):
    admin = as_user("school_admin")
    boss = db.scalar(select(m.User.id).where(m.User.username == "superadmin"))
    me = first(admin, "users", username="demo.schooladmin")
    new = {"username": "evil", "full_name": "E", "role": "super_admin"}
    assert admin.post("/api/r/users", json=new).status_code in (400, 403)
    assert admin.post("/api/r/users", json=new | {"role": "school_admin"}).status_code == 403
    assert admin.patch(f"/api/r/users/{me['id']}", json={"role": "principal"}).status_code == 403
    assert admin.post(f"/api/users/{boss}/reset-link").status_code == 404
    assert admin.post("/api/r/users", json=new | {"role": "teacher", "status": "active"}).status_code == 422
    assert admin.post("/api/r/users", json=new | {"role": "teacher"}).status_code == 201
    grant = {"role": "school_admin", "module": "users", "actions": "v"}
    assert admin.put("/api/permissions", json=grant).status_code == 403
    assert admin.put("/api/permissions", json=grant | {"role": "teacher", "module": "backup"}).status_code == 422
    hidden = admin.get(f"/api/r/users/{me['id']}").json()
    assert not {"password_hash", "totp_secret"} & hidden.keys()


def test_permission_change_takes_effect(as_user):
    admin, vp = as_user("school_admin"), as_user("vice_principal")
    assert "approve" not in _actions(vp, "leave")
    assert admin.put("/api/permissions", json={"role": "vice_principal", "module": "leave", "actions": "vcar"}
                     ).status_code == 200
    assert "approve" in _actions(vp, "leave")
    assert vp.put("/api/permissions", json={"role": "teacher", "module": "leave", "actions": "v"}).status_code == 403


def _actions(c, key):
    return next(x["actions"] for x in c.get("/api/meta").json()["modules"] if x["key"] == key)


def test_super_admin_chooses_a_school(as_user, db):
    c = as_user("superadmin")
    assert c.get("/api/r/schools").json()["total"] == 2
    assert c.post("/api/r/branches", json={"name": "B", "code": "B"}).status_code == 400
    demo = str(db.scalar(select(m.School.id).where(m.School.code == "DEMO")))
    h = {"x-school-id": demo}
    assert c.post("/api/r/branches", json={"name": "B", "code": "B"}, headers=h).status_code == 201
    assert c.get("/api/r/students", headers=h).status_code == 403
    r = c.post("/api/r/users", json={"username": "admin2", "full_name": "A", "role": "school_admin"}, headers=h)
    assert r.status_code == 201 and r.json()["status"] == "active"
