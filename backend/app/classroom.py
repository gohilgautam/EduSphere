"""Messages, meetings, quizzes and the other shared work of teachers, parents and students."""
import hmac
from datetime import date, datetime, time, timedelta
from typing import Literal

import segno
from fastapi import APIRouter, Depends, HTTPException
from pydantic import BaseModel, Field
from sqlalchemy import case, func, or_, select, update

from . import models as m
from .access import my_staff, my_student_sections, my_students, scoped, taught_students
from .config import get_settings
from .crud import label, with_labels
from .notices import account_of, section_people, tell
from .pictures import photos
from .resources import offer_copies
from .security import Ctx, digest, get_ctx

router = APIRouter()
User = Depends(get_ctx)
FAMILY = ("student", "parent")
GRACE = timedelta(seconds=20)  # for a slow connection when the time runs out


def staff_only(ctx: Ctx):
    if ctx.role in FAMILY:
        raise HTTPException(403, "Your role doesn't have permission to do this.")


def pupil(ctx: Ctx) -> m.Student:
    """The signed-in student's own record."""
    if ctx.role != "student":
        raise HTTPException(403, "Only students can do this.")
    st = ctx.db.scalar(select(m.Student).where(m.Student.user_id == ctx.user.id))
    if st is None:
        raise HTTPException(409, "Your account isn't linked to a student record yet. Ask the school office to link it.")
    return st


# --- Choices for family forms ---------------------------------------------------------------------
@router.get("/my/{what}/options", tags=["app"])
def my_options(what: Literal["students", "subjects"], q: str | None = None, ctx: Ctx = User):
    """A family's own children, or the subjects taught in their classes. They can't open the full lists."""
    if ctx.role not in FAMILY:
        raise HTTPException(403, "This list is for parents and students.")
    if what == "students":
        M, stmt = m.Student, select(m.Student).where(m.Student.id.in_(my_students(ctx)))
    else:
        T = m.TeachingAssignment
        M, stmt = m.Subject, select(m.Subject).where(m.Subject.id.in_(
            select(T.subject_id).where(T.section_id.in_(my_student_sections(ctx)))))
    if q:
        stmt = stmt.where(getattr(M, M.__label__[0]).icontains(q, autoescape=True))
    return [{"id": r.id, "label": label(r)} for r in ctx.db.scalars(stmt.order_by(getattr(M, M.__label__[0])))]


# --- Messages -------------------------------------------------------------------------------------
def _contacts(ctx: Ctx) -> dict[int, dict]:
    """The people this account may write to: a class's families for its teachers, and the reverse."""
    db, St, found = ctx.db, m.Student, {}

    def add(user_id, name, about):
        entry = found.setdefault(user_id, {"id": user_id, "name": name, "about": []})
        if about and about not in entry["about"]:
            entry["about"].append(about)

    if ctx.role == "teacher":
        students = db.execute(select(St.user_id, St.full_name, St.id, m.Section.name).join(
            m.Section, m.Section.id == St.section_id).where(St.id.in_(taught_students(ctx)), St.status == "active"))
        names = {}
        for user_id, name, student_id, section in students:
            names[student_id] = name
            if user_id:
                add(user_id, name, section)
        G = m.Guardian
        for user_id, name, student_id in db.execute(select(m.User.id, m.User.full_name, G.student_id).join(
                m.User, m.User.id == G.user_id).where(G.student_id.in_(names))):
            add(user_id, name, f"Parent of {names[student_id]}")
    elif ctx.role in FAMILY:
        T, S = m.TeachingAssignment, m.Staff
        sections = my_student_sections(ctx)
        for user_id, name, subject in db.execute(select(S.user_id, S.full_name, m.Subject.name).join(
                T, T.staff_id == S.id).join(m.Subject, m.Subject.id == T.subject_id).where(
                T.section_id.in_(sections), S.user_id.is_not(None)).order_by(m.Subject.name)):
            add(user_id, name, subject)
        for user_id, name in db.execute(select(S.user_id, S.full_name).join(
                m.Section, m.Section.class_teacher_id == S.id).where(
                m.Section.id.in_(sections), S.user_id.is_not(None))):
            add(user_id, name, "Class teacher")
    active = set(db.scalars(select(m.User.id).where(m.User.id.in_(found), m.User.status == "active")))
    return {k: v for k, v in found.items() if k in active and k != ctx.user.id}


@router.get("/chat", tags=["messages"])
def chat_list(ctx: Ctx = User):
    """Everyone this person can write to or has written with, newest conversation first."""
    ctx.need("messages")
    C, me = m.ChatMessage, ctx.user.id
    people = {k: v | {"about": ", ".join(v["about"]), "can_write": True} for k, v in _contacts(ctx).items()}
    other = case((C.sender_id == me, C.recipient_id), else_=C.sender_id)
    latest = select(func.max(C.id)).where(or_(C.sender_id == me, C.recipient_id == me)).group_by(other)
    last = {(c.recipient_id if c.sender_id == me else c.sender_id): c
            for c in ctx.db.scalars(select(C).where(C.id.in_(latest)))}
    for user in ctx.db.scalars(select(m.User).where(m.User.id.in_(last.keys() - people.keys()))):
        people[user.id] = {"id": user.id, "name": user.full_name, "about": "", "can_write": False}
    unread = dict(ctx.db.execute(select(C.sender_id, func.count()).where(
        C.recipient_id == me, C.read_at.is_(None)).group_by(C.sender_id)).all())
    faces = photos(ctx.db, people)
    for k, p in people.items():
        p |= {"photo": faces.get(k), "unread": unread.get(k, 0), "last": last[k].body[:120] if k in last else None,
              "at": last[k].created_at if k in last else None}
    return sorted(people.values(), key=lambda p: (-(p["at"].timestamp() if p["at"] else 0), p["name"]))


class ChatText(BaseModel):
    body: str = Field(min_length=1, max_length=4000, pattern=r"\S")


class ClassText(ChatText):
    to: Literal["parents", "students", "both"] = "both"


