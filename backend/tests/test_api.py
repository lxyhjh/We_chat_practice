from unittest.mock import AsyncMock, patch

from fastapi.testclient import TestClient

from app.main import app
from app.models import ReportOutput


client = TestClient(app)


def test_health():
    response = client.get("/api/v1/health")
    assert response.status_code == 200
    assert response.json()["code"] == 0


@patch("app.main.generate_quiz_async")
def test_create_quiz_task(mock_generate):
    mock_generate.return_value = "task_test"
    response = client.post(
        "/api/v1/quiz/generate/async",
        json={"user_input": "什么是 RAG", "question_count": 5, "difficulty": "mixed"},
    )
    assert response.status_code == 200
    assert response.json()["data"]["task_id"] == "task_test"


@patch("app.main.generate_quiz_async")
def test_invalid_quiz_input(mock_generate):
    response = client.post(
        "/api/v1/quiz/generate/async",
        json={"user_input": "", "question_count": 5},
    )
    assert response.status_code == 422


@patch("app.main.generate_report", new_callable=AsyncMock)
def test_report_endpoint_uses_answer_records(mock_generate):
    mock_generate.return_value = ReportOutput(
        accuracy=67,
        mastered_points=["检索增强生成"],
        weak_points=["传统搜索边界"],
        three_line_summary=["RAG 使用检索增强生成。", "检索结果会影响回答质量。", "需要验证来源。"],
        advice=["复习检索和生成的边界。"],
        share_quote="把知识变成一局闯关。",
    )
    response = client.post(
        "/api/v1/report/generate",
        json={
            "quiz_id": "quiz_test",
            "topic": "RAG",
            "questions": [
                {
                    "id": "q1",
                    "type": "single",
                    "stem": "RAG 是什么？",
                    "options": [{"key": "A", "text": "检索增强生成"}, {"key": "B", "text": "数据库"}],
                    "answer": ["A"],
                    "explanation": "RAG 使用检索增强生成。",
                    "knowledge_point": "RAG 基础",
                    "difficulty": "easy",
                }
            ],
            "answer_records": [
                {"question_id": "q1", "selected_answers": ["A"], "is_correct": True, "duration_ms": 100}
            ],
        },
    )
    assert response.status_code == 200
    assert response.json()["data"]["accuracy"] == 67
