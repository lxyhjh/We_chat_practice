import pytest

from app.completion import issue_completion_ticket
from app.models import (
    AnswerRecord,
    Question,
    QuizSnapshot,
    ReportGenerateRequest,
    ReportOutput,
)
from app.services import generate_report


@pytest.mark.asyncio
async def test_report_score_uses_signed_quiz_and_selected_answers(
    monkeypatch,
    ticket_secrets,
):
    questions = [
        Question(
            id=f"q{index}",
            type="single",
            stem=f"Question {index}?",
            options=[{"key": "A", "text": "right"}, {"key": "B", "text": "wrong"}],
            answer=["A"],
            explanation="A is correct.",
            knowledge_point=f"Point {index}",
            difficulty="easy",
        )
        for index in range(1, 4)
    ]
    snapshot = QuizSnapshot(
        quiz_id="quiz_report_integrity",
        title="RAG",
        summary="Three questions",
        questions=questions,
    )
    request = ReportGenerateRequest(
        quiz_id=snapshot.quiz_id,
        topic=snapshot.title,
        summary=snapshot.summary,
        questions=questions,
        completion_ticket=issue_completion_ticket(snapshot),
        answer_records=[
            AnswerRecord(
                question_id="q1",
                selected_answers=["A"],
                is_correct=False,
                duration_ms=10,
            ),
            AnswerRecord(
                question_id="q2",
                selected_answers=["B"],
                is_correct=True,
                duration_ms=20,
            ),
            AnswerRecord(
                question_id="q3",
                selected_answers=["A"],
                is_correct=False,
                duration_ms=30,
            ),
        ],
    )

    async def report_model(**kwargs):
        assert [record.is_correct for record in kwargs["answer_records"]] == [
            True,
            False,
            True,
        ]
        return ReportOutput(
            accuracy=0,
            mastered_points=["Point 1"],
            weak_points=["Point 2"],
            three_line_summary=["Summary"],
            advice=["Review"],
            share_quote="Keep learning",
        )

    monkeypatch.setattr("app.services.generate_report_model", report_model)

    result = await generate_report(request)

    assert result.accuracy == 67
