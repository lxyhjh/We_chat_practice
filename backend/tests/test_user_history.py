import time

import pytest

from app.completion import CompletionTicketError, issue_completion_ticket, verify_completion_ticket
from app.models import Question, ReportGenerateResponse


def make_quiz():
    questions = [
        Question(
            id=f"q{index}",
            type="single",
            stem=f"Question {index}?",
            options=[{"key": "A", "text": "right"}, {"key": "B", "text": "wrong"}],
            answer=["A"],
            explanation="Because A is correct.",
            knowledge_point=f"Point {index}",
            difficulty="easy",
        )
        for index in range(1, 4)
    ]
    quiz = {
        "quiz_id": "quiz_history_1",
        "title": "RAG basics",
        "summary": "Three questions",
        "questions": [question.model_dump(mode="json") for question in questions],
    }
    return quiz, questions


def completion_payload():
    quiz, questions = make_quiz()
    answers = [
        {"question_id": "q1", "selected_answers": ["A"], "duration_ms": 100},
        {"question_id": "q2", "selected_answers": ["B"], "duration_ms": 200},
        {"question_id": "q3", "selected_answers": ["A"], "duration_ms": 300},
    ]
    report = ReportGenerateResponse(
        accuracy=0,
        mastered_points=["Point 1"],
        weak_points=["Point 2"],
        three_line_summary=["Summary"],
        advice=["Review"],
        share_quote="Keep learning",
    )
    return {
        "completion_ticket": issue_completion_ticket(quiz),
        "quiz": quiz,
        "answer_records": answers,
        "report": report.model_dump(mode="json"),
    }


def test_history_calculates_score_and_experience_on_server(logged_in_client):
    client = logged_in_client
    payload = completion_payload()
    payload["answer_records"][0]["is_correct"] = False
    payload["answer_records"][1]["is_correct"] = True
    payload["report"]["accuracy"] = 0

    saved = client.post("/api/v1/users/me/history", json=payload)

    assert saved.status_code == 201
    assert saved.json()["data"]["correct_count"] == 2
    assert saved.json()["data"]["accuracy"] == 67
    assert saved.json()["data"]["xp_awarded"] == 14
    profile = client.get("/api/v1/users/me").json()["data"]
    assert profile["total_xp"] == 14
    assert profile["completed_quiz_count"] == 1


def test_history_detail_returns_saved_report_snapshot(logged_in_client):
    client = logged_in_client
    response = client.post(
        "/api/v1/users/me/history",
        json=completion_payload(),
    )
    history_id = response.json()["data"]["id"]

    detail = client.get(f"/api/v1/users/me/history/{history_id}")

    assert detail.status_code == 200
    assert detail.json()["data"]["accuracy"] == 67
    assert detail.json()["data"]["report"]["accuracy"] == 67
    assert len(detail.json()["data"]["questions"]) == 3


def test_duplicate_completion_does_not_duplicate_history_or_xp(logged_in_client):
    client = logged_in_client
    payload = completion_payload()

    first = client.post("/api/v1/users/me/history", json=payload)
    second = client.post("/api/v1/users/me/history", json=payload)

    assert first.status_code == 201
    assert second.status_code == 200
    assert first.json()["data"]["id"] == second.json()["data"]["id"]
    assert client.get("/api/v1/users/me").json()["data"]["total_xp"] == 14


def test_ticket_tampering_is_rejected_without_saving_history(logged_in_client):
    client = logged_in_client
    payload = completion_payload()
    payload["quiz"]["questions"][0]["answer"] = ["B"]

    response = client.post("/api/v1/users/me/history", json=payload)

    assert response.status_code == 400
    assert client.get("/api/v1/users/me").json()["data"]["completed_quiz_count"] == 0


def test_ticket_replay_cannot_be_claimed_by_another_account(
    client,
    monkeypatch,
):
    async def exchange(code: str):
        return {"openid": f"openid-{code}", "session_key": "secret"}

    monkeypatch.setattr("app.auth.exchange_wechat_code", exchange)
    first_login = client.post("/api/v1/auth/wechat/login", json={"code": "first"})
    first_token = first_login.json()["data"]["access_token"]
    payload = completion_payload()

    first = client.post(
        "/api/v1/users/me/history",
        json=payload,
        headers={"Authorization": f"Bearer {first_token}"},
    )
    second_login = client.post("/api/v1/auth/wechat/login", json={"code": "second"})
    second_token = second_login.json()["data"]["access_token"]
    replay = client.post(
        "/api/v1/users/me/history",
        json=payload,
        headers={"Authorization": f"Bearer {second_token}"},
    )

    assert first.status_code == 201
    assert replay.status_code == 409
    assert replay.json()["code"] != 0
    history_id = first.json()["data"]["id"]
    assert client.get(
        f"/api/v1/users/me/history/{history_id}",
        headers={"Authorization": f"Bearer {second_token}"},
    ).status_code == 404


