import hashlib
import hmac
from datetime import date, timedelta

import pytest
from sqlalchemy import select

from app import models as m
from app.features.backup import service as backup


def ok(r, code=200):
    assert r.status_code == code, r.text
    return r.json() if r.content else None


def test_marks_go_from_teacher_to_principal_to_student(as_user, first):
    t, p, s = as_user("teacher"), as_user("principal"), as_user("student")
    paper = first(t, "exam_papers", status="draft")
    url = f"/api/papers/{paper['id']}"
    rows = ok(t.get(url + "/marks"))["students"]
    entries = [{"id": x["id"], "marks": 80} for x in rows]
    assert t.put(url + "/marks", json={"entries": [entries[0] | {"marks": 101}]}).status_code == 422
    assert t.put(url + "/marks", json={"entries": entries[:1], "submit": True}).status_code == 422
    ok(t.put(url + "/marks", json={"entries": entries, "submit": True}))
    assert t.put(url + "/marks", json={"entries": entries}).status_code == 409
    assert t.post(f"/api/r/exam_papers/{paper['id']}/approve").status_code == 403
    assert p.post(url + "/publish").status_code == 409
    me = ok(s.get("/api/portal"))["children"][0]["id"]
    before = len(ok(s.get(f"/api/report-card/{me}"))["exams"][0]["subjects"])
    ok(p.post(f"/api/r/exam_papers/{paper['id']}/approve"))
    assert len(ok(s.get(f"/api/report-card/{me}"))["exams"][0]["subjects"]) == before
    ok(p.post(url + "/publish"))
    card = ok(s.get(f"/api/report-card/{me}"))["exams"][0]
    assert len(card["subjects"]) == before + 1 and card["out_of"] == 300
    assert s.get(url + "/marks").status_code == 403
    assert {x["student_id"] for x in ok(s.get("/api/r/marks"))["items"]} == {me}


def test_timetable_conflicts(as_user, first):
    a = as_user("school_admin")
    slot = first(a, "timetable_slots", weekday="Monday")
    six = first(a, "sections", name="Grade 6 A")
    body = {"section_id": six["id"], "subject_id": slot["subject_id"], "weekday": "Monday",
            "start_time": "09:30", "end_time": "09:50"}
    r = a.post("/api/r/timetable_slots", json=body | {"room_id": slot["room_id"]})
    assert r.status_code == 409 and "room" in r.text
    assert a.post("/api/r/timetable_slots", json=body | {"staff_id": slot["staff_id"]}).status_code == 409
    new = ok(a.post("/api/r/timetable_slots", json=body), 201)
    r = a.patch(f"/api/r/timetable_slots/{new['id']}", json={"room_id": slot["room_id"]})
    assert r.status_code == 409
    assert a.patch(f"/api/r/timetable_slots/{new['id']}", json={"end_time": "09:00"}).status_code == 422


def test_admission_to_enrollment_to_promotion(as_user, first):
    a, p = as_user("receptionist"), as_user("principal")
    app = ok(a.post("/api/r/applications", json={"applicant_name": "Nia", "guardian_name": "G",
                                                 "guardian_phone": "1"}), 201)
    admin = as_user("school_admin")
    five, six = (first(admin, "sections", name=n) for n in ("Grade 5 A", "Grade 6 A"))
    enroll = {"section_id": five["id"], "admission_no": "N1"}
    assert a.post(f"/api/applications/{app['id']}/enroll", json=enroll).status_code == 409
    ok(p.post(f"/api/r/applications/{app['id']}/approve"))
    sid = ok(a.post(f"/api/applications/{app['id']}/enroll", json=enroll), 201)["id"]
    ok(admin.post("/api/students/move", json={"kind": "promotion", "student_ids": [sid], "to_section_id": six["id"]}))
    assert ok(admin.get(f"/api/r/students/{sid}"))["section_id"] == six["id"]
    ok(admin.post("/api/students/move", json={"kind": "transfer", "student_ids": [sid]}))
    history = ok(admin.get(f"/api/r/student_movements?student_id={sid}"))
    assert history["total"] == 2 and ok(admin.get(f"/api/r/students/{sid}"))["status"] == "transferred"


