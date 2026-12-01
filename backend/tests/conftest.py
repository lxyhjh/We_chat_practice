import asyncio

import pytest
from fastapi.testclient import TestClient
from sqlalchemy import event
from sqlalchemy.ext.asyncio import async_sessionmaker, create_async_engine
from sqlalchemy.pool import StaticPool

from app.config import get_settings
from app.db import Base, get_session
from app.main import app


@pytest.fixture
def ticket_secrets(monkeypatch):
    monkeypatch.setenv("COMPLETION_TICKET_SECRET", "test-ticket-secret-that-is-long-enough")
    monkeypatch.setenv("COMPLETION_TICKET_HOURS", "24")
    get_settings.cache_clear()
    yield
    get_settings.cache_clear()


@pytest.fixture
def client(monkeypatch):
    monkeypatch.setenv("JWT_SECRET", "test-jwt-secret-that-is-long-enough")
    monkeypatch.setenv("JWT_ISSUER", "test-suite")
    monkeypatch.setenv("COMPLETION_TICKET_SECRET", "test-ticket-secret-that-is-long-enough")
    monkeypatch.setenv("COMPLETION_TICKET_HOURS", "24")
    monkeypatch.setenv("WECHAT_APP_ID", "test-app-id")
    get_settings.cache_clear()
    engine = create_async_engine(
        "sqlite+aiosqlite://",
        connect_args={"check_same_thread": False},
        poolclass=StaticPool,
    )
    @event.listens_for(engine.sync_engine, "connect")
    def enable_sqlite_foreign_keys(connection, _record):
        cursor = connection.cursor()
        cursor.execute("PRAGMA foreign_keys=ON")
        cursor.close()

    session_factory = async_sessionmaker(engine, expire_on_commit=False)

    async def create_tables():
        async with engine.begin() as connection:
            await connection.run_sync(Base.metadata.create_all)

    asyncio.run(create_tables())

    async def override_get_session():
        async with session_factory() as session:
            yield session

    app.dependency_overrides[get_session] = override_get_session
    with TestClient(app) as test_client:
        yield test_client
    app.dependency_overrides.clear()
    asyncio.run(engine.dispose())
    get_settings.cache_clear()


@pytest.fixture
def logged_in_client(client, monkeypatch):
    async def exchange(code: str):
        return {"openid": f"openid-{code}", "session_key": "must-not-be-returned"}

    monkeypatch.setattr("app.auth.exchange_wechat_code", exchange)
    response = client.post("/api/v1/auth/wechat/login", json={"code": "test-code"})
    assert response.status_code == 200
    token = response.json()["data"]["access_token"]
    client.headers.update({"Authorization": f"Bearer {token}"})
    return client
