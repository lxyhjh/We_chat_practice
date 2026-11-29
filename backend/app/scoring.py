from app.models import AnswerRecord


def compute_score_summary(answer_records: list[AnswerRecord]) -> dict:
    total = len(answer_records)
    correct = sum(1 for record in answer_records if record.is_correct)
    accuracy = round(correct / total * 100) if total else 0
    avg_duration = (
        round(sum(record.duration_ms for record in answer_records) / total)
        if total
        else 0
    )
    return {
        "total": total,
        "correct": correct,
        "wrong": total - correct,
        "accuracy": accuracy,
        "avg_duration_ms": avg_duration,
    }
