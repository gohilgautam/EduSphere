from sqlalchemy import select

from app import models as m


def add(db, c, school, username, role):
    sid = str(db.scalar(select(m.School.id).where(m.School.code == school)))
    r = c.post("/api/r/users", json={"username": username, "full_name": username, "role": role}, headers={"x-school-id": sid})
    assert r.status_code == 201, r.text
    return r.json()["id"]


def test_only_one_super_admin(as_user, db):
    boss = as_user("superadmin")
    new = {"username": "boss2", "full_name": "Boss", "role": "super_admin"}
    assert boss.post("/api/r/users", json=new).status_code == 409
    sheet = {"file": ("u.csv", b"username,full_name,role\nboss2,Boss,super_admin\n", "text/csv")}
    assert boss.post("/api/r/users/import", files=sheet).status_code == 409
    uid = add(db, boss, "DEMO", "ordinary", "teacher")
    assert boss.patch(f"/api/r/users/{uid}", json={"role": "super_admin"}).status_code == 409
    me = db.scalar(select(m.User.id).where(m.User.role == "super_admin"))
    assert boss.patch(f"/api/r/users/{me}", json={"full_name": "Still Me"}).status_code == 200


def test_super_admin_sees_waiting_registrations(as_user, anon):
    boss = as_user("superadmin")
    body = {"school_code": "demo", "full_name": "Bell Person", "username": "bell.person", "password": "long-enough-pw",
            "role": "teacher"}
    before = sum(t["count"] for t in boss.get("/api/dashboard").json()["tasks"])
    assert anon.post("/api/auth/register", json=body).status_code == 201
    task = boss.get("/api/dashboard").json()["tasks"][0]
    assert (task["module"], task["count"]) == ("registration", before + 1)


def test_super_admin_links_records(as_user, db):
    boss = as_user("superadmin")
    pupil, parent = add(db, boss, "DEMO", "link.pupil", "student"), add(db, boss, "DEMO", "link.parent", "parent")
    teacher, outsider = add(db, boss, "DEMO", "link.teacher", "teacher"), add(db, boss, "OTHER", "link.outsider", "student")
    found = boss.get(f"/api/users/{pupil}/records").json()
    assert found and set(found[0]) == {"id", "label"}
    child = found[0]["id"]
    assert boss.get(f"/api/users/{outsider}/records").json() == []

    def link(uid, rid):
        return boss.post(f"/api/users/{uid}/link", json={"record_id": rid}).status_code
    assert link(outsider, child) == 404  # another school's student
    assert link(pupil, child) == 204 and link(pupil, child) == 409
    assert child not in [r["id"] for r in boss.get(f"/api/users/{pupil}/records").json()]
    assert link(parent, child) == 204 and link(parent, child) == 409
    if staff := boss.get(f"/api/users/{teacher}/records").json():
        assert link(teacher, staff[0]["id"]) == 204
    db.expire_all()
    assert db.get(m.Student, child).user_id == pupil
    assert as_user("teacher").get(f"/api/users/{pupil}/records").status_code == 403
    assert as_user("teacher").post(f"/api/users/{pupil}/link", json={"record_id": child}).status_code == 403
