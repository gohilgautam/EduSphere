"""Quizzes and questions: lists and rules."""
from fastapi import HTTPException
from sqlalchemy import delete, select

from ... import models as m
from ...core.resource import Resource as R, bad
from ...core.rules import _owned, _stamp


def _question(ctx, row, changed):
    if row.kind == "multiple choice":
        filled = [k for k in "abcd" if getattr(row, f"option_{k}")]
        if len(filled) < 2:
            bad("Write at least two options.")
        if row.answer not in filled:
            bad("Choose which option is right.")
    else:
        row.answer = None
    if row.id and ctx.db.scalar(select(m.QuizAttempt.id).join(
            m.QuizQuestion, m.QuizQuestion.quiz_id == m.QuizAttempt.quiz_id).where(
            m.QuizQuestion.question_id == row.id).limit(1)):
        raise HTTPException(409, "Students have already answered this question, so it can't be changed.")


def _quiz(ctx, row, changed):
    if row.closes_at <= row.opens_at:
        bad("The quiz must close after it opens.")
    if row.id and row.status == "published" and {"section_id", "subject_id", "minutes", "opens_at"} & changed.keys():
        raise HTTPException(409, "This quiz is published. You can only change its title and closing time.")
    if row.id and "subject_id" in changed:
        ctx.db.execute(delete(m.QuizQuestion).where(m.QuizQuestion.quiz_id == row.id))


RESOURCES = [
    R("quizzes", m.Quiz, "quizzes", "Quizzes", before=(_owned, _quiz, _stamp), before_delete=(_owned,),
      search=("title",), order="-opens_at"),
    R("questions", m.Question, "quizzes", "Questions", before=(_owned, _question, _stamp),
      before_delete=(_owned,), search=("question", "topic")),
]
