"""Publishing, taking and marking quizzes."""
from datetime import datetime, timedelta
from typing import Literal

from fastapi import APIRouter, HTTPException
from pydantic import BaseModel, Field
from sqlalchemy import or_, select

from ... import models as m
from ...core.guards import User, pupil, staff_only
from ...core.notices import section_people, tell
from ...core.scope import scoped
from ...core.security import Ctx
from ...records.fields import with_labels
from .questions import _brief, _questions

router = APIRouter()


GRACE = timedelta(seconds=20)  # for a slow connection when the time runs out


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
