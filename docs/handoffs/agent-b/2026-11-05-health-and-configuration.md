# Health review and configuration lesson handoff

Date: 2026-11-05. Scope: review user-authored health slice; prepare mechanical setup and teaching material for configuration. P1-BE-001 remains IN_PROGRESS. No sub-agents.

## Revision and ownership

HEAD: 84976be09f02c2857548381bad29786fca66dcc5, plus uncommitted user-authored main.py/test_health.py and current setup/documentation changes. No user code committed or pushed in this turn.

Health main.py SHA-256 at review: 590e8d58b38225057f57c485df8fb41e439e40ec0d125bbe2a888d38d91aff1c
Health test_health.py SHA-256 at review: a3d34aaabf83d1840615b87022a252bc5715b10f4c6f00a7947baad81f5a55da

The user retains authorship of product code/tests. Only a formatting-only rewrite of the existing health test was performed after a recheck found a compact parametrize block. Main application behavior was not changed.

## Files and setup

Updated services/api/pyproject.toml and uv.lock: pydantic-settings==2.16.2, explicit already-locked pydantic==2.14.2; python-dotenv==1.2.4 transitively. Dependencies/licenses/rationale in docs/SETUP_DEPENDENCIES.md.

Created placeholder-only config.py, tests/conftest.py and tests/test_config.py. Complete code/instructions: docs/lessons/02_CONFIGURATION.md. User will update main.py themselves. Updated .env.example and created ignored .env from it only because no .env existed; no credentials included. Existing API contract unchanged, no migrations/new public routes.

Updated scripts/check.ps1 wording and .github/workflows/bootstrap.yml to require actual application tests on future pushes. START_HERE.md and the canonical progress tracker now describe completed health evidence and the pending lesson.

## Actual verification

1. Initial .\scripts\check.ps1: lint/format/types/imports PASS; 4 tests PASS (one existing HTTPX deprecation warning).
2. uv add --package shelfpilot-api pydantic-settings==2.16.2 pydantic==2.14.2: exit 0, resolved 33 packages; installed settings/dotenv, rebuilt editable API.
3. A later check found formatting-only drift in test_health.py; normalized using Ruff format. No behavior correction.
4. Final .\scripts\check.ps1: exit 0; Ruff lint PASS, 6 files formatted, mypy PASS in 3 source files, package imports PASS; 4 tests passed in 0.59s (same warning).

Configuration lesson implementation/tests: NOT RUN, placeholders only. Expected 16 total cases after the user types the lesson, not an achieved result. New CI has not run remotely. No database/auth/storage/worker/model/provider tests claimed.

## Continue and recover

Type config.py -> conftest.py -> test_config.py -> main.py changes in lesson order. Run the provided Ruff fix/format commands and .\scripts\check.ps1. Local environment supports only local/test, fixture inference and disabled LLM; limits match the existing 8 MiB policy. These restrictions do not redefine the wire contract.

No Gate A contract/storage decisions approved. Next infrastructure slice after the typed settings are reviewed: PostgreSQL configuration/connection. Preserve all user work; use the lockfile/setup.ps1 for dependency recovery. Do not drop databases or reset/overwrite source to fix tests.
