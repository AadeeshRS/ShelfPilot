import pytest
from fastapi import FastAPI
from fastapi.testclient import TestClient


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


@pytest.mark.parametrize(
    "path",
    ["/docs", "/redoc", "/openapi.json"],
)
def test_generated_documentation_is_not_exposed(app: FastAPI, path: str) -> None:
    with TestClient(app) as client:
        response = client.get(path)

    assert response.status_code == 404
