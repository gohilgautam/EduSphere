"""Leave, messages, meetings, consent, quizzes and the other features for teachers, parents and students."""
from datetime import date, timedelta

import pytest
from sqlalchemy import select

from app import models as m


def ok(r, code=200):
    assert r.status_code == code, r.text
    return r.json() if r.content else None


@pytest.fixture(scope="module")
def world(as_user, first):
    """The demo school has one teacher, who leads Grade 5 A and teaches it three subjects."""
    admin = as_user("school_admin")
    five, six = (first(admin, "sections", name=n) for n in ("Grade 5 A", "Grade 6 A"))
    return {"five": five["id"], "six": six["id"], "maths": first(admin, "subjects", code="MAT")["id"],
            "aarav": first(admin, "students", full_name="Aarav Sharma")["id"],
            "diya": first(admin, "students", full_name="Diya Sharma")["id"],
            "kabir": first(admin, "students", full_name="Kabir Singh")["id"],
            "outsider": first(admin, "students", section_id=six["id"])["id"],
            "today": date.fromisoformat(ok(admin.get("/api/meta"))["today"])}


def titles(client):
    return [x["title"] for x in ok(client.get("/api/inbox"))]


def test_student_leave(as_user, first, world):
    p, t, s = as_user("parent"), as_user("teacher"), as_user("student")
    day = str(world["today"])
    body = {"student_id": world["aarav"], "start_date": day, "end_date": day, "reason": "Fever"}
    assert p.post("/api/r/student_leaves", json=body | {"student_id": world["kabir"]}).status_code == 403
    assert p.post("/api/r/student_leaves", json={k: v for k, v in body.items() if k != "student_id"}).status_code == 422
    assert p.post("/api/r/student_leaves", json=body | {"end_date": "2020-01-01"}).status_code == 422
    assert s.post("/api/r/student_leaves", json=body).status_code == 403
    row = ok(p.post("/api/r/student_leaves", json=body), 201)
    assert row["status"] == "pending" and "Leave request for Aarav Sharma" in titles(t)
    assert p.post(f"/api/r/student_leaves/{row['id']}/approve").status_code == 403
    assert any(x["module"] == "student_leave" for x in ok(t.get("/api/todo")))
    url = f"/api/attendance/student?date={day}&section_id={world['five']}"
    roll = {"date": day, "section_id": world["five"], "entries": [{"id": world["aarav"], "status": "absent"}]}
    ok(t.put("/api/attendance/student", json=roll))
    ok(t.post(f"/api/r/student_leaves/{row['id']}/approve"))
    mine = next(x for x in ok(t.get(url)) if x["id"] == world["aarav"])
    assert mine["status"] == "excused" and mine["on_leave"]
    assert "Leave approved for Aarav Sharma" in titles(p)
    assert p.delete(f"/api/r/student_leaves/{row['id']}").status_code == 409


def test_absence_alerts_once_and_only_for_today(as_user, world):
    p, t = as_user("parent"), as_user("teacher")
    day, name = str(world["today"]), "Diya Sharma was marked absent today"
    roll = {"date": day, "section_id": world["five"], "entries": [{"id": world["diya"], "status": "absent"}]}
    ok(t.put("/api/attendance/student", json=roll))
    ok(t.put("/api/attendance/student", json=roll))
    assert titles(p).count(name) == 1
    ok(t.put("/api/attendance/student", json=roll | {"entries": [{"id": world["diya"], "status": "present"}]}))
    assert "Diya Sharma was marked present today" in titles(p)
    before = len(titles(p))
    past = str(world["today"] - timedelta(days=40))
    ok(t.put("/api/attendance/student", json=roll | {"date": past}))
    assert len(titles(p)) == before


def test_absence_email_goes_to_confirmed_addresses_only(as_user, world, db, monkeypatch):
    from app.features.attendance import routes as attendance
    from app.core.config import get_settings
    sent = []
    monkeypatch.setattr(attendance, "try_send", lambda *a: sent.append(a))
    cfg = get_settings()
    monkeypatch.setattr(cfg, "resend_api_key", "k")
    monkeypatch.setattr(cfg, "email_from", "school@example.com")
    parent = db.scalar(select(m.User).where(m.User.username == "demo.parent"))
    parent.email, parent.email_verified_at = "kavita@example.com", None
    db.commit()
    t = as_user("teacher")
    roll = {"date": str(world["today"]), "section_id": world["five"]}
    ok(t.put("/api/attendance/student", json=roll | {"entries": [{"id": world["diya"], "status": "absent"}]}))
    assert sent == []
    parent.email_verified_at = m.now()
    db.commit()
    ok(t.put("/api/attendance/student", json=roll | {"entries": [{"id": world["diya"], "status": "late"}]}))
    assert [(a[0], a[1]) for a in sent] == [("email", "kavita@example.com")]


