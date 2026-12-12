# Phase 1 backend baseline

Executed on 2026-12-12 UTC in the local `main` worktree based on `84976be09f02c2857548381bad29786fca66dcc5`. The liveness repair and database lesson are locally tested. P1-BE-001 remains in progress pending independent review and the rest of bootstrap.

## Changes

- API. `services/api/src/shelfpilot_api/main.py` restores `getLiveness`. `config.py` validates the optional `postgresql+psycopg` URL and masks credential values in representations and printed validation errors. `database.py` builds the engine on demand and provides a read-only connectivity probe with a sanitized failure message.
- Tests. `services/api/tests/conftest.py`, `test_config.py`, `test_health.py`, `test_database.py` and `integration/test_postgres.py` cover liveness, settings isolation, database URL handling and the real application role. The integration directory's empty placeholder was removed.
- Local setup. `infra/compose.yaml` accepts a loopback port override shown in `.env.postgres.example`. `scripts/setup-db.ps1`, `scripts/check-db.ps1`, `scripts/check.ps1` and `scripts/dev-api.ps1` report their current behavior. This machine uses 15433 in its two ignored database settings files after Windows refused 5433. The Compose default is 5433. PostgreSQL is running locally with its named volume.
- Documentation. `README.md`, `START_HERE.md`, `infra/README.md`, lessons 02 and 03, the progress tracker, and the remaining plan now point to the current checkpoint. Onboarding's outdated code blocks were removed. The planning evidence still references the original manifest and prompt, so both are retained.

The public contract SHA-256 is `1bfe3067cc62b8b1d8f08181088f0702e3a720c3582468030a85f457d6d48196`. This work adds neither schema migrations nor dependencies. Credentials and the named volume were preserved. The connection code expects configured PostgreSQL credentials when called, while liveness remains available without database configuration.

## Evidence and reproduction

Run from the repository root with Python 3.12.5, uv 0.12.5 and Docker Engine 28.3.2. This session redirected the uv cache and gave pytest a unique writable base path after the Windows temp directory denied access.

~~~powershell
$env:UV_CACHE_DIR = Join-Path $PWD '.venv/uv-cache'
$env:PYTEST_ADDOPTS = '-p no:cacheprovider --tb=short --basetemp="' + (Join-Path $PWD ('.venv/pytest-' + [guid]::NewGuid())) + '"'
.\scripts\check.ps1
docker version --format '{{.Server.Version}}'
.\scripts\setup-db.ps1
$env:PYTEST_ADDOPTS = '-p no:cacheprovider --tb=short --basetemp="' + (Join-Path $PWD ('.venv/pytest-' + [guid]::NewGuid())) + '"'
.\scripts\check-db.ps1
~~~

- After the liveness repair, `check.ps1` passed lint, formatting, mypy, package imports and **16 tests**.
- After database implementation, `check.ps1` passed the same checks and **27 tests with one integration case deselected**. The run supplied `invalid-unit-test-sentinel` as the inherited `DATABASE_URL` to verify isolation.
- `setup-db.ps1` initially failed to bind 5433, then succeeded using the documented 15433 override. `check-db.ps1` passed **one real integration test**. It ran `SELECT 1`, confirmed `shelfpilot_app`, and checked that the role cannot act as superuser, create databases or roles, or create objects in the public schema.
- A temporary loopback Uvicorn instance served an empty HTTP 200 from `/healthz` and HTTP 404 from `/docs`, `/redoc` and `/openapi.json`. Reproduce with `.\scripts\dev-api.ps1` and `curl.exe -i http://127.0.0.1:8000/healthz`. The temporary API instance was stopped.

Gate A awaits decisions D01–D04 and sign-off on the contract revision. Remote CI, later gates and independent review have not run. There is no interface screenshot for this backend checkpoint.