def test_fees(as_user, first):
    acc, parent = as_user("accountant"), as_user("parent")
    inv = first(parent, "invoices")
    pay = {"amount": 5000, "method": "cash"}
    assert parent.post(f"/api/invoices/{inv['id']}/pay", json=pay).status_code == 403
    assert acc.post(f"/api/invoices/{inv['id']}/pay", json=pay | {"amount": 99999}).status_code == 422
    r = ok(acc.post(f"/api/invoices/{inv['id']}/pay", json=pay), 201)
    now = ok(parent.get(f"/api/r/invoices/{inv['id']}"))
    assert now["status"] == "part paid" and now["paid"] == 5000
    assert acc.patch(f"/api/r/invoices/{inv['id']}", json={"discount": 8000}).status_code == 422
    assert acc.patch(f"/api/r/invoices/{inv['id']}", json={"paid": 0}).status_code == 422
    ok(acc.patch(f"/api/r/invoices/{inv['id']}", json={"discount": 7000}))
    assert ok(parent.get(f"/api/r/invoices/{inv['id']}"))["status"] == "paid"
    assert ok(parent.get(f"/api/print/payments/{r['id']}"))["number"] == r["receipt_no"]
    today = date.today()
    st = ok(acc.get(f"/api/accounting/statement?start={today - timedelta(days=2)}&end={today + timedelta(days=2)}"))
    assert st["income"][0]["amount"] == 5000 and st["net"] == 5000 - 8400
    assert acc.delete(f"/api/r/invoices/{inv['id']}").status_code == 409


def test_online_payment_needs_a_valid_signature(as_user, db, monkeypatch):
    from app.features.payments import routes as payments
    parent = as_user("parent")
    monkeypatch.setattr(payments, "_razorpay", lambda method, path, **k: {"id": "order_1", "amount": 1, "currency": "INR"}
                        if method == "POST" else {"items": []})
    inv = next(i for i in ok(parent.get("/api/r/invoices"))["items"] if i["paid"] == 0)
    pid = ok(parent.post(f"/api/invoices/{inv['id']}/checkout"))["payment_id"]
    url = f"/api/payments/{pid}/confirm"
    assert parent.post(url, json={"razorpay_payment_id": "p", "razorpay_signature": "bad"}).status_code == 409
    assert parent.post(url, json={}).status_code == 409
    sig = hmac.new(b"rzp", b"order_1|p", hashlib.sha256).hexdigest()
    for _ in range(2):  # confirming twice must not count twice
        ok(parent.post(url, json={"razorpay_payment_id": "p", "razorpay_signature": sig}))
    now = ok(parent.get(f"/api/r/invoices/{inv['id']}"))
    assert now["status"] == "paid" and now["paid"] == inv["amount"]


