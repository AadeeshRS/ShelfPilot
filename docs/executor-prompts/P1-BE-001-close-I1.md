# Executor prompt — ShelfPilot P1-BE-001 I1 readiness fix

This prompt records the completed bootstrap recheck. I1 was accepted on `680bdb3`. Use the [P1-BE-002 executor prompt](P1-BE-002-identity-and-store-membership.md) for current implementation.

> In `D:\Code playground\ShelfPilot`, act as the sole Phase 1 implementer for `P1-BE-001`. Close the Redis settings defect reported in I1, run the relevant checks, and submit evidence for reviewer acceptance. The local Docker bootstrap and canonical JPEGs are already implemented. Continue from that work.

## 1. Confirm the starting point

- Read [repository instructions](../../AGENTS.md), [README](../../README.md), [charter](../00_PROJECT_CHARTER.md), [delivery plan](../10_DELIVERY_PLAN.md), [I1 review](../planning/08_PROGRESS_TRACKER.md#i1-bootstrap-review--2026-12-12-utc), and [executor bootstrap handoff](../handoffs/agent-b/P1-BE-001-2026-12-12.md). Read the relevant probe responses in [OpenAPI](../../contracts/openapi.yaml) and the [API behavior](../03_API_CONTRACT.md#status-code--guardrails).
- Check the actual HEAD, staged and unstaged work, and the current tests. The reviewed bootstrap commit is `1c90d3eb03c4cd34ef628e0d94ceb7e0f66a0eec`. Preserve existing local documentation edits. If a newer commit already contains the fix, verify it and supply the handoff instead of duplicating the work.
- Confirm the frozen [OpenAPI v1.1.0](../../contracts/openapi.yaml) SHA-256 is `d2e64d5386448fb098c406602ad4d149a80c4232c5f0ec3f489e00100a92b255`. Confirm the [generated types](../../contracts/generated/typescript/schema.d.ts) SHA-256 is `3a528c065dcca72ab043561c41ba1e6c905d43859e0b5851408dc413d2511c3c`.

## 2. Reproduce and fix settings validation

On the reviewed checkout, [`Settings.validate_redis_url`](../../services/api/src/shelfpilot_api/config.py) accepts synthetic values such as `redis://127.0.0.1:6379/0?db=invalid` and `redis://127.0.0.1:6379/0?socket_timeout=invalid`. When PostgreSQL is healthy, the async Redis client rejects those options as it initializes. [`/readyz`](../../services/api/src/shelfpilot_api/readiness.py) then emits a plain HTTP 500. The expected fix is to reject these settings before API startup, with a sanitized configuration error.

1. In [`test_config.py`](../../services/api/tests/test_config.py), add a parameterized regression that sets `REDIS_URL` with both invalid query options. Use a dummy password such as `unit-test-only`. Require a `ValidationError` on settings load, a stable error message, and absence of the dummy password from the rendered startup error. Run the new cases against the original code to see them fail for the expected reason.
2. In [`config.py`](../../services/api/src/shelfpilot_api/config.py), keep the current `RedisDsn` and `SecretStr` behavior. Use the already-pinned async Redis URL parser used by its connection pool, `redis.asyncio.connection.parse_url`, to validate locally parsed options as well. This parser requires no network connection. Convert its invalid-URL error to the existing sanitized settings error without attaching the raw cause. Check the current installed Redis version and mypy output before choosing any additional abstraction.
3. Keep missing `REDIS_URL` valid for local development without a queue. Keep valid authenticated URLs and valid numeric query options working and preserve credential masking. Extend the existing positive coverage if needed. Keep the readiness timeout, empty `200` when ready, and typed JSON `503` for a configured but unavailable dependency. Keep `/healthz` independent of DB and queue availability while the process is running.

Expect a small diff to API settings and settings tests. Keep the frozen OpenAPI, generated types, fixture files and database schema intact. Identity, Alembic, Supabase, frontend work, scan jobs and later phases are separate packages. Use no sub-agents. This assignment needs no hosted API key.

## 3. Verify the fix

Run from the repository root in PowerShell. Use the existing workspace environment and pinned tools. Stop and diagnose a failing command before treating the set as verified.

~~~powershell
git status --short --branch
git log -4 --oneline
git diff --stat
git diff --cached --stat
Get-FileHash -Algorithm SHA256 -LiteralPath contracts/openapi.yaml,contracts/generated/typescript/schema.d.ts

uv run --frozen --package shelfpilot-api --extra dev python -m pytest -c services/api/pyproject.toml services/api/tests/test_config.py -k redis -v
.\scripts\check.ps1
.\scripts\check-db.ps1
uv lock --check
uv run --no-project contracts/fixtures/validate.py
npx --yes @redocly/cli@2.88.0 lint contracts/openapi.yaml --extends minimal
npx --yes openapi-typescript@7.10.1 contracts/openapi.yaml --array-length --output contracts/generated/typescript/schema.d.ts --check
npx --yes --package typescript@5.9.3 tsc --strict --noEmit contracts/fixtures/types.ts
docker version --format '{{.Server.Version}}'
uv run --frozen --package shelfpilot-api --extra dev python scripts/bootstrap-runtime.py --test
Get-FileHash -Algorithm SHA256 -LiteralPath contracts/openapi.yaml,contracts/generated/typescript/schema.d.ts
git diff --check
~~~

- [The original handoff](../handoffs/agent-b/P1-BE-001-2026-12-12.md#reproduction-and-results) gives the Windows cache and test-temp workarounds. Use the existing ignored `.venv/uv-cache`, a fresh pytest base directory under `.venv`, and installed tools under `.venv/contract-tools/node_modules/.bin` if default cache access fails. Turn off offline mode for any command that genuinely needs an uncached dependency and has approved network access.
- The separate DB check needs the local PostgreSQL service and its existing private env file. If the DB is stopped, use [the existing setup](../../infra/README.md) to restart it with its volume.
- Run Docker smoke in a Docker-enabled session. The existing test script owns a fresh isolated project and verifies the worker job, readiness during separate PostgreSQL and Redis outages, restricted DB role, private storage behavior and log redaction. Preserve development volumes and credentials. If engine access is denied, record the exact error and leave the runtime check pending on the fix revision.
- Expect the validator to pass the 36 contract examples, four operation/header assertions and both canonical JPEG checks. Confirm the two frozen hashes match the start of the run. Record the actual Python test count. Report GitHub-hosted CI separately if it has yet to run.

## 4. Hand back I1

Leave a dated follow-up under `docs/handoffs/agent-b/`, linked to the [original bootstrap handoff](../handoffs/agent-b/P1-BE-001-2026-12-12.md). Identify the fix revision and report the changed files, before/after result for both inputs, redaction check, exact commands, actual test counts, Docker/CI evidence, and any pending check. Record API and migration impact and both unchanged hashes. Include sanitized text output for a failure. No screenshots are needed for this backend slice.

Hand this review back after the fix. The reviewer records I1 acceptance in the tracker. The next assignment after release is `P1-BE-002`, verified identity and store membership with `GET /v1/me` and `GET /v1/stores`. [Next package in the master plan](../planning/02_MASTER_EXECUTION_PLAN.md#p1-be-002--verified-identity-and-object-authorization)
