"""The question bank, quizzes, attempts and printed papers."""
from sqlalchemy import JSON, Column, UniqueConstraint

from ...core.tables import Base, InSchool, by, child, choice, moment, num, ref, s, text


class Question(InSchool, Base):
    __tablename__ = "questions"
    __label__ = ("question",)
    question = text(True)
    subject_id = ref("subjects")
    kind = choice("multiple choice", "written", default="multiple choice")
    option_a = s(300, False)
    option_b = s(300, False)
    option_c = s(300, False)
    option_d = s(300, False)
    answer = choice("a", "b", "c", "d", req=False, help="The right option, for multiple choice")
    marks = num(default=1, minimum=1)
    topic = s(100, False)
    difficulty = choice("easy", "medium", "hard", default="medium")
    created_by_id = by()


class Quiz(InSchool, Base):
    __tablename__ = "quizzes"
    __label__ = ("title",)
    title = s(200)
    section_id = ref("sections")
    subject_id = ref("subjects")
    minutes = num(default=15, minimum=1, help="Time each student gets")
    opens_at = moment()
    closes_at = moment()
    status = choice("draft", "published", default="draft", readonly=True)
    created_by_id = by()


class QuizQuestion(InSchool, Base):
    __tablename__ = "quiz_questions"
    quiz_id = child("quizzes")
    question_id = ref("questions")
    position = num()
    __table_args__ = (UniqueConstraint("quiz_id", "question_id"),)


class QuizAttempt(InSchool, Base):
    __tablename__ = "quiz_attempts"
    quiz_id = ref("quizzes")
    student_id = ref("students")
    started_at = moment()
    submitted_at = moment(False)
    answers = Column(JSON, nullable=False, default=dict)
    score = num(False)
    out_of = num(False)
    __table_args__ = (UniqueConstraint("quiz_id", "student_id"),)


class PaperQuestion(InSchool, Base):
    __tablename__ = "paper_questions"
    paper_id = child("exam_papers")
    question_id = ref("questions")
    position = num()
    __table_args__ = (UniqueConstraint("paper_id", "question_id"),)