@router.get("/chat/{user_id}", tags=["messages"])
def chat_read(user_id: int, ctx: Ctx = User):
    ctx.need("messages")
    C, me = m.ChatMessage, ctx.user.id
    rows = ctx.db.scalars(select(C).where(or_((C.sender_id == me) & (C.recipient_id == user_id),
                                              (C.sender_id == user_id) & (C.recipient_id == me)))
                          .order_by(C.id.desc()).limit(200)).all()
    out = [{"id": c.id, "mine": c.sender_id == me, "body": c.body, "at": c.created_at, "read": bool(c.read_at)}
           for c in reversed(rows)]
    if any(c.recipient_id == me and c.read_at is None for c in rows):
        ctx.db.execute(update(C).where(C.sender_id == user_id, C.recipient_id == me, C.read_at.is_(None))
                       .values(read_at=m.now()))
        ctx.db.commit()
    return out


@router.post("/chat/{user_id}", status_code=201, tags=["messages"])
def chat_send(user_id: int, body: ChatText, ctx: Ctx = User):
    ctx.need("messages", "create")
    if user_id not in _contacts(ctx):
        raise HTTPException(403, "You can only write to people connected to your classes.")
    row = m.ChatMessage(school_id=ctx.need_school(), sender_id=ctx.user.id, recipient_id=user_id, body=body.body)
    ctx.db.add(row)
    ctx.db.commit()
    return {"id": row.id}


@router.post("/chat/class/{section_id}", status_code=201, tags=["messages"])
def chat_class(section_id: int, body: ClassText, ctx: Ctx = User):
    """Write to each family in a class separately, so replies stay private."""
    ctx.need("messages", "create")
    if ctx.role != "teacher":
        raise HTTPException(403, "Only teachers can write to a whole class.")
    section = ctx.get(m.Section, section_id)
    people = section_people(ctx.db, ctx.school_id, section.id, parents=body.to != "students",
                            students=body.to != "parents") & _contacts(ctx).keys()
    if not people:
        raise HTTPException(422, "Nobody in this class has an account yet.")
    ctx.db.add_all([m.ChatMessage(school_id=ctx.school_id, sender_id=ctx.user.id, recipient_id=u, body=body.body)
                    for u in people])
    ctx.db.commit()
    return {"people": len(people)}


# --- Parent-teacher meetings ----------------------------------------------------------------------
class OpenTimes(BaseModel):
    date: date
    start_time: time
    end_time: time
    minutes: int = Field(15, ge=5, le=120)
    place: str | None = Field(None, max_length=120)
    staff_id: int | None = None


@router.post("/meetings/open", status_code=201, tags=["meetings"])
def open_times(body: OpenTimes, ctx: Ctx = User):
    """Split a stretch of time into slots that parents can book."""
    staff_only(ctx)
    ctx.need("meetings", "create")
    school_id = ctx.need_school()
    mine = ctx.db.scalar(my_staff(ctx))
    staff_id = body.staff_id or mine
    if staff_id is None:
        raise HTTPException(422, "Choose a staff member.")
    if staff_id != mine:
        if ctx.role == "teacher":
            raise HTTPException(403, "You can only offer your own time.")
        ctx.get(m.Staff, staff_id)
    if body.date < ctx.today:
        raise HTTPException(422, "Choose a day that hasn't passed.")
    at = datetime.combine(body.date, body.start_time.replace(tzinfo=None))
    end, step, M = datetime.combine(body.date, body.end_time.replace(tzinfo=None)), timedelta(minutes=body.minutes), m.MeetingSlot
    if at + step > end:
        raise HTTPException(422, "There isn't room for one meeting between those times.")
    ctx.db.execute(select(m.Staff.id).where(m.Staff.id == staff_id).with_for_update())
    if ctx.db.scalar(select(M.id).where(M.staff_id == staff_id, M.date == body.date, M.start_time < end.time(),
                                        M.end_time > at.time()).limit(1)):
        raise HTTPException(409, "Some of that time is already offered.")
    made = 0
    while at + step <= end:
        ctx.db.add(M(school_id=school_id, staff_id=staff_id, date=body.date, start_time=at.time(),
                     end_time=(at + step).time(), place=body.place))
        at, made = at + step, made + 1
    ctx.db.commit()
    return {"created": made}


class Booking(BaseModel):
    student_id: int | None = None
    topic: str | None = Field(None, max_length=300)


def _when(slot) -> str:
    return f"{slot.date:%d %b %Y}, {slot.start_time:%H:%M}" + (f", {slot.place}" if slot.place else "")


@router.post("/meetings/{slot_id}/book", tags=["meetings"])
def book_time(slot_id: int, body: Booking, ctx: Ctx = User):
    if ctx.role != "parent":
        raise HTTPException(403, "Only parents can book a meeting.")
    ctx.need("meetings", "create")
    slot = ctx.get(m.MeetingSlot, slot_id, lock=True)
    if slot.student_id:
        raise HTTPException(409, "This time has just been booked. Choose another.")
    if datetime.combine(slot.date, slot.start_time, ctx.now_local.tzinfo) <= ctx.now_local:
        raise HTTPException(409, "This time has passed.")
    children = ctx.db.scalars(select(m.Student).where(m.Student.id.in_(my_students(ctx)))).all()
    child = next((c for c in children if c.id == body.student_id), children[0] if len(children) == 1 else None)
    if child is None:
        raise HTTPException(422, "Choose which child the meeting is about.")
    taught = select(m.TeachingAssignment.id).where(m.TeachingAssignment.staff_id == slot.staff_id,
                                                   m.TeachingAssignment.section_id == child.section_id)
    leads = select(m.Section.id).where(m.Section.id == child.section_id, m.Section.class_teacher_id == slot.staff_id)
    if ctx.db.scalar(taught.limit(1)) is None and ctx.db.scalar(leads) is None:
        raise HTTPException(422, f"This teacher doesn't teach {child.full_name}.")
    slot.student_id, slot.booked_by_id, slot.topic = child.id, ctx.user.id, body.topic
    tell(ctx.db, slot.school_id, [account_of(ctx.db, slot.staff_id)], f"Meeting booked about {child.full_name}",
         _when(slot) + (f"\n{body.topic}" if body.topic else ""))
    ctx.db.commit()
    return with_labels(ctx.db, [slot])[0]


