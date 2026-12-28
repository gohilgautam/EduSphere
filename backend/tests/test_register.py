"""Registering a person: each role has its own details, and the account and record are made together."""
from sqlalchemy import select

from app import models as m

PW = "long-enough-pw"


def person(role, username, **more):
    return {"role": role, "username": username, "full_name": username.replace(".", " ").title(), "password": PW} | more


def account(db, username):
    return db.scalar(select(m.User).where(m.User.username == username))


def test_principal_registers_each_role(as_user, anon, db, first):
    p, admin = as_user("principal"), as_user("school_admin")
    section = first(admin, "sections", name="Grade 6 A")["id"]
    free = p.get("/api/register/class-teacher").json()
    assert {"id": section, "label": "Grade 6 A"} in free and "Grade 5 A" not in {x["label"] for x in free}
    r = p.post("/api/register", json=person("student", "reg.student", admission_no="R1", section_id=section, gender="female"))
    assert r.status_code == 201, r.text
    child = db.scalar(select(m.Student).where(m.Student.admission_no == "R1"))
    assert (child.user_id, child.full_name, child.section_id) == (r.json()["id"], "Reg Student", section)

    assert p.post("/api/register", json=person("parent", "reg.parent", student_id=child.id, relationship="father")
                  ).status_code == 201
    kin = db.scalar(select(m.Guardian).where(m.Guardian.user_id == account(db, "reg.parent").id))
    assert (kin.student_id, kin.relationship) == (child.id, "father")

    r = p.post("/api/register", json=person("teacher", "reg.teacher", employee_no="R-T1", position="Art teacher",
                                            department="Art", class_section_id=section))
    assert r.status_code == 201, r.text
    staff = db.scalar(select(m.Staff).where(m.Staff.employee_no == "R-T1"))
    db.expire_all()
    assert staff.user_id == r.json()["id"] and db.get(m.Section, section).class_teacher_id == staff.id
    assert p.post("/api/register", json=person("teacher", "reg.teacher2", employee_no="R-T2", position="Teacher",
                                               class_section_id=section)).status_code == 409
    assert account(db, "reg.teacher2") is None  # nothing is kept when a part fails

    assert anon.post("/api/auth/login", json={"username": "reg.parent", "password": PW}).json()["step"] == "done"
    assert [c["id"] for c in anon.get("/api/my/students/options").json()] == [child.id]


def test_details_must_fit_the_role(as_user, db, first):
    p = as_user("principal")

    def tried(*args, **more):
        return p.post("/api/register", json=person(*args, **more))
    assert tried("student", "bad.one", admission_no="B1").json()["detail"] == "Section is required."
    assert tried("parent", "bad.one").json()["detail"] == "Student is required."
    assert tried("accountant", "bad.one", position="Accountant").json()["detail"] == "Employee no is required."
    assert tried("parent", "bad.one", student_id=1, employee_no="B2").status_code == 422
    assert tried("super_admin", "bad.one").status_code == 422
    assert tried("accountant", "demo.teacher", employee_no="B3", position="Accountant").status_code == 409
    other = db.scalar(select(m.School.id).where(m.School.code == "OTHER"))
    stranger = m.Student(school_id=other, admission_no="Z1", full_name="Other Child", status="active")
    db.add(stranger)
    db.commit()
    assert tried("parent", "bad.one", student_id=stranger.id).status_code == 404
    assert tried("student", "bad.one", record_id=stranger.id).status_code == 404
    assert account(db, "bad.one") is None


def test_who_may_register_whom(as_user, db):
    p, admin, boss = as_user("principal"), as_user("school_admin"), as_user("superadmin")
    head = person("principal", "reg.head", employee_no="R-P1", position="Principal")
    assert p.post("/api/register", json=head).status_code == 403
    assert p.post("/api/r/users", json={"username": "reg.head", "full_name": "x", "role": "principal"}).status_code == 403
    assert admin.post("/api/register", json=head).status_code == 201
    office = person("school_admin", "reg.admin")
    assert p.post("/api/register", json=office).status_code == admin.post("/api/register", json=office).status_code == 403
    assert boss.post("/api/register", json=office).status_code == 400  # no school chosen
    school = str(db.scalar(select(m.School.id).where(m.School.code == "DEMO")))
    assert boss.post("/api/register", json=office, headers={"x-school-id": school}).status_code == 201
    assert boss.get("/api/register/children", headers={"x-school-id": school}).json()
    for role in ("teacher", "vice_principal", "receptionist", "parent"):
        assert as_user(role).post("/api/register", json=person("student", "x.y")).status_code == 403
        assert as_user(role).get("/api/register/children").status_code == 403
    uid = account(db, "reg.admin").id
    assert p.put(f"/api/users/{uid}/password", json={"password": PW}).status_code == 403


def test_register_someone_already_in_the_lists(as_user, db):
    p = as_user("principal")
    pupil = p.get("/api/register/students?q=S0009").json()
    assert [x["label"] for x in pupil] == ["Om Kulkarni (S0009)"]
    body = {"role": "student", "username": "Om.K", "record_id": pupil[0]["id"]}
    assert p.post("/api/register", json=body | {"admission_no": "NEW"}).status_code == 422
    assert p.post("/api/register", json=body).status_code == 201
    user = account(db, "om.k")
    assert user.full_name == "Om Kulkarni" and db.get(m.Student, pupil[0]["id"]).user_id == user.id
    assert p.get("/api/register/students?q=S0009").json() == []
    assert p.post("/api/register", json=body | {"username": "om.two"}).status_code == 409
