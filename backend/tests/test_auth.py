from unittest.mock import AsyncMock

import pytest


def test_wechat_login_creates_user_without_exposing_provider_secrets(client, monkeypatch):
    exchange = AsyncMock(return_value={
        "openid": "openid-one",
        "session_key": "private-session-key",
    })
    monkeypatch.setattr("app.auth.exchange_wechat_code", exchange)

    response = client.post(
        "/api/v1/auth/wechat/login",
        json={"code": "single-use-code"},
    )

    assert response.status_code == 200
    payload = response.json()["data"]
    assert payload["access_token"]
    assert payload["refresh_token"]
    assert "openid" not in response.text
    assert "private-session-key" not in response.text
    exchange.assert_awaited_once_with("single-use-code")


def test_repeat_wechat_login_restores_same_user(client, monkeypatch):
    exchange = AsyncMock(return_value={"openid": "openid-one", "session_key": "secret"})
    monkeypatch.setattr("app.auth.exchange_wechat_code", exchange)

    first = client.post("/api/v1/auth/wechat/login", json={"code": "code-1"})
    second = client.post("/api/v1/auth/wechat/login", json={"code": "code-2"})

    assert first.status_code == second.status_code == 200
    assert first.json()["data"]["user"]["id"] == second.json()["data"]["user"]["id"]


def test_profile_requires_valid_session(client):
    assert client.get("/api/v1/users/me").status_code == 401
    assert client.get(
        "/api/v1/users/me",
        headers={"Authorization": "Bearer invalid"},
    ).status_code == 401


def test_login_session_refresh_rotation_and_logout(client, monkeypatch):
    async def exchange(code: str):
        return {"openid": "openid-one", "session_key": "secret"}

    monkeypatch.setattr("app.auth.exchange_wechat_code", exchange)
    login = client.post("/api/v1/auth/wechat/login", json={"code": "first"})
    assert login.status_code == 200
    first = login.json()["data"]

    refreshed = client.post(
        "/api/v1/auth/refresh",
        json={"refresh_token": first["refresh_token"]},
    )
    assert refreshed.status_code == 200
    second = refreshed.json()["data"]
    assert second["refresh_token"] != first["refresh_token"]
    assert client.post(
        "/api/v1/auth/refresh",
        json={"refresh_token": first["refresh_token"]},
    ).status_code == 401

    logout = client.post(
        "/api/v1/auth/logout",
        headers={"Authorization": f"Bearer {second['access_token']}"},
    )
    assert logout.status_code == 200
    assert client.get(
        "/api/v1/users/me",
        headers={"Authorization": f"Bearer {second['access_token']}"},
    ).status_code == 401


def test_guest_core_flow_remains_available(client):
    response = client.get("/api/v1/health")
    assert response.status_code == 200
    assert response.json()["code"] == 0


def test_account_deletion_revokes_session_and_removes_profile(logged_in_client):
    client = logged_in_client
    from test_user_history import completion_payload

    saved = client.post("/api/v1/users/me/history", json=completion_payload())
    assert saved.status_code == 201
    response = client.delete("/api/v1/users/me")
    assert response.status_code == 200
    assert client.get("/api/v1/users/me").status_code == 401

    login = client.post("/api/v1/auth/wechat/login", json={"code": "test-code"})
    assert login.status_code == 200
    client.headers.update({
        "Authorization": f"Bearer {login.json()['data']['access_token']}"
    })
    profile = client.get("/api/v1/users/me").json()["data"]
    assert profile["total_xp"] == 0
    assert profile["completed_quiz_count"] == 0


def test_wechat_provider_failure_is_not_reported_as_success(client, monkeypatch):
    from app.auth import WechatLoginError

    async def fail(code: str):
        raise WechatLoginError("wechat unavailable")

    monkeypatch.setattr("app.auth.exchange_wechat_code", fail)
    response = client.post("/api/v1/auth/wechat/login", json={"code": "code"})
    assert response.status_code >= 400
    assert response.json()["code"] != 0


def test_test_login_creates_and_reuses_test_account(client, monkeypatch):
    from app.config import get_settings

    monkeypatch.setenv("TEST_LOGIN_ENABLED", "true")
    get_settings.cache_clear()

    first = client.post("/api/v1/auth/test/login")
    second = client.post("/api/v1/auth/test/login")

    assert first.status_code == second.status_code == 200
    assert first.json()["data"]["access_token"]
    assert first.json()["data"]["refresh_token"]
    assert first.json()["data"]["user"]["id"] == second.json()["data"]["user"]["id"]


def test_test_login_disabled_is_rejected(client, monkeypatch):
    from app.config import get_settings

    monkeypatch.setenv("TEST_LOGIN_ENABLED", "false")
    get_settings.cache_clear()

    response = client.post("/api/v1/auth/test/login")

    assert response.status_code == 403
    assert response.json()["code"] != 0


def test_test_account_can_save_history_and_earn_xp(client, monkeypatch):
    from app.config import get_settings
    from test_user_history import completion_payload

    monkeypatch.setenv("TEST_LOGIN_ENABLED", "true")
    get_settings.cache_clear()

    login = client.post("/api/v1/auth/test/login")
    token = login.json()["data"]["access_token"]
    headers = {"Authorization": f"Bearer {token}"}

    saved = client.post(
        "/api/v1/users/me/history",
        json=completion_payload(),
        headers=headers,
    )
    assert saved.status_code == 201

    profile = client.get("/api/v1/users/me", headers=headers).json()["data"]
    assert profile["total_xp"] == 14
    assert profile["completed_quiz_count"] == 1