@router.post("/meetings/{slot_id}/cancel", tags=["meetings"])
def cancel_time(slot_id: int, ctx: Ctx = User):
    ctx.need("meetings", "create" if ctx.role in FAMILY else "edit")
    slot = ctx.get(m.MeetingSlot, slot_id, lock=True)
    if slot.student_id is None:
        raise HTTPException(409, "Nobody has booked this time.")
    if ctx.role in FAMILY and slot.booked_by_id != ctx.user.id:
        raise HTTPException(403, "Only the person who booked this meeting can cancel it.")
    name = ctx.db.get(m.Student, slot.student_id).full_name
    tell(ctx.db, slot.school_id, {account_of(ctx.db, slot.staff_id), slot.booked_by_id} - {ctx.user.id},
         f"Meeting about {name} was cancelled", _when(slot))
    slot.student_id = slot.booked_by_id = slot.topic = None
    ctx.db.commit()
    return {"ok": True}


# --- Consent forms --------------------------------------------------------------------------------
@router.get("/consent", tags=["consent"])
def consent_forms(ctx: Ctx = User):
    """A parent's forms, one line for each child it covers."""
    if ctx.role != "parent":
        raise HTTPException(403, "This page is for parents.")
    ctx.need("consent")
    children = ctx.db.scalars(select(m.Student).where(m.Student.id.in_(my_students(ctx)),
                                                      m.Student.status == "active").order_by(m.Student.full_name)).all()
    forms = ctx.db.scalars(scoped(ctx, m.ConsentForm).order_by(m.ConsentForm.due_on.desc()).limit(100)).all()
    R = m.ConsentReply
    replies = {(r.form_id, r.student_id): r for r in ctx.db.scalars(select(R).where(
        R.student_id.in_([c.id for c in children])))}
    return [{"id": f.id, "title": f.title, "details": f.details, "due_on": f.due_on, "open": f.due_on >= ctx.today,
             "student_id": c.id, "student": c.full_name, "answer": r.answer if r else None,
             "signed_name": r.signed_name if r else None}
            for f in forms for c in children if f.section_id in (None, c.section_id)
            for r in [replies.get((f.id, c.id))]]


class Consent(BaseModel):
    student_id: int
    answer: Literal["agreed", "declined"]
    signed_name: str = Field(min_length=2, max_length=120, pattern=r"\S")


@router.post("/consent/{form_id}/reply", tags=["consent"])
def sign_form(form_id: int, body: Consent, ctx: Ctx = User):
    if ctx.role != "parent":
        raise HTTPException(403, "Only parents can sign.")
    ctx.need("consent", "create")
    form, child = ctx.get(m.ConsentForm, form_id, lock=True), ctx.get(m.Student, body.student_id)
    if form.section_id not in (None, child.section_id):
        raise HTTPException(422, f"This form isn't for {child.full_name}.")
    if form.due_on < ctx.today:
        raise HTTPException(409, "The last day to answer has passed.")
    R = m.ConsentReply
    row = ctx.db.scalar(select(R).where(R.form_id == form.id, R.student_id == child.id))
    if row is None:
        row = R(school_id=form.school_id, form_id=form.id, student_id=child.id)
        ctx.db.add(row)
    row.answer, row.signed_name, row.created_by_id = body.answer, body.signed_name.strip(), ctx.user.id
    ctx.log("sign", "consent_forms", form.id, {"student": child.id, "answer": body.answer})
    ctx.db.commit()
    return {"answer": row.answer}


@router.get("/consent/{form_id}/replies", tags=["consent"])
def form_replies(form_id: int, ctx: Ctx = User):
    """Every student the form covers, with their family's answer or none yet."""
    staff_only(ctx)
    ctx.need("consent")
    form = ctx.get(m.ConsentForm, form_id)
    stmt = scoped(ctx, m.Student).where(m.Student.status == "active").order_by(m.Student.full_name)
    if form.section_id:
        stmt = stmt.where(m.Student.section_id == form.section_id)
    replies = {r.student_id: r for r in ctx.db.scalars(select(m.ConsentReply).where(
        m.ConsentReply.form_id == form.id))}
    return [{"id": s.id, "name": s.full_name, "number": s.admission_no,
             "answer": r.answer if r else None, "signed_name": r.signed_name if r else None}
            for s in ctx.db.scalars(stmt) for r in [replies.get(s.id)]]


# --- Complaints -----------------------------------------------------------------------------------
class ComplaintReply(BaseModel):
    status: Literal["open", "in progress", "resolved"]
    reply: str | None = Field(None, max_length=5000)


@router.post("/complaints/{complaint_id}/answer", tags=["helpdesk"])
def answer_complaint(complaint_id: int, body: ComplaintReply, ctx: Ctx = User):
    staff_only(ctx)
    ctx.need("helpdesk", "edit")
    row = ctx.get(m.Complaint, complaint_id, lock=True)
    row.status, row.reply = body.status, body.reply
    tell(ctx.db, row.school_id, [row.created_by_id], f"Update on: {row.subject}",
         f"Status: {row.status}. Open Complaints and suggestions to read more.")
    ctx.log("answer", "complaints", row.id, {"status": row.status})
    ctx.db.commit()
    return with_labels(ctx.db, [row])[0]


# --- Questions to teachers ------------------------------------------------------------------------
class DoubtAnswer(BaseModel):
    answer: str = Field(min_length=1, max_length=5000, pattern=r"\S")


@router.post("/doubts/{doubt_id}/answer", tags=["doubts"])
def answer_doubt(doubt_id: int, body: DoubtAnswer, ctx: Ctx = User):
    staff_only(ctx)
    ctx.need("doubts", "edit")
    row = ctx.get(m.Doubt, doubt_id, lock=True)
    row.answer, row.status, row.answered_by_id = body.answer, "answered", ctx.user.id
    tell(ctx.db, row.school_id, [ctx.db.get(m.Student, row.student_id).user_id], "Your question was answered",
         f"{row.question}\n\n{row.answer}")
    ctx.db.commit()
    return with_labels(ctx.db, [row])[0]


# --- Quizzes and the question bank ----------------------------------------------------------------
def _brief(q: m.Question, answer=True) -> dict:
    out = {"id": q.id, "question": q.question, "kind": q.kind, "marks": q.marks, "topic": q.topic,
           "difficulty": q.difficulty,
           "options": {k: getattr(q, f"option_{k}") for k in "abcd" if getattr(q, f"option_{k}")}}
    return out | {"answer": q.answer} if answer else out


# What questions are chosen for: a quiz, or a printed exam paper.
SHEETS = {"quizzes": (m.Quiz, m.QuizQuestion, "quiz_id"), "papers": (m.ExamPaper, m.PaperQuestion, "paper_id")}


