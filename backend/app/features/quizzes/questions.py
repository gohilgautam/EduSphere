"""Choosing questions from the bank for a quiz or a printed paper."""
from typing import Literal

from fastapi import APIRouter, HTTPException
from pydantic import BaseModel, Field
from sqlalchemy import select

from ... import models as m
from ...core.guards import User, staff_only
from ...core.scope import scoped
from ...core.security import Ctx
from ...records.fields import with_labels

router = APIRouter()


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
