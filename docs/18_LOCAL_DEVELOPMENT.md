# 18 — Local Development and Bootstrap Contract

**This is a proposed implementation setup**, not executable commands for a repo that already exists. After Phase 1 scaffolding, the backend CLI agent must replace placeholders with tested commands and preserve this runbook.

## Prerequisites (proposed)

- Git, Docker Engine/Desktop + Compose, Python 3.12, Node.js current LTS, pnpm or npm (choose one package manager and lock), Android Studio/emulator or Android device.
- Local/hosted Supabase project for dev authentication, using test-only users. Configure **asymmetric ES256/RS256 signing keys** so JWKS verification works; default legacy HS256 projects may not expose public keys. Supabase local CLI stack is optional; if hosted, clearly document setup and don't commit credentials.
- Optional CUDA-enabled GPU for training; first deterministic fixture run needs none.

## Bootstrap sequence to be implemented

```bash
# Intended workflow after repository scaffolding. Commands are placeholders until implemented:
cp .env.example .env
# Fill development endpoints, auth JWT settings, storage credentials.
docker compose up -d postgres redis minio
# Run Alembic migrations and seed approved demo store/users/planograms.
# Run API + worker processes and Next.js dev server.
# Build an Expo Android development client and start the bundler.
# Run `pytest`, TypeScript checks, OpenAPI validation, integration smoke tests.
```

Backend agent must provide *exact* working copy/paste CLI commands (`make dev`, `make test`, etc.) and explain Android emulator networking (`10.0.2.2` to host) where relevant. No hardcoded private IP or shared credentials.

## Local fixture identities / assets

- One tenant `Demo Retail`, one store `Demo Store A`, 2–4 shelves, 10–20 demo SKUs and 3 test roles.
- Fixtures are generated using deterministic seed UUIDs and documented test user IDs. **Do not use real brand-owned photos in repo without permissions.**
- `fixture_good_full_shelf.jpg`: full coverage with one intentional planogram mismatch.
- `fixture_cropped.jpg`: incomplete shelf, must yield inconclusive.
- Synthetic inventory snapshots explicitly marked `synthetic` and time-frozen in test runs to avoid accidental staleness.

## Smoke test protocol

1. Confirm `/healthz`, `/readyz`, database migrations, private object bucket, and worker status.
2. Log in as associate; choose demo store/shelf.
3. Capture/submit the known fixture; check presigned upload/complete, status transition and overlay.
4. Log in as manager; confirm anomaly; in Phase 2 run agent and approve one task.
5. Retry approval with same idempotency key; assert same task.
6. Try approval as associate; assert denial.
7. Upload cropped fixture; assert no actionable high-confidence missing anomaly.
8. Inspect logs to ensure no token, signed URL or raw photo leaked.

## Debugging contract

Any failure report includes tool versions, current branch, environment label, commands run, failing request_id/scan_id, sanitized logs, expected vs observed result, and linked screenshot if UI. No credentials or user PII pasted into handoff notes.