def _questions(db, Link, key, sheet_id) -> list[m.Question]:
    return list(db.scalars(select(m.Question).join(Link, Link.question_id == m.Question.id)
                           .where(getattr(Link, key) == sheet_id).order_by(Link.position)))


@router.get("/{kind}/{sheet_id}/questions", tags=["quizzes"])
def chosen_questions(kind: Literal["quizzes", "papers"], sheet_id: int, ctx: Ctx = User):
    """The chosen questions, and the ones in the bank that could be added."""
    staff_only(ctx)
    ctx.need("quizzes", "create")
    Sheet, Link, key = SHEETS[kind]
    sheet = ctx.get(Sheet, sheet_id)
    stmt = scoped(ctx, m.Question).where(m.Question.subject_id == sheet.subject_id).order_by(m.Question.id.desc())
    if kind == "quizzes":
        stmt = stmt.where(m.Question.kind == "multiple choice")
    chosen = _questions(ctx.db, Link, key, sheet.id)
    return {"sheet": with_labels(ctx.db, [sheet])[0], "chosen": [_brief(q) for q in chosen],
            "bank": [_brief(q) for q in ctx.db.scalars(stmt.limit(500))]}


class Chosen(BaseModel):
    ids: list[int] = Field(max_length=200)


@router.put("/{kind}/{sheet_id}/questions", tags=["quizzes"])
def choose_questions(kind: Literal["quizzes", "papers"], sheet_id: int, body: Chosen, ctx: Ctx = User):
    staff_only(ctx)
    ctx.need("quizzes", "create")
    Sheet, Link, key = SHEETS[kind]
    sheet = ctx.get(Sheet, sheet_id, lock=True)
    if kind == "quizzes" and sheet.status != "draft":
        raise HTTPException(409, "This quiz is published, so its questions can't be changed.")
    ids = list(dict.fromkeys(body.ids))
    found = {q.id: q for q in ctx.db.scalars(scoped(ctx, m.Question).where(m.Question.id.in_(ids)))}
    if len(found) != len(ids) or any(q.subject_id != sheet.subject_id for q in found.values()):
        raise HTTPException(422, "Choose questions from this subject.")
    if kind == "quizzes" and any(q.kind != "multiple choice" for q in found.values()):
        raise HTTPException(422, "A quiz can only use multiple-choice questions.")
    ctx.db.query(Link).where(getattr(Link, key) == sheet.id).delete()
    ctx.db.add_all([Link(school_id=sheet.school_id, question_id=i, position=n, **{key: sheet.id})
                    for n, i in enumerate(ids, start=1)])
    ctx.log("choose questions", Sheet.__tablename__, sheet.id, {"questions": len(ids)})
    ctx.db.commit()
    return {"questions": len(ids), "marks": sum(q.marks for q in found.values())}


@router.post("/quizzes/{quiz_id}/publish", tags=["quizzes"])
def publish_quiz(quiz_id: int, ctx: Ctx = User):
    staff_only(ctx)
    ctx.need("quizzes", "edit")
    quiz = ctx.get(m.Quiz, quiz_id, lock=True)
    if ctx.role == "teacher" and quiz.created_by_id != ctx.user.id:
        raise HTTPException(403, "Only the person who added this can change it.")
    if quiz.status == "published":
        raise HTTPException(409, "This quiz is already published.")
    if quiz.closes_at <= m.now():
        raise HTTPException(422, "The closing time has passed. Edit the quiz first.")
    if not _questions(ctx.db, m.QuizQuestion, "quiz_id", quiz.id):
        raise HTTPException(422, "Add at least one question first.")
    quiz.status = "published"
    here = ctx.now_local.tzinfo
    tell(ctx.db, quiz.school_id, section_people(ctx.db, quiz.school_id, quiz.section_id, parents=False, students=True),
         f"New quiz: {quiz.title}", f"Open from {quiz.opens_at.astimezone(here):%d %b, %H:%M} to "
                                    f"{quiz.closes_at.astimezone(here):%d %b, %H:%M}.")
    ctx.log("publish", "quizzes", quiz.id)
    ctx.db.commit()
    return {"status": quiz.status}


def _ends(quiz, attempt) -> datetime:
    return min(attempt.started_at + timedelta(minutes=quiz.minutes), quiz.closes_at)


def _finish(db, quiz, attempt, when=None):
    questions = _questions(db, m.QuizQuestion, "quiz_id", quiz.id)
    attempt.score = sum(q.marks for q in questions if attempt.answers.get(str(q.id)) == q.answer)
    attempt.out_of = sum(q.marks for q in questions)
    attempt.submitted_at = when or min(m.now(), _ends(quiz, attempt))


def _settle(db, quiz):
    """Mark attempts whose time ran out without being handed in, using the answers saved so far."""
    A = m.QuizAttempt
    for a in db.scalars(select(A).where(A.quiz_id == quiz.id, A.submitted_at.is_(None)).with_for_update()):
        if m.now() > _ends(quiz, a) + GRACE:
            _finish(db, quiz, a)
    db.commit()


@router.get("/my-quizzes", tags=["quizzes"])
def my_quizzes(ctx: Ctx = User):
    st = pupil(ctx)
    ctx.need("quizzes")
    A, now = m.QuizAttempt, m.now()
    quizzes = ctx.db.scalars(scoped(ctx, m.Quiz).order_by(m.Quiz.closes_at.desc()).limit(100)).all()
    tries = {a.quiz_id: a for a in ctx.db.scalars(select(A).where(A.student_id == st.id).with_for_update())}
    for q in quizzes:
        if (a := tries.get(q.id)) and a.submitted_at is None and now > _ends(q, a) + GRACE:
            _finish(ctx.db, q, a)
    ctx.db.commit()
    out = []
    for row, q in zip(with_labels(ctx.db, quizzes), quizzes):
        a = tries.get(q.id)
        state = "done" if a and a.submitted_at else "started" if a else "soon" if now < q.opens_at \
            else "missed" if now >= q.closes_at else "open"
        out.append(row | {"state": state, "score": a.score if a else None, "out_of": a.out_of if a else None})
    return out


