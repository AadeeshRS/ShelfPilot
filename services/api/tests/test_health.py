import asyncio
from unittest.mock import AsyncMock, Mock
from uuid import UUID

import pytest
from fastapi import FastAPI
from fastapi.testclient import TestClient
from psycopg import OperationalError
from redis.exceptions import ConnectionError as RedisConnectionError


@pytest.fixture
def app() -> FastAPI:
    from shelfpilot_api.main import create_app

    return create_app()


def test_liveness_returns_200_without_authentication(app: FastAPI) -> None:
    with TestClient(app) as client:
        response = client.get("/healthz")

    assert response.status_code == 200
    assert response.content == b""
    assert app.openapi()["paths"]["/healthz"]["get"]["operationId"] == "getLiveness"


def test_readiness_returns_empty_200(app: FastAPI, monkeypatch: pytest.MonkeyPatch) -> None:
    postgres, redis = Mock(), AsyncMock()
    monkeypatch.setattr("shelfpilot_api.readiness.check_postgres", postgres)
    monkeypatch.setattr("shelfpilot_api.readiness.check_redis", redis)
    with TestClient(app) as client:
        response = client.get("/readyz")

    assert response.status_code == 200
    assert response.content == b""
    postgres.assert_called_once_with(app.state.settings)
    redis.assert_awaited_once_with(app.state.settings)
    assert app.openapi()["paths"]["/readyz"]["get"]["operationId"] == "getReadiness"


def test_unconfigured_api_is_live_but_not_ready(app: FastAPI) -> None:
    with TestClient(app) as client:
        assert client.get("/healthz").status_code == 200
        assert client.get("/readyz").status_code == 503


@pytest.mark.parametrize("dependency", ["postgres", "redis", "deadline"])
def test_readiness_failure_is_typed_and_liveness_survives(
    app: FastAPI,
    monkeypatch: pytest.MonkeyPatch,
    caplog: pytest.LogCaptureFixture,
    dependency: str,
) -> None:
    postgres, redis = Mock(), AsyncMock()
    if dependency == "postgres":
        postgres.side_effect = OperationalError("private-db-details")
    elif dependency == "redis":
        redis.side_effect = RedisConnectionError("private-redis-details")
    else:
        monkeypatch.setattr("shelfpilot_api.readiness.READINESS_TIMEOUT", 0.01)

        async def stalled_queue(*_args: object) -> None:
            await asyncio.sleep(10)

        redis.side_effect = stalled_queue
    monkeypatch.setattr("shelfpilot_api.readiness.check_postgres", postgres)
    monkeypatch.setattr("shelfpilot_api.readiness.check_redis", redis)

    with TestClient(app) as client:
        response = client.get("/readyz")
        liveness = client.get("/healthz")

    assert response.status_code == 503
    assert liveness.status_code == 200
    error = response.json()["error"]
    assert UUID(error["request_id"])
    assert error == {
        "code": "SERVICE_UNAVAILABLE",
        "message": "A required dependency is unavailable.",
        "request_id": error["request_id"],
        "details": {"retryable": True},
    }
    assert "private-" not in response.text
    assert "private-" not in caplog.text


@pytest.mark.parametrize(
    "path",
    ["/docs", "/redoc", "/openapi.json"],
)
def test_generated_documentation_is_not_exposed(app: FastAPI, path: str) -> None:
    with TestClient(app) as client:
        response = client.get(path)

    assert response.status_code == 404
