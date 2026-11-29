from app.scoring import compute_score_summary
from app.models import AnswerRecord


def test_accuracy_uses_answer_records():
    records = [
        AnswerRecord(question_id="q1", selected_answers=["A"], is_correct=True, duration_ms=100),
        AnswerRecord(question_id="q2", selected_answers=["B"], is_correct=False, duration_ms=200),
        AnswerRecord(question_id="q3", selected_answers=["C"], is_correct=True, duration_ms=300),
    ]
    result = compute_score_summary(records)
    assert result["total"] == 3
    assert result["correct"] == 2
    assert result["wrong"] == 1
    assert result["accuracy"] == 67
    assert result["avg_duration_ms"] == 200


def test_empty_records_have_zero_accuracy():
    result = compute_score_summary([])
    assert result["accuracy"] == 0
    assert result["avg_duration_ms"] == 0