@router.post("/quizzes/{quiz_id}/start", tags=["quizzes"])
def start_quiz(quiz_id: int, ctx: Ctx = User):
    """Begin, or carry on after closing the page. The clock keeps running either way."""
    st = pupil(ctx)
    ctx.need("quizzes")
    ctx.db.execute(select(m.Student.id).where(m.Student.id == st.id).with_for_update())  # two tabs, one attempt
    quiz, A, now = ctx.get(m.Quiz, quiz_id), m.QuizAttempt, m.now()
    a = ctx.db.scalar(select(A).where(A.quiz_id == quiz.id, A.student_id == st.id))
    if a is None:
        if now < quiz.opens_at:
            raise HTTPException(409, "This quiz isn't open yet.")
        if now >= quiz.closes_at:
            raise HTTPException(409, "This quiz has closed.")
        a = A(school_id=quiz.school_id, quiz_id=quiz.id, student_id=st.id, started_at=now, answers={})
        ctx.db.add(a)
    elif a.submitted_at or now >= _ends(quiz, a):
        if a.submitted_at is None:
            _finish(ctx.db, quiz, a)
            ctx.db.commit()
        raise HTTPException(409, "You have already taken this quiz.")
    ctx.db.commit()
    return {"id": quiz.id, "title": quiz.title, "seconds_left": max(int((_ends(quiz, a) - now).total_seconds()), 0),
            "answers": a.answers, "questions": [_brief(q, answer=False) for q in
                                                _questions(ctx.db, m.QuizQuestion, "quiz_id", quiz.id)]}


class QuizAnswers(BaseModel):
    answers: dict[int, Literal["a", "b", "c", "d"]] = Field(max_length=200)
    finish: bool = False


@router.put("/quizzes/{quiz_id}/answers", tags=["quizzes"])
def save_answers(quiz_id: int, body: QuizAnswers, ctx: Ctx = User):
    st = pupil(ctx)
    quiz, A = ctx.get(m.Quiz, quiz_id), m.QuizAttempt
    a = ctx.db.scalar(select(A).where(A.quiz_id == quiz.id, A.student_id == st.id).with_for_update())
    if a is None:
        raise HTTPException(409, "Start the quiz first.")
    if a.submitted_at:
        raise HTTPException(409, "You have already handed in this quiz.")
    late = m.now() > _ends(quiz, a) + GRACE
    if not late:
        a.answers = {str(k): v for k, v in body.answers.items()}
    if late or body.finish:
        _finish(ctx.db, quiz, a)
    ctx.db.commit()
    return {"finished": a.submitted_at is not None, "score": a.score, "out_of": a.out_of}


@router.get("/quizzes/{quiz_id}/result", tags=["quizzes"])
def quiz_result(quiz_id: int, ctx: Ctx = User):
    """The score right away. The right answers appear once the quiz has closed for everyone."""
    st = pupil(ctx)
    quiz, A = ctx.get(m.Quiz, quiz_id), m.QuizAttempt
    a = ctx.db.scalar(select(A).where(A.quiz_id == quiz.id, A.student_id == st.id))
    if a is None or a.submitted_at is None:
        raise HTTPException(404, "You haven't finished this quiz.")
    closed = m.now() >= quiz.closes_at
    return {"title": quiz.title, "score": a.score, "out_of": a.out_of, "closes_at": quiz.closes_at, "closed": closed,
            "questions": [_brief(q) | {"chosen": a.answers.get(str(q.id))}
                          for q in _questions(ctx.db, m.QuizQuestion, "quiz_id", quiz.id)] if closed else []}


@router.get("/quizzes/{quiz_id}/results", tags=["quizzes"])
def quiz_results(quiz_id: int, ctx: Ctx = User):
    staff_only(ctx)
    ctx.need("quizzes")
    quiz, A, St = ctx.get(m.Quiz, quiz_id), m.QuizAttempt, m.Student
    _settle(ctx.db, quiz)
    tries = {a.student_id: a for a in ctx.db.scalars(select(A).where(A.quiz_id == quiz.id))}
    students = ctx.db.scalars(select(St).where(or_(St.id.in_(tries), (St.section_id == quiz.section_id)
                                                   & (St.status == "active"))).order_by(St.full_name))
    return [{"id": s.id, "name": s.full_name, "number": s.admission_no, "score": a.score if a else None,
             "out_of": a.out_of if a else None,
             "state": "done" if a and a.submitted_at else "started" if a else "not taken"}
            for s in students for a in [tries.get(s.id)]]


# --- Homework, planning and students who need help ------------------------------------------------
class CopyWork(BaseModel):
    section_id: int
    due_at: datetime


@router.post("/assignments/{assignment_id}/copy", status_code=201, tags=["homework"])
def copy_work(assignment_id: int, body: CopyWork, ctx: Ctx = User):
    """Set the same homework for another class or a later date."""
    staff_only(ctx)
    ctx.need("homework", "create")
    old = ctx.get(m.Assignment, assignment_id)
    ctx.get(m.Section, body.section_id)
    due = body.due_at if body.due_at.tzinfo else body.due_at.replace(tzinfo=ctx.now_local.tzinfo)
    if due <= m.now():
        raise HTTPException(422, "Choose a deadline in the future.")
    new = m.Assignment(school_id=old.school_id, title=old.title, section_id=body.section_id, subject_id=old.subject_id,
                       due_at=due, max_marks=old.max_marks, instructions=old.instructions, file_id=old.file_id)
    ctx.db.add(new)
    ctx.db.flush()
    if ctx.db.scalar(scoped(ctx, m.Assignment).where(m.Assignment.id == new.id)) is None:
        ctx.db.rollback()
        raise HTTPException(403, "You don't teach this subject in that class.")
    ctx.log("copy", "assignments", new.id, {"from": old.id})
    ctx.db.commit()
    return with_labels(ctx.db, [new])[0]


@router.get("/syllabus", tags=["lesson_plans"])
def syllabus(ctx: Ctx = User):
    """How much of each subject's plan is finished."""
    staff_only(ctx)
    ctx.need("lesson_plans")
    P = m.LessonPlan
    plans = scoped(ctx, P).subquery()
    late = (plans.c.status != "completed") & (plans.c.week_start < ctx.today - timedelta(days=7))
    rows = ctx.db.execute(select(m.Section.name, m.Subject.name, func.count(),
                                 func.count().filter(plans.c.status == "completed"), func.count().filter(late))
                          .select_from(plans).join(m.Section, m.Section.id == plans.c.section_id)
                          .join(m.Subject, m.Subject.id == plans.c.subject_id)
                          .group_by(m.Section.name, m.Subject.name).order_by(m.Section.name, m.Subject.name))
    return [{"section": a, "subject": b, "planned": n, "completed": d, "behind": x} for a, b, n, d, x in rows]