def test_messages_stay_between_connected_people(as_user, world, db):
    p, t, s = as_user("parent"), as_user("teacher"), as_user("student")
    teacher = next(c for c in ok(p.get("/api/chat")) if c["name"] == "Priya Nair")
    assert "Mathematics" in teacher["about"] and "Class teacher" in teacher["about"]
    ok(p.post(f"/api/chat/{teacher['id']}", json={"body": "Hello"}), 201)
    parent = next(c for c in ok(t.get("/api/chat")) if c["name"] == "Kavita Sharma")
    assert parent["unread"] == 1 and "Parent of Aarav Sharma" in parent["about"]
    assert ok(t.get("/api/meta"))["unread_chats"] == 1
    assert ok(t.get(f"/api/chat/{parent['id']}"))[-1]["body"] == "Hello"
    assert ok(t.get("/api/meta"))["unread_chats"] == 0
    assert not any(x["body"] == "Hello" for x in ok(s.get(f"/api/chat/{teacher['id']}")))
    principal = db.scalar(select(m.User.id).where(m.User.username == "demo.principal"))
    assert p.post(f"/api/chat/{principal}", json={"body": "x"}).status_code == 403
    assert p.post(f"/api/chat/{teacher['id']}", json={"body": "  "}).status_code == 422
    assert as_user("school_admin").get("/api/chat").status_code == 403
    assert ok(t.post(f"/api/chat/class/{world['five']}", json={"body": "Trip", "to": "parents"}), 201)["people"] == 1
    assert t.post(f"/api/chat/class/{world['six']}", json={"body": "Trip"}).status_code == 404
    assert p.post(f"/api/chat/class/{world['five']}", json={"body": "Trip"}).status_code == 403


def test_meetings(as_user, world):
    p, t = as_user("parent"), as_user("teacher")
    day = str(world["today"] + timedelta(days=3))
    body = {"date": day, "start_time": "15:00", "end_time": "15:50", "minutes": 20, "place": "Room 101"}
    assert p.post("/api/meetings/open", json=body).status_code == 403
    assert ok(t.post("/api/meetings/open", json=body), 201)["created"] == 2
    assert t.post("/api/meetings/open", json=body).status_code == 409
    assert t.post("/api/meetings/open", json=body | {"date": "2020-01-01"}).status_code == 422
    a, b = ok(p.get("/api/r/meeting_slots"))["items"]
    assert p.post(f"/api/meetings/{a['id']}/book", json={}).status_code == 422
    assert p.post(f"/api/meetings/{a['id']}/book", json={"student_id": world["kabir"]}).status_code == 422
    ok(p.post(f"/api/meetings/{a['id']}/book", json={"student_id": world["aarav"], "topic": "Reading"}))
    assert p.post(f"/api/meetings/{a['id']}/book", json={"student_id": world["diya"]}).status_code == 409
    assert "Meeting booked about Aarav Sharma" in titles(t)
    assert t.delete(f"/api/r/meeting_slots/{a['id']}").status_code == 409
    ok(p.post(f"/api/meetings/{a['id']}/cancel"))
    assert "Meeting about Aarav Sharma was cancelled" in titles(t)
    assert p.delete(f"/api/r/meeting_slots/{a['id']}").status_code == 403
    ok(t.delete(f"/api/r/meeting_slots/{a['id']}"), 204)


