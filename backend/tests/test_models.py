import pytest
from pydantic import ValidationError

from app.models import AnswerRecord, Question, QuizGenerateRequest, ReportGenerateRequest


def make_question(question_type="single", answer=None):
    return Question(
        id="q1",
        type=question_type,
        stem="什么是 RAG？",
        options=[
            {"key": "A", "text": "检索增强生成"},
            {"key": "B", "text": "传统数据库"},
        ],
        answer=answer or ["A"],
        explanation="RAG 将检索结果用于增强生成。",
        knowledge_point="RAG 基础",
        difficulty="easy",
    )


def test_single_question_requires_one_answer():
    assert make_question("single", ["A"]).answer == ["A"]
    with pytest.raises(ValidationError):
        make_question("single", ["A", "B"])


def test_multiple_question_requires_two_answers():
    with pytest.raises(ValidationError):
        make_question("multiple", ["A"])

    question = make_question("multiple", ["A", "B"])
    assert len(question.answer) == 2


def test_answer_key_must_exist():
    with pytest.raises(ValidationError):
        make_question("single", ["C"])


def test_quiz_request_bounds():
    with pytest.raises(ValidationError):
        QuizGenerateRequest(user_input="", question_count=5)
    with pytest.raises(ValidationError):
        QuizGenerateRequest(user_input="RAG", question_count=2)


def test_answer_record_and_report_request_models():
    record = AnswerRecord(
        question_id="q1",
        selected_answers=["A"],
        is_correct=True,
        duration_ms=1200,
    )
    request = ReportGenerateRequest(
        quiz_id="quiz_1",
        topic="RAG",
        questions=[make_question()],
        answer_records=[record],
    )
    assert request.answer_records[0].is_correct is True