LOW_ATTENDANCE, LOW_MARKS = 75, 40


@router.get("/support", tags=["results"])
def needs_help(ctx: Ctx = User):
    """Students whose attendance over 60 days or published marks are low."""
    staff_only(ctx)
    ctx.need("results")
    ctx.need("student_attendance")
    A, M, P = m.StudentAttendance, m.Mark, m.ExamPaper
    students = scoped(ctx, m.Student).where(m.Student.status == "active").subquery()
    came = {i: (days, 100 * n / days) for i, days, n in ctx.db.execute(
        select(A.student_id, func.count(), func.count().filter(A.status.in_(("present", "late"))))
        .where(A.student_id.in_(select(students.c.id)), A.date > ctx.today - timedelta(days=60), A.status != "excused")
        .group_by(A.student_id))}
    marks = {i: float(got or 0) * 100 / out_of for i, got, out_of in ctx.db.execute(
        select(M.student_id, func.sum(M.marks), func.sum(P.max_marks)).join(P, P.id == M.paper_id)
        .where(M.student_id.in_(select(students.c.id)), P.status == "published", M.absent.is_(False))
        .group_by(M.student_id))}
    out = []
    for i, name, number, section in ctx.db.execute(
            select(students.c.id, students.c.full_name, students.c.admission_no, m.Section.name)
            .outerjoin(m.Section, m.Section.id == students.c.section_id)):
        days, percent = came.get(i, (0, None))
        low = days >= 5 and percent < LOW_ATTENDANCE
        weak = i in marks and marks[i] < LOW_MARKS
        if low or weak:
            out.append({"id": i, "name": name, "number": number, "section": section,
                        "attendance": None if percent is None else round(percent, 1),
                        "marks": round(marks[i], 1) if i in marks else None, "low_attendance": low, "low_marks": weak})
    return sorted(out, key=lambda r: (-(r["low_attendance"] + r["low_marks"]), r["name"]))


# --- Covering lessons -----------------------------------------------------------------------------
def _away(ctx, day: date) -> set[int]:
    """Staff on approved leave or marked away that day."""
    L, A = m.LeaveRequest, m.StaffAttendance
    return set(ctx.db.scalars(select(L.staff_id).where(L.school_id == ctx.school_id, L.status == "approved",
                                                       L.start_date <= day, L.end_date >= day))) \
        | set(ctx.db.scalars(select(A.staff_id).where(A.school_id == ctx.school_id, A.date == day,
                                                      A.status.in_(("absent", "leave")))))


def _busy(ctx, day: date) -> list[tuple[int, int, time, time]]:
    """(staff, slot, start, end) for everything taught that day, cover included."""
    T, S = m.TimetableSlot, m.Substitution
    own = ctx.db.execute(select(T.staff_id, T.id, T.start_time, T.end_time).where(
        T.school_id == ctx.school_id, T.weekday == f"{day:%A}", T.staff_id.is_not(None))).all()
    cover = ctx.db.execute(select(S.staff_id, T.id, T.start_time, T.end_time).join(T, T.id == S.slot_id).where(
        S.school_id == ctx.school_id, S.date == day)).all()
    return [tuple(r) for r in (*own, *cover)]


def _free(slot, teachers, away, busy) -> list[int]:
    taken = {s for s, slot_id, a, b in busy if slot_id != slot.id and a < slot.end_time and b > slot.start_time}
    return [i for i in teachers if i not in away and i not in taken and i != slot.staff_id]


def _teachers(ctx) -> dict[int, str]:
    S = m.Staff
    return dict(ctx.db.execute(select(S.id, S.full_name).where(
        S.school_id == ctx.school_id, S.status == "active", or_(
            S.id.in_(select(m.TeachingAssignment.staff_id)),
            S.user_id.in_(select(m.User.id).where(m.User.role == "teacher")))).order_by(S.full_name)).all())


@router.get("/cover", tags=["timetables"])
def cover(day: date, ctx: Ctx = User):
    """Lessons whose teacher is away, who covers them, and who is free."""
    staff_only(ctx)
    ctx.need("timetables", "edit")
    ctx.need_school()
    T, S = m.TimetableSlot, m.Substitution
    away, teachers, busy = _away(ctx, day), _teachers(ctx), _busy(ctx, day)
    chosen = dict(ctx.db.execute(select(S.slot_id, S.staff_id).where(S.school_id == ctx.school_id, S.date == day)).all())
    slots = ctx.db.scalars(select(T).where(T.school_id == ctx.school_id, T.weekday == f"{day:%A}",
                                           or_(T.staff_id.in_(away), T.id.in_(chosen))).order_by(T.start_time)).all()
    return [row | {"cover_id": chosen.get(slot.id), "cover": teachers.get(chosen.get(slot.id)),
                   "free": [{"id": i, "name": teachers[i]} for i in _free(slot, teachers, away, busy)]}
            for row, slot in zip(with_labels(ctx.db, slots), slots)]


class CoverChoice(BaseModel):
    slot_id: int
    date: date
    staff_id: int | None


@router.put("/cover", tags=["timetables"])
def set_cover(body: CoverChoice, ctx: Ctx = User):
    staff_only(ctx)
    ctx.need("timetables", "edit")
    school_id, S = ctx.need_school(), m.Substitution
    slot = ctx.get(m.TimetableSlot, body.slot_id)
    if body.date < ctx.today or f"{body.date:%A}" != slot.weekday:
        raise HTTPException(422, "Choose a coming day when this lesson takes place.")
    ctx.db.execute(select(m.School.id).where(m.School.id == school_id).with_for_update())
    row = ctx.db.scalar(select(S).where(S.slot_id == slot.id, S.date == body.date))
    if body.staff_id is None:
        if row:
            ctx.db.delete(row)
    else:
        if body.staff_id not in _free(slot, _teachers(ctx), _away(ctx, body.date), _busy(ctx, body.date)):
            raise HTTPException(409, "That teacher isn't free at this time.")
        if row is None:
            row = S(school_id=school_id, slot_id=slot.id, date=body.date)
            ctx.db.add(row)
        row.staff_id = body.staff_id
        names = with_labels(ctx.db, [slot])[0].get("_labels", {})
        tell(ctx.db, school_id, [account_of(ctx.db, body.staff_id)], f"Please cover {names.get('section_id')}",
             f"{names.get('subject_id')}, {body.date:%d %b %Y}, {slot.start_time:%H:%M} to {slot.end_time:%H:%M}")
    ctx.log("cover", "timetable_slots", slot.id, {"date": str(body.date), "staff": body.staff_id})
    ctx.db.commit()
    return {"ok": True}