def test_consent(as_user, world):
    p, t, admin = as_user("parent"), as_user("teacher"), as_user("school_admin")
    form = {"title": "Zoo trip", "details": "Bus at 8", "due_on": str(world["today"])}
    assert t.post("/api/r/consent_forms", json=form).status_code == 422
    assert t.post("/api/r/consent_forms", json=form | {"section_id": world["six"]}).status_code == 403
    assert p.post("/api/r/consent_forms", json=form).status_code == 403
    row = ok(t.post("/api/r/consent_forms", json=form | {"section_id": world["five"]}), 201)
    school = ok(admin.post("/api/r/consent_forms", json=form | {"title": "Photos"}), 201)
    assert t.delete(f"/api/r/consent_forms/{school['id']}").status_code == 403
    assert "Please sign: Zoo trip" in titles(p)
    assert len([f for f in ok(p.get("/api/consent")) if f["title"] == "Zoo trip"]) == 2
    url = f"/api/consent/{row['id']}"
    sign = {"student_id": world["aarav"], "answer": "agreed", "signed_name": "Kavita Sharma"}
    assert p.post(url + "/reply", json=sign | {"student_id": world["kabir"]}).status_code == 404
    ok(p.post(url + "/reply", json=sign))
    ok(p.post(url + "/reply", json=sign | {"answer": "declined"}))
    answers = {r["id"]: r["answer"] for r in ok(t.get(url + "/replies"))}
    assert answers[world["aarav"]] == "declined" and answers[world["kabir"]] is None
    assert p.get(url + "/replies").status_code == 403
    ok(t.patch(f"/api/r/consent_forms/{row['id']}", json={"due_on": "2020-01-01"}))
    assert p.post(url + "/reply", json=sign).status_code == 409


def test_complaints(as_user):
    p, principal = as_user("parent"), as_user("principal")
    row = ok(p.post("/api/r/complaints", json={"subject": "Bus late", "details": "Twice"}), 201)
    assert p.post("/api/r/complaints", json={"subject": "x", "details": "y", "status": "resolved"}).status_code == 422
    assert as_user("teacher").get("/api/r/complaints").status_code == 403
    assert p.post(f"/api/complaints/{row['id']}/answer", json={"status": "resolved"}).status_code == 403
    ok(principal.post(f"/api/complaints/{row['id']}/answer", json={"status": "resolved", "reply": "Fixed"}))
    assert ok(p.get(f"/api/r/complaints/{row['id']}"))["reply"] == "Fixed"


def test_health_records(as_user, world):
    p, t = as_user("parent"), as_user("teacher")
    body = {"student_id": world["aarav"], "allergies": "Peanuts", "emergency_name": "K", "emergency_phone": "1"}
    row = ok(p.post("/api/r/health_records", json=body), 201)
    assert p.post("/api/r/health_records", json=body).status_code == 409
    assert p.post("/api/r/health_records", json=body | {"student_id": world["kabir"]}).status_code == 403
    assert p.patch(f"/api/r/health_records/{row['id']}", json={"student_id": world["kabir"]}).status_code == 403
    assert ok(t.get("/api/r/health_records"))["items"][0]["allergies"] == "Peanuts"
    assert t.patch(f"/api/r/health_records/{row['id']}", json={"allergies": ""}).status_code == 403
    assert as_user("librarian").get("/api/r/health_records").status_code == 403


def test_quiz_from_bank_to_result(as_user, world, db):
    t, s, p = as_user("teacher"), as_user("student"), as_user("parent")
    base = {"subject_id": world["maths"], "option_a": "3", "option_b": "4", "marks": 2}
    q1 = ok(t.post("/api/r/questions", json=base | {"question": "2+2?", "answer": "b"}), 201)["id"]
    q2 = ok(t.post("/api/r/questions", json=base | {"question": "1+2?", "answer": "a"}), 201)["id"]
    essay = ok(t.post("/api/r/questions", json={"subject_id": world["maths"], "question": "Why?", "kind": "written"}),
               201)["id"]
    assert t.post("/api/r/questions", json=base | {"question": "x", "answer": "c"}).status_code == 422
    assert s.get("/api/r/questions").status_code == 403
    now = m.now()
    quiz = {"title": "Sums", "section_id": world["five"], "subject_id": world["maths"], "minutes": 10,
            "opens_at": str(now - timedelta(hours=1)), "closes_at": str(now + timedelta(hours=1))}
    assert t.post("/api/r/quizzes", json=quiz | {"section_id": world["six"]}).status_code == 403
    qid = ok(t.post("/api/r/quizzes", json=quiz), 201)["id"]
    url = f"/api/quizzes/{qid}"
    assert t.post(url + "/publish").status_code == 422
    assert t.put(url + "/questions", json={"ids": [essay]}).status_code == 422
    assert ok(t.put(url + "/questions", json={"ids": [q1, q2]}))["marks"] == 4
    assert s.post(url + "/start").status_code == 404
    ok(t.post(url + "/publish"))
    assert t.put(url + "/questions", json={"ids": [q1]}).status_code == 409
    assert "New quiz: Sums" in titles(s)
    assert s.get(url + "/questions").status_code == 403
    begun = ok(s.post(url + "/start"))
    assert len(begun["questions"]) == 2 and "answer" not in begun["questions"][0]
    ok(s.put(url + "/answers", json={"answers": {str(q1): "b"}}))
    assert ok(s.post(url + "/start"))["answers"] == {str(q1): "b"}
    assert ok(s.put(url + "/answers", json={"answers": {str(q1): "b", str(q2): "b"}, "finish": True}))["score"] == 2
    assert s.post(url + "/start").status_code == 409
    assert s.put(url + "/answers", json={"answers": {}}).status_code == 409
    result = ok(s.get(url + "/result"))
    assert (result["score"], result["out_of"], result["questions"]) == (2, 4, [])
    assert t.patch(f"/api/r/questions/{q1}", json={"answer": "a"}).status_code == 409
    assert next(r for r in ok(t.get(url + "/results")) if r["id"] == world["aarav"])["score"] == 2
    assert t.delete(f"/api/r/quizzes/{qid}").status_code == 409
    assert p.get("/api/r/quizzes").status_code == 403
    row = db.get(m.Quiz, qid)
    row.closes_at = m.now()
    db.commit()
    assert len(ok(s.get(url + "/result"))["questions"]) == 2


