# 18 — Local Development and Bootstrap Contract

The Phase 1 backend bootstrap runs locally with Docker Compose. See
[infrastructure setup](../infra/README.md) for the isolated smoke test and
runtime configuration.

## Prerequisites (proposed)

- Git, Docker Engine/Desktop + Compose, Python 3.12, Node.js current LTS, pnpm or npm (choose one package manager and lock), Android Studio/emulator or Android device.
- Local/hosted Supabase project for dev authentication, using test-only users. Configure **asymmetric ES256/RS256 signing keys** so JWKS verification works; default legacy HS256 projects may not expose public keys. Supabase local CLI stack is optional; if hosted, clearly document setup and don't commit credentials.
- Optional CUDA-enabled GPU for training; first deterministic fixture run needs none.

## Bootstrap sequence

Run from the repository root in PowerShell.

~~~powershell
.\scripts\setup.ps1
.\scripts\setup-db.ps1
uv run --frozen --package shelfpilot-api --extra dev python scripts/bootstrap-runtime.py
~~~

This starts PostgreSQL, authenticated Redis, private Garage storage, the
FastAPI probes, and the RQ worker. Later packages add application endpoints,
migrations and seed data. The Android scan integration will issue signed
upload URLs using a host the emulator can reach, typically `10.0.2.2` for
loopback services running on its host.

## Local fixture identities / assets

- One tenant `Demo Retail`, one store `Demo Store A`, 2–4 shelves, 10–20 demo SKUs and 3 test roles.
- Fixtures are generated using deterministic seed UUIDs and documented test user IDs. **Do not use real brand-owned photos in repo without permissions.**
- `fixture_good_full_shelf.jpg`: full coverage with one intentional planogram mismatch.
- `fixture_cropped.jpg`: incomplete shelf, must yield inconclusive.
- [Canonical manifest](../contracts/fixtures/seed_manifest.json) with exact JPEG
  hashes, dimensions, and expected API responses.
- Synthetic inventory snapshots explicitly marked `synthetic` and time-frozen in test runs to avoid accidental staleness.

## Smoke test protocol for the integrated demo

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