# --- Clubs, events and badges ---------------------------------------------------------------------
@router.get("/activities", tags=["activities"])
def activities(ctx: Ctx = User):
    """Clubs and events a student can join."""
    st = pupil(ctx)
    ctx.need("activities")
    C, J, E, S = m.Club, m.ClubMember, m.Event, m.EventSignup
    joined = set(ctx.db.scalars(select(J.club_id).where(J.student_id == st.id)))
    going = set(ctx.db.scalars(select(S.event_id).where(S.student_id == st.id)))
    members = dict(ctx.db.execute(select(J.club_id, func.count()).where(J.school_id == st.school_id)
                                  .group_by(J.club_id)).all())
    guests = dict(ctx.db.execute(select(S.event_id, func.count()).where(S.school_id == st.school_id)
                                 .group_by(S.event_id)).all())
    clubs = ctx.db.scalars(scoped(ctx, C).order_by(C.name)).all()
    events = ctx.db.scalars(scoped(ctx, E).where(E.signup, E.starts_at > m.now()).order_by(E.starts_at)).all()

    def left(row, count):
        return None if row.places is None else max(row.places - count.get(row.id, 0), 0)
    return {"clubs": [r | {"joined": c.id in joined, "members": members.get(c.id, 0), "left": left(c, members)}
                      for r, c in zip(with_labels(ctx.db, clubs), clubs)],
            "events": [r | {"joined": e.id in going, "members": guests.get(e.id, 0), "left": left(e, guests)}
                       for r, e in zip(with_labels(ctx.db, events), events)]}


JOIN = {"clubs": (m.Club, m.ClubMember, "club_id"), "events": (m.Event, m.EventSignup, "event_id")}


@router.post("/activities/{kind}/{row_id}/{step}", tags=["activities"])
def join(kind: Literal["clubs", "events"], row_id: int, step: Literal["join", "leave"], ctx: Ctx = User):
    st = pupil(ctx)
    ctx.need("activities", "create")
    Thing, Link, key = JOIN[kind]
    thing = ctx.get(Thing, row_id, lock=True)
    row = ctx.db.scalar(select(Link).where(getattr(Link, key) == thing.id, Link.student_id == st.id))
    if step == "leave":
        if row:
            ctx.db.delete(row)
    elif row is None:
        if kind == "events" and (not thing.signup or thing.starts_at <= m.now()) or kind == "clubs" and not thing.is_open:
            raise HTTPException(409, "Sign-up is closed.")
        if thing.places is not None and ctx.db.scalar(
                select(func.count()).where(getattr(Link, key) == thing.id)) >= thing.places:
            raise HTTPException(409, "There are no places left.")
        ctx.db.add(Link(school_id=st.school_id, student_id=st.id, **{key: thing.id}))
    ctx.db.commit()
    return {"joined": step == "join"}


@router.get("/badges/{student_id}", tags=["behavior"])
def badges(student_id: int, ctx: Ctx = User):
    """Badges given by staff, and ones earned from attendance, homework, marks and clubs."""
    ctx.need("behavior")
    st, db = ctx.get(m.Student, student_id), ctx.db
    given = [{"title": a.title, "kind": a.kind, "about": a.reason, "on": a.awarded_on} for a in db.scalars(
        select(m.Achievement).where(m.Achievement.student_id == st.id).order_by(m.Achievement.awarded_on.desc()))]
    A, S, W = m.StudentAttendance, m.Submission, m.Assignment
    recent = db.scalars(select(A.status).where(A.student_id == st.id, A.status != "excused", A.date <= ctx.today)
                        .order_by(A.date.desc()).limit(30)).all()
    earned = []
    if len(recent) >= 20 and "absent" not in recent:
        earned.append(("Never missed a day", "attendance", f"Here for the last {len(recent)} school days"))
    handed = db.scalar(select(func.count()).where(S.student_id == st.id))
    due = db.scalar(select(func.count()).where(W.section_id == st.section_id, W.due_at < m.now())) if st.section_id else 0
    on_time = db.scalar(select(func.count(S.id)).join(W, W.id == S.assignment_id).where(
        S.student_id == st.id, W.section_id == st.section_id, W.due_at < m.now()))
    if due >= 5 and on_time >= due:
        earned.append(("Homework hero", "homework", "Handed in every piece of homework"))
    elif handed >= 10:
        earned.append(("Steady worker", "homework", "Handed in 10 or more pieces of homework"))
    got, out_of = db.execute(select(func.sum(m.Mark.marks), func.sum(m.ExamPaper.max_marks)).join(
        m.ExamPaper, m.ExamPaper.id == m.Mark.paper_id).where(m.Mark.student_id == st.id,
                                                             m.ExamPaper.status == "published")).one()
    if out_of and got is not None and got * 100 / out_of >= 80:
        earned.append(("High achiever", "academics", "Average marks of 80% or more"))
    clubs = db.scalar(select(func.count()).where(m.ClubMember.student_id == st.id))
    if clubs:
        earned.append(("Team player", "activities", "Joined a school club"))
    return given + [{"title": t, "kind": k, "about": a, "on": None} for t, k, a in earned]


@router.post("/reservations/{reservation_id}/cancel", tags=["library"])
def cancel_reservation(reservation_id: int, ctx: Ctx = User):
    if ctx.role != "student":
        ctx.need("library", "edit")
    ctx.need("library")
    book_id = ctx.get(m.BookReservation, reservation_id).book_id
    book = ctx.db.scalar(select(m.Book).where(m.Book.id == book_id).with_for_update())
    row = ctx.get(m.BookReservation, reservation_id, lock=True)
    if row.status not in ("waiting", "ready"):
        raise HTTPException(409, f"This reservation is already {row.status}.")
    row.status = "cancelled"
    ctx.db.flush()
    offer_copies(ctx.db, book)
    ctx.db.commit()
    return with_labels(ctx.db, [row])[0]