def test_history_is_private_and_paginated(logged_in_client):
    client = logged_in_client
    for index in range(3):
        payload = completion_payload()
        payload["quiz"]["quiz_id"] = f"quiz_history_{index}"
        payload["completion_ticket"] = issue_completion_ticket(payload["quiz"])
        client.post("/api/v1/users/me/history", json=payload)

    first_page = client.get("/api/v1/users/me/history", params={"limit": 2})

    assert first_page.status_code == 200
    assert len(first_page.json()["data"]["items"]) == 2
    cursor = first_page.json()["data"]["next_cursor"]
    second_page = client.get(
        "/api/v1/users/me/history",
        params={"limit": 2, "cursor": cursor},
    )
    assert len(second_page.json()["data"]["items"]) == 1


def test_invalid_answers_are_rejected(logged_in_client):
    client = logged_in_client
    payload = completion_payload()
    payload["answer_records"][0]["selected_answers"] = ["UNKNOWN"]

    response = client.post("/api/v1/users/me/history", json=payload)

    assert response.status_code == 422
    assert client.get("/api/v1/users/me").json()["data"]["completed_quiz_count"] == 0


def test_completion_ticket_expires(monkeypatch, ticket_secrets):
    quiz, _ = make_quiz()
    now = int(time.time())
    monkeypatch.setattr("app.completion.time.time", lambda: now)
    ticket = issue_completion_ticket(quiz)
    monkeypatch.setattr(
        "app.completion.time.time",
        lambda: now + 24 * 60 * 60,
    )

    with pytest.raises(CompletionTicketError, match="已过期"):
        verify_completion_ticket(ticket, quiz)


def test_protected_history_endpoints_reject_guests(client):
    payload = completion_payload()
    assert client.get("/api/v1/users/me/history").status_code == 401
    assert client.get("/api/v1/users/me/history/some-id").status_code == 401
    assert client.post("/api/v1/users/me/history", json=payload).status_code == 401
    assert client.delete("/api/v1/users/me").status_code == 401


def test_duplicate_submission_keeps_original_snapshot_unchanged(logged_in_client):
    client = logged_in_client
    first = client.post("/api/v1/users/me/history", json=completion_payload())
    assert first.status_code == 201
    original_id = first.json()["data"]["id"]

    # 重复提交同 quiz_id，但题库标题与报告内容均被篡改（ticket 重新签发以通过校验）
    retry_payload = completion_payload()
    retry_payload["quiz"]["title"] = "Tampered Title"
    retry_payload["report"]["share_quote"] = "Tampered quote"
    retry_payload["completion_ticket"] = issue_completion_ticket(retry_payload["quiz"])

    retry = client.post("/api/v1/users/me/history", json=retry_payload)

    assert retry.status_code == 200
    assert retry.json()["data"]["id"] == original_id
    assert retry.json()["data"]["title"] == "RAG basics"
    detail = client.get(f"/api/v1/users/me/history/{original_id}").json()["data"]
    assert detail["title"] == "RAG basics"
    assert detail["report"]["share_quote"] == "Keep learning"
    assert client.get("/api/v1/users/me").json()["data"]["total_xp"] == 14


def test_history_list_orders_by_completion_time_descending(client, logged_in_client, monkeypatch):
    client = logged_in_client
    from datetime import datetime

    clock = iter([
        datetime(2026, 1, 1, 10, 0, 0),
        datetime(2026, 1, 1, 11, 0, 0),
        datetime(2026, 1, 1, 12, 0, 0),
    ])
    monkeypatch.setattr("app.user_routes.utcnow", lambda: next(clock))

    for index in range(3):
        payload = completion_payload()
        payload["quiz"]["quiz_id"] = f"quiz_order_{index}"
        payload["completion_ticket"] = issue_completion_ticket(payload["quiz"])
        assert client.post("/api/v1/users/me/history", json=payload).status_code == 201

    page = client.get("/api/v1/users/me/history")

    assert page.status_code == 200
    assert [item["quiz_id"] for item in page.json()["data"]["items"]] == [
        "quiz_order_2",
        "quiz_order_1",
        "quiz_order_0",
    ]


def test_profile_xp_sums_across_multiple_rounds(logged_in_client):
    client = logged_in_client

    first = completion_payload()
    first["quiz"]["quiz_id"] = "quiz_xp_a"
    first["completion_ticket"] = issue_completion_ticket(first["quiz"])
    assert client.post("/api/v1/users/me/history", json=first).status_code == 201

    second = completion_payload()
    second["quiz"]["quiz_id"] = "quiz_xp_b"
    second["completion_ticket"] = issue_completion_ticket(second["quiz"])
    # 第二局只答对 1 题：XP = 10 + 2
    second["answer_records"][0]["selected_answers"] = ["B"]
    assert client.post("/api/v1/users/me/history", json=second).status_code == 201

    profile = client.get("/api/v1/users/me").json()["data"]
    assert profile["total_xp"] == 26
    assert profile["completed_quiz_count"] == 2