def test_quiz_time_limit(as_user, world, db):
    t, s = as_user("teacher"), as_user("student")
    q = ok(t.post("/api/r/questions", json={"subject_id": world["maths"], "question": "5?", "option_a": "5",
                                            "option_b": "6", "answer": "a"}), 201)["id"]
    now = m.now()
    qid = ok(t.post("/api/r/quizzes", json={
        "title": "Fast", "section_id": world["five"], "subject_id": world["maths"], "minutes": 1,
        "opens_at": str(now - timedelta(hours=1)), "closes_at": str(now + timedelta(hours=1))}), 201)["id"]
    url = f"/api/quizzes/{qid}"
    ok(t.put(url + "/questions", json={"ids": [q]}))
    ok(t.post(url + "/publish"))
    ok(s.post(url + "/start"))
    a = db.scalar(select(m.QuizAttempt).where(m.QuizAttempt.quiz_id == qid))
    a.started_at = now - timedelta(minutes=5)
    db.commit()
    late = ok(s.put(url + "/answers", json={"answers": {str(q): "a"}, "finish": True}))
    assert late == {"finished": True, "score": 0, "out_of": 1}


def test_paper_questions_and_reused_homework(as_user, first, world):
    t = as_user("teacher")
    paper = next(x for x in ok(t.get("/api/r/exam_papers"))["items"] if x["subject_id"] == world["maths"])
    data = ok(t.get(f"/api/papers/{paper['id']}/questions"))
    ok(t.put(f"/api/papers/{paper['id']}/questions", json={"ids": [data["bank"][0]["id"]]}))
    assert len(ok(t.get(f"/api/papers/{paper['id']}/questions"))["chosen"]) == 1
    assert as_user("student").get(f"/api/papers/{paper['id']}/questions").status_code == 403
    work = first(t, "assignments", title="Fractions worksheet")
    copy = {"section_id": world["five"], "due_at": "2099-01-01T09:00:00Z"}
    new = ok(t.post(f"/api/assignments/{work['id']}/copy", json=copy), 201)
    assert new["id"] != work["id"] and new["instructions"] == work["instructions"]
    assert t.post(f"/api/assignments/{work['id']}/copy", json=copy | {"section_id": world["six"]}).status_code == 404


def test_behavior_badges_and_remarks(as_user, first, world):
    t, p, s, principal = as_user("teacher"), as_user("parent"), as_user("student"), as_user("principal")
    note = {"student_id": world["aarav"], "note": "Private note", "kind": "concern", "shared": False}
    ok(t.post("/api/r/behavior_notes", json=note), 201)
    ok(t.post("/api/r/behavior_notes", json=note | {"note": "Kind to others", "shared": True, "kind": "praise"}), 201)
    assert [n["note"] for n in ok(p.get("/api/r/behavior_notes"))["items"]] == ["Kind to others"]
    assert t.post("/api/r/behavior_notes", json=note | {"student_id": world["outsider"]}).status_code == 403
    other = ok(principal.post("/api/r/behavior_notes", json=note), 201)
    assert t.patch(f"/api/r/behavior_notes/{other['id']}", json={"note": "x"}).status_code == 403
    ok(t.post("/api/r/achievements", json={"student_id": world["aarav"], "title": "Chess winner"}), 201)
    assert "Chess winner" in [b["title"] for b in ok(s.get(f"/api/badges/{world['aarav']}"))]
    assert s.get(f"/api/badges/{world['kabir']}").status_code == 404
    exam = first(t, "exams")
    remark = {"student_id": world["aarav"], "exam_id": exam["id"], "remark": "Good progress"}
    ok(t.post("/api/r/report_remarks", json=remark), 201)
    assert t.post("/api/r/report_remarks", json=remark).status_code == 409
    card = ok(p.get(f"/api/report-card/{world['aarav']}"))
    assert card["exams"][0]["remarks"][0]["text"] == "Good progress"