def test_leave_and_payroll(as_user, first):
    t, p, acc, admin = (as_user(r) for r in ("teacher", "principal", "accountant", "school_admin"))
    me = first(admin, "staff", full_name="Priya Nair")
    other = first(admin, "staff", full_name="Dev Patel")
    start = date.today().replace(day=1)
    body = {"staff_id": me["id"], "kind": "unpaid", "start_date": str(start), "end_date": str(start + timedelta(1))}
    assert t.post("/api/r/leave_requests", json=body | {"staff_id": other["id"]}).status_code == 422
    allowance = {"staff_id": me["id"], "year": 2040, "kind": "sick", "days": 300}
    assert t.post("/api/r/leave_balances", json=allowance).status_code == 403
    ok(admin.post("/api/r/leave_balances", json=allowance), 201)
    assert t.post("/api/r/leave_requests", json=body | {"kind": "casual", "end_date": str(start + timedelta(20))}
                  ).status_code == 422
    del body["staff_id"]  # defaults to the person asking
    req = ok(t.post("/api/r/leave_requests", json=body), 201)
    assert req["staff_id"] == me["id"]
    assert t.post(f"/api/r/leave_requests/{req['id']}/approve").status_code == 403
    ok(p.post(f"/api/r/leave_requests/{req['id']}/approve"))
    month = f"{start:%Y-%m}"
    assert p.post("/api/payroll/run", json={"month": month}).status_code == 403
    assert ok(acc.post("/api/payroll/run", json={"month": month}))["created"] == 9
    assert ok(acc.post("/api/payroll/run", json={"month": month}))["created"] == 0
    slip = first(acc, "payslips", staff_id=me["id"])
    assert slip["unpaid_leave"] > 0
    assert slip["net"] == pytest.approx(slip["basic"] + slip["allowances"] - slip["deductions"] - slip["unpaid_leave"])
    assert acc.post(f"/api/r/payslips/{slip['id']}/approve").status_code == 403
    ok(admin.post(f"/api/r/payslips/{slip['id']}/approve"))
    ok(acc.post(f"/api/payslips/{slip['id']}/pay"))
    assert {x["staff_id"] for x in ok(t.get("/api/r/payslips"))["items"]} == {me["id"]}
    assert ok(t.get(f"/api/print/payslips/{slip['id']}"))["title"].startswith("Payslip")


def test_library_hostel_stock_visitors_gps(as_user, first, anon):
    lib, war, admin, tm = (as_user(r) for r in ("librarian", "hostel_warden", "school_admin", "transport_manager"))
    loan = first(lib, "loans")
    assert ok(lib.post(f"/api/loans/{loan['id']}/return"))["fine"] in (10, 12, 14)  # the school's date can differ from this computer's
    book = first(lib, "books")
    st = [x["id"] for x in ok(admin.get("/api/r/students"))["items"]]
    due = str(date.today() + timedelta(days=7))
    for i in range(2):
        ok(lib.post("/api/r/loans", json={"book_id": book["id"], "student_id": st[i], "due_on": due}), 201)
    assert lib.post("/api/r/loans", json={"book_id": book["id"], "student_id": st[2], "due_on": due}).status_code == 409
    room = first(war, "hostel_rooms")
    taken = first(war, "hostel_allocations")["student_id"]
    free = [x for x in st if x != taken]
    assert war.post("/api/r/hostel_allocations", json={"room_id": room["id"], "student_id": taken}).status_code == 409
    ok(war.post("/api/r/hostel_allocations", json={"room_id": room["id"], "student_id": free[0]}), 201)
    assert war.post("/api/r/hostel_allocations", json={"room_id": room["id"], "student_id": free[1]}).status_code == 409
    item = first(admin, "items")
    assert admin.post("/api/r/stock_movements", json={"item_id": item["id"], "change": -9, "reason": "x"}).status_code == 422
    ok(admin.post("/api/r/stock_movements", json={"item_id": item["id"], "change": 7, "reason": "x"}), 201)
    assert ok(admin.get(f"/api/r/items/{item['id']}"))["quantity"] == item["quantity"] + 7
    v = ok(as_user("receptionist").post("/api/r/visitors", json={"name": "V", "host": "H", "purpose": "P"}), 201)
    assert v["arrived_at"]
    ok(as_user("receptionist").post(f"/api/visitors/{v['id']}/sign-out"))
    ping = {"school_code": "DEMO", "registration_no": "KA01AB1234", "latitude": 12.9, "longitude": 77.6}
    assert anon.post("/api/gps/positions", json=ping, headers={"x-api-key": "no"}).status_code == 401
    ok(anon.post("/api/gps/positions", json=ping, headers={"x-api-key": "gps-key"}), 201)
    assert ok(tm.get("/api/transport/live"))[0]["latitude"] == 12.9
    assert len(ok(as_user("parent").get("/api/transport/live"))) == 1