# --- Digital ID card ------------------------------------------------------------------------------
def _seal(student_id: int) -> str:
    return digest(f"id-card:{student_id}")[:20]


@router.get("/id-card", tags=["certificates"])
def id_card(ctx: Ctx = User):
    st = pupil(ctx)
    section = ctx.db.get(m.Section, st.section_id) if st.section_id else None
    link = f"{get_settings().site_url}/id/{st.id}-{_seal(st.id)}"
    return {"name": st.full_name, "number": st.admission_no, "section": section.name if section else None,
            "date_of_birth": st.date_of_birth, "blood_group": st.blood_group, "status": st.status,
            "photo": photos(ctx.db, [ctx.user.id]).get(ctx.user.id),
            "qr": segno.make(link, error="m", micro=False).svg_data_uri(scale=6, border=2, light="#fff")}


@router.get("/id-card/{code}", tags=["certificates"])
def check_id(code: str, ctx: Ctx = User):
    """What staff see after scanning a card. The code alone shows nothing to anyone else."""
    staff_only(ctx)
    ctx.need("students")
    number, _, seal = code.partition("-")
    st = ctx.db.get(m.Student, int(number)) if number.isascii() and number.isdigit() and len(number) < 10 else None
    if st is None or st.school_id != ctx.school_id or not hmac.compare_digest(seal.encode(), _seal(st.id).encode()):
        raise HTTPException(404, "This card isn't valid at this school.")
    section = ctx.db.get(m.Section, st.section_id) if st.section_id else None
    return {"name": st.full_name, "number": st.admission_no, "section": section.name if section else None,
            "status": st.status, "photo": photos(ctx.db, [st.user_id]).get(st.user_id) if st.user_id else None}


# --- Planner and reminders ------------------------------------------------------------------------
def _plan(ctx: Ctx, st: m.Student) -> list[dict]:
    db, today, here, now = ctx.db, ctx.today, ctx.now_local.tzinfo, m.now()
    W, P, Q, T = m.Assignment, m.ExamPaper, m.Quiz, m.StudyTask
    names = dict(db.execute(select(m.Subject.id, m.Subject.name).where(m.Subject.school_id == st.school_id)).all())
    items = []

    def add(kind, row_id, title, day, sub=None, done=False, remind=None, module=None):
        items.append({"kind": kind, "id": row_id, "title": title, "date": day, "sub": sub, "done": done, "module": module,
                      "remind": not done and today >= (remind or day - timedelta(days=1))})
    if ctx.can("homework"):
        done = set(db.scalars(select(m.Submission.assignment_id).where(m.Submission.student_id == st.id)))
        for w in db.scalars(scoped(ctx, W).where(W.due_at > now).order_by(W.due_at).limit(50)):
            add("homework", w.id, w.title, w.due_at.astimezone(here).date(), names.get(w.subject_id), w.id in done,
                module="homework")
    if ctx.can("examinations"):
        for p in db.scalars(scoped(ctx, P).where(P.date >= today).order_by(P.date).limit(50)):
            add("exam", p.id, p.title, p.date, names.get(p.subject_id), module="examinations")
    if ctx.can("quizzes"):
        done = set(db.scalars(select(m.QuizAttempt.quiz_id).where(m.QuizAttempt.student_id == st.id)))
        for q in db.scalars(scoped(ctx, Q).where(Q.closes_at > now).order_by(Q.closes_at).limit(50)):
            add("quiz", q.id, q.title, q.closes_at.astimezone(here).date(), names.get(q.subject_id), q.id in done,
                module="quizzes")
    for t in db.scalars(scoped(ctx, T).where(or_(T.done.is_(False), T.due_on >= today)).order_by(T.due_on).limit(100)):
        add("task", t.id, t.title, t.due_on, t.notes, t.done, t.remind_on, "planner")
    return sorted(items, key=lambda i: (i["date"], i["title"]))


@router.get("/planner", tags=["planner"])
def planner(ctx: Ctx = User):
    ctx.need("planner")
    return _plan(ctx, pupil(ctx))


@router.get("/todo", tags=["app"])
def todo(ctx: Ctx = User):
    """What is waiting for a teacher, parent or student. Shown on the dashboard and under the bell."""
    db, items = ctx.db, []

    def add(module, count, text, tab=None):
        if count and ctx.can(module):
            items.append({"module": module, "count": count, "text": text, "tab": tab})

    def count(model, *where):
        return db.scalar(select(func.count()).select_from(scoped(ctx, model).where(*where).subquery()))
    if ctx.role not in ("teacher", *FAMILY):
        return items
    C, M = m.ChatMessage, m.MeetingSlot
    add("messages", db.scalar(select(func.count()).where(C.recipient_id == ctx.user.id, C.read_at.is_(None))),
        "unread messages")
    if ctx.role != "student":
        add("meetings", count(M, M.student_id.is_not(None), M.date >= ctx.today), "meetings booked")
    if ctx.role == "teacher":
        add("student_leave", count(m.StudentLeave, m.StudentLeave.status == "pending"), "student leave requests to decide")
        add("doubts", count(m.Doubt, m.Doubt.status == "open"), "student questions to answer")
        S = m.Substitution
        add("timetables", count(S, S.date.between(ctx.today, ctx.today + timedelta(days=7))), "lessons to cover this week")
    elif ctx.role == "parent":
        if ctx.can("consent"):
            add("consent", sum(f["open"] and f["answer"] is None for f in consent_forms(ctx)), "forms to sign")
    elif st := db.scalar(select(m.Student).where(m.Student.user_id == ctx.user.id)):
        Q, now = m.Quiz, m.now()
        taken = select(m.QuizAttempt.quiz_id).where(m.QuizAttempt.student_id == st.id,
                                                    m.QuizAttempt.submitted_at.is_not(None))
        add("quizzes", count(Q, Q.opens_at <= now, Q.closes_at > now, Q.id.not_in(taken)), "quizzes to take")
        if ctx.can("planner"):
            add("planner", sum(i["remind"] and i["kind"] != "quiz" for i in _plan(ctx, st)), "due soon in your planner")
        add("library", count(m.BookReservation, m.BookReservation.status == "ready"), "reserved books to collect",
            "book_reservations")
    return items