def test_students_who_need_help(as_user, world, db):
    t = as_user("teacher")
    for back in range(1, 31):
        day = world["today"] - timedelta(days=back)
        row = db.scalar(select(m.StudentAttendance).where(m.StudentAttendance.student_id == world["kabir"],
                                                          m.StudentAttendance.date == day))
        if row:
            row.status = "absent"
    db.commit()
    rows = ok(t.get("/api/support"))
    assert next(r for r in rows if r["id"] == world["kabir"])["low_attendance"]
    assert world["outsider"] not in [r["id"] for r in rows]
    assert as_user("parent").get("/api/support").status_code == 403


def test_lesson_plans(as_user, world):
    t = as_user("teacher")
    plan = {"topic": "Decimals", "section_id": world["five"], "subject_id": world["maths"], "week_start": "2020-01-06"}
    ok(t.post("/api/r/lesson_plans", json=plan), 201)
    ok(t.post("/api/r/lesson_plans", json=plan | {"topic": "Shapes", "status": "completed"}), 201)
    assert t.post("/api/r/lesson_plans", json=plan | {"section_id": world["six"]}).status_code == 403
    row = ok(t.get("/api/syllabus"))[0]
    assert (row["planned"], row["completed"], row["behind"]) == (2, 1, 1)


def test_cover_for_an_absent_teacher(as_user, first, world, db):
    admin, t = as_user("school_admin"), as_user("teacher")
    day = world["today"] + timedelta(days=1)
    while day.weekday() == 6:
        day += timedelta(days=1)
    assert ok(admin.get(f"/api/cover?day={day}")) == []
    absent = first(admin, "staff", full_name="Priya Nair")
    db.add(m.StaffAttendance(school_id=absent["school_id"], staff_id=absent["id"], date=day, status="leave"))
    user = m.User(username="spare", full_name="Spare Teacher", role="teacher", school_id=absent["school_id"],
                  status="active")
    db.add(user)
    db.flush()
    spare = m.Staff(school_id=absent["school_id"], employee_no="E900", full_name="Spare Teacher", position="Teacher",
                    status="active", user_id=user.id)
    db.add(spare)
    db.commit()
    lessons = ok(admin.get(f"/api/cover?day={day}"))
    assert len(lessons) == 3 and [f["id"] for f in lessons[0]["free"]] == [spare.id]
    body = {"slot_id": lessons[0]["id"], "date": str(day), "staff_id": spare.id}
    assert admin.put("/api/cover", json=body | {"staff_id": absent["id"]}).status_code == 409
    assert t.put("/api/cover", json=body).status_code == 403
    ok(admin.put("/api/cover", json=body))
    assert any(x["title"].startswith("Please cover") for x in ok(as_user("spare").get("/api/inbox")))
    assert ok(as_user("spare").get("/api/todo"))[0]["text"] == "lessons to cover this week"
    ok(admin.put("/api/cover", json=body | {"staff_id": None}))
    assert ok(admin.get(f"/api/cover?day={day}"))[0]["cover_id"] is None


def test_doubts_and_planner(as_user, world):
    s, t = as_user("student"), as_user("teacher")
    row = ok(s.post("/api/r/doubts", json={"question": "Why?", "subject_id": world["maths"]}), 201)
    assert row["section_id"] == world["five"] and row["status"] == "open"
    assert t.post("/api/r/doubts", json={"question": "x", "subject_id": world["maths"]}).status_code == 403
    ok(t.post(f"/api/doubts/{row['id']}/answer", json={"answer": "Because"}))
    assert ok(s.get(f"/api/r/doubts/{row['id']}"))["answer"] == "Because"
    assert "Your question was answered" in titles(s)
    task = {"title": "Revise", "due_on": str(world["today"] + timedelta(days=9)), "remind_on": str(world["today"])}
    ok(s.post("/api/r/study_tasks", json=task), 201)
    later = ok(s.post("/api/r/study_tasks", json=task | {"title": "Later", "remind_on": None}), 201)
    plan = {i["title"]: i for i in ok(s.get("/api/planner"))}
    assert plan["Revise"]["remind"] and not plan["Later"]["remind"] and "Fractions worksheet" in plan
    ok(s.patch(f"/api/r/study_tasks/{later['id']}", json={"done": True}))
    assert as_user("parent").get("/api/r/study_tasks").status_code == 403
    assert "Mathematics" in {o["label"] for o in ok(s.get("/api/my/subjects/options"))}