def test_homework_files_and_grading(as_user, first):
    t, s = as_user("teacher"), as_user("student")
    task = first(s, "assignments", title="Fractions worksheet")
    f = ok(s.post("/api/files", files={"file": ("<b>.html", b"<script>", "text/html")}), 201)
    ok(s.post(f"/api/assignments/{task['id']}/submit", json={"file_id": f["id"]}))
    sub = first(t, "submissions")
    r = t.get(f"/api/files/{f['id']}")
    assert r.status_code == 200 and r.headers["content-disposition"].startswith("attachment")
    assert as_user("librarian").get(f"/api/files/{f['id']}").status_code == 404
    assert as_user("parent").get(f"/api/files/{f['id']}").status_code == 200
    assert t.post(f"/api/submissions/{sub['id']}/grade", json={"marks": 21}).status_code == 422
    ok(t.post(f"/api/submissions/{sub['id']}/grade", json={"marks": 18, "feedback": "Good"}))
    assert s.post(f"/api/assignments/{task['id']}/submit", json={"answer": "x"}).status_code == 409


def test_notifications(as_user):
    p = as_user("principal")
    msg = {"title": "T", "body": "B", "channel": "in_app", "audience": "parents"}
    assert as_user("teacher").post("/api/notifications/send", json=msg).status_code == 403
    ok(p.post("/api/notifications/send", json=msg), 201)
    assert p.post("/api/notifications/send", json=msg | {"channel": "sms"}).status_code == 503
    assert ok(as_user("parent").get("/api/inbox"))[0]["title"] == "T"
    assert ok(as_user("student").get("/api/inbox")) == []


def test_import_and_export(as_user):
    a = as_user("school_admin")
    def send(text):
        return a.post("/api/r/subjects/import", files={"file": ("s.csv", text.encode(), "text/csv")})
    r = send("name,code\nArt,ART\n,BAD\n")
    assert r.status_code == 422 and "Row 3" in r.text
    assert send("name,code\nArt,ART\nArt,ART\n").status_code == 409
    assert ok(a.get("/api/r/subjects?q=Art"))["total"] == 0  # nothing is saved when one row fails
    assert ok(send("name,code\n=cmd(),ART\n"))["created"] == 1
    assert "'=cmd()" in a.get("/api/r/subjects/export").text
    assert as_user("teacher").get("/api/r/subjects/export").status_code == 403


def test_dashboard_and_audit(as_user):
    a = as_user("school_admin")
    d = ok(a.get("/api/dashboard"))
    assert any(s["label"] == "Fees overdue" for s in d["stats"]) and d["attendance"]
    assert ok(a.get("/api/branches/compare"))[0]["branch"] == "Main campus"
    ok(a.post("/api/r/rooms", json={"name": "Lab"}), 201)
    log = ok(a.get("/api/r/audit_logs"))["items"][0]
    assert (log["action"], log["entity"], log["username"]) == ("create", "rooms", "demo.schooladmin")


def test_backup_restores(as_user, db):
    boss = as_user("superadmin")
    blob = boss.post("/api/backup").content
    assert b"Riverside" not in blob
    result = ok(boss.post("/api/backup/verify", files={"file": ("b", blob)}))
    assert result["tables"]["schools"] == 2
    assert boss.post("/api/backup/verify", files={"file": ("b", blob[:-9] + b"tampered!")}).status_code == 422
    assert as_user("school_admin").post("/api/backup").status_code == 403
    n = len(db.scalars(select(m.Student.id)).all())
    db.rollback()
    db.add(m.Room(school_id=db.scalar(select(m.School.id).where(m.School.code == "DEMO")), name="After backup"))
    db.commit()
    backup.restore(blob)
    db.expire_all()
    assert len(db.scalars(select(m.Student.id)).all()) == n
    assert db.scalar(select(m.Room.id).where(m.Room.name == "After backup")) is None
    db.add(m.Room(school_id=db.scalar(select(m.School.id).where(m.School.code == "DEMO")), name="Next"))
    db.commit()  # ids continue after the restored rows
