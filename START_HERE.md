# Start here: type the first backend slice

The repository setup is prepared for you. The assistant created the folders,
Python packaging/configuration, pinned dependencies, lockfile, setup/check/dev
scripts and bootstrap CI. You type the application behavior and its tests.

This is a single-CLI manual learning workflow authorized after the planning
review. It does not release Gate A or approve outstanding public contract,
storage, dataset, provider or business-policy changes.

## Already prepared

- Python 3.12 isolated environment at .venv (not committed).
- Root uv workspace and uv.lock; services/api is the only active member.
- API package skeleton; main.py and test_health.py contain only exercise notes.
- apps/mobile, apps/web, services/worker, ml, infra and contracts fixture/client
  directories are reserved and tracked, not implemented applications.
- The bootstrap GitHub Actions job checks installation/lint/types only.
  Application tests are NOT RUN until you type the exercise.

Do not retype the .gitignore or either pyproject.toml from the earlier chat.
Use the files already created here.

## Exercise 1: services/api/src/shelfpilot_api/main.py

Replace its placeholder docstring with:

~~~python
from fastapi import FastAPI, Response, status


def create_app() -> FastAPI:
    application = FastAPI(
        title="ShelfPilot API",
        version="1.0.0",
        docs_url=None,
        redoc_url=None,
        openapi_url=None,
    )

    @application.get(
        "/healthz",
        operation_id="getLiveness",
        response_class=Response,
    )
    def get_liveness() -> Response:
        return Response(status_code=status.HTTP_200_OK)

    return application


app = create_app()
~~~

The factory builds a fresh application for each test. The liveness probe is
public and returns an empty 200, matching the existing OpenAPI operation.
It does not claim database/queue readiness. Generated documentation endpoints
are disabled so the repository contract remains the public authority.

## Exercise 2: services/api/tests/test_health.py

Replace its placeholder docstring with:

~~~python
import pytest
from fastapi.testclient import TestClient

from shelfpilot_api.main import create_app


def test_liveness_returns_200_without_authentication() -> None:
    with TestClient(create_app()) as client:
        response = client.get("/healthz")

    assert response.status_code == 200
    assert response.content == b""


@pytest.mark.parametrize(
    "path",
    ["/docs", "/redoc", "/openapi.json"],
)
def test_generated_documentation_is_not_exposed(path: str) -> None:
    with TestClient(create_app()) as client:
        response = client.get(path)

    assert response.status_code == 404
~~~

The first test checks the public response. The second is three separate cases
checking that generated documentation is not exposed. Expected result after
typing: four passing tests, not a claim that they have already run.

## Run after typing

From the repository root in PowerShell:

~~~powershell
.\scripts\check.ps1
.\scripts\dev-api.ps1
~~~

In another terminal:

~~~powershell
curl.exe -i http://127.0.0.1:8000/healthz
~~~

Expected HTTP result: 200 OK, empty body. Stop the server with Ctrl+C.
The assistant has not started the server for you.

If PowerShell policy blocks a script, run its commands directly without changing
machine-wide execution policy:

~~~powershell
uv run --frozen --package shelfpilot-api --extra dev python -m pytest -c services/api/pyproject.toml services/api/tests
uv run --frozen --package shelfpilot-api --extra dev uvicorn shelfpilot_api.main:app --reload --host 127.0.0.1 --port 8000
~~~

Send the assistant your actual test/lint/type output for review.

## Recreate the environment later

The lockfile is committed; .venv is local only. With uv 0.12.5 available:

~~~powershell
.\scripts\setup.ps1
~~~

For a new machine without uv, install the pinned tool into your chosen Python
tool environment with python -m pip install uv==0.12.5 first.

## Current limits

No authentication, database, worker, private upload, model, agent, frontend or
deployment is implemented. Existing planning blockers remain visible in
docs/planning/09_DECISIONS_AND_BLOCKERS.md. Only setup checks can currently pass;
the normal check script deliberately rejects an empty application test suite.