def test_reserving_a_book(as_user, first, world):
    s, lib = as_user("student"), as_user("librarian")
    book = ok(lib.post("/api/r/books", json={"title": "Rare", "copies": 1}), 201)["id"]
    assert s.post("/api/r/book_reservations", json={"book_id": book}).status_code == 409
    due = str(world["today"] + timedelta(days=7))
    loan = ok(lib.post("/api/r/loans", json={"book_id": book, "student_id": world["kabir"], "due_on": due}), 201)["id"]
    hold = ok(s.post("/api/r/book_reservations", json={"book_id": book}), 201)
    assert hold["status"] == "waiting" and hold["student_id"] == world["aarav"]
    assert s.post("/api/r/book_reservations", json={"book_id": book}).status_code == 409
    ok(lib.post(f"/api/loans/{loan}/return"))
    assert "Your book is ready: Rare" in titles(s)
    again = {"book_id": book, "student_id": world["kabir"], "due_on": due}
    assert lib.post("/api/r/loans", json=again).status_code == 409
    ok(lib.post("/api/r/loans", json=again | {"student_id": world["aarav"]}), 201)
    assert ok(s.get(f"/api/r/book_reservations/{hold['id']}"))["status"] == "collected"
    assert s.post(f"/api/reservations/{hold['id']}/cancel").status_code == 409


def test_clubs_and_events(as_user, world):
    s, admin = as_user("student"), as_user("school_admin")
    club = ok(admin.post("/api/r/clubs", json={"name": "Chess", "places": 1}), 201)["id"]
    assert s.post("/api/r/clubs", json={"name": "Mine"}).status_code == 403
    ok(s.post(f"/api/activities/clubs/{club}/join"))
    ok(s.post(f"/api/activities/clubs/{club}/join"))
    seen = next(c for c in ok(s.get("/api/activities"))["clubs"] if c["id"] == club)
    assert seen["joined"] and seen["left"] == 0 and seen["members"] == 1
    ok(s.post(f"/api/activities/clubs/{club}/leave"))
    event = {"title": "Race", "starts_at": "2099-01-01T09:00:00Z"}
    closed = ok(admin.post("/api/r/events", json=event), 201)["id"]
    assert s.post(f"/api/activities/events/{closed}/join").status_code == 409
    opened = ok(admin.post("/api/r/events", json=event | {"signup": True}), 201)["id"]
    ok(s.post(f"/api/activities/events/{opened}/join"))
    assert ok(admin.get("/api/r/event_signups"))["total"] == 1
    ok(admin.delete(f"/api/r/events/{opened}"), 204)


def test_certificate_request_and_id_card(as_user, world):
    s, admin = as_user("student"), as_user("school_admin")
    row = ok(s.post("/api/r/certificate_requests", json={"kind": "enrollment certificate"}), 201)
    assert s.post("/api/r/certificate_requests", json={"kind": "enrollment certificate"}).status_code == 409
    assert s.post("/api/r/certificates", json={"kind": "id card", "student_id": world["aarav"]}).status_code == 403
    done = ok(admin.post(f"/api/r/certificate_requests/{row['id']}/approve"))
    assert done["status"] == "issued" and done["certificate_id"]
    assert done["certificate_id"] in [c["id"] for c in ok(s.get("/api/r/certificates"))["items"]]
    card = ok(s.get("/api/id-card"))
    assert card["name"] == "Aarav Sharma" and card["qr"].startswith("data:image/svg+xml")
    from app.features.certificates.routes import _seal
    code = f"{world['aarav']}-{_seal(world['aarav'])}"
    assert ok(admin.get(f"/api/id-card/{code}"))["status"] == "active"
    assert admin.get(f"/api/id-card/{world['kabir']}-{_seal(world['aarav'])}").status_code == 404
    assert as_user("schooladmin").get(f"/api/id-card/{code}").status_code == 404
    assert s.get(f"/api/id-card/{code}").status_code == 403


def test_waiting_lists_load_for_everyone(as_user):
    for role in m.ROLES[1:]:
        ok(as_user(role).get("/api/todo"))
