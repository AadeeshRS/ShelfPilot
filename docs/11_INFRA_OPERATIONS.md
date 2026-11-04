# 11 — Infrastructure, Deployment and Operations

## Environment plan

| Environment | Purpose | Services | Data policy |
|---|---|---|---|
| Local | coding and integration | API, worker, PostgreSQL, Redis, MinIO, Next, Expo; Supabase local or hosted dev | synthetic / permission-cleared fixtures only |
| CI | lint, unit, contract, security and integration tests | ephemeral PostgreSQL/Redis/MinIO, deterministic auth fixture | isolated test data only |
| Staging | end-to-end evaluation | container API/worker, private S3, Postgres, Redis, real auth, hosted web | demo-only seeded assets |
| Public portfolio | demo video / limited supervised app | same topology if budget allows | no real business/customer data |

## Local service topology

- `postgres`: single DB, migrations run as explicit deployment job, periodic backups.
- `redis`: RQ message broker, persistence enabled as appropriate; app DB stores authoritative state.
- `minio`: private `scans` bucket, bucket lifecycle cleanup, credentials only in server env.
- `api`: FastAPI + Uvicorn worker, health routes, structured logging and correlation IDs.
- `worker`: RQ consumers for scan analysis and investigation, bounded concurrency; GPU inference optional.
- `web`: Next.js with public API base URL but no database secrets.
- `mobile`: Expo dev build, Android emulator/device; API dev URL configured for emulator/network reachability.
- `auth`: Supabase project with asymmetric JWT signing keys, or a correctly configured local Supabase CLI stack; **never** fake production tokens with test signing key.

## Secrets / configuration

| Variable | Notes |
|---|---|
| `DATABASE_URL` | server and migration connection; never frontend |
| `REDIS_URL` | worker queue |
| `OBJECT_STORE_ENDPOINT`, `OBJECT_STORE_BUCKET`, `OBJECT_STORE_REGION` | MinIO/S3 per environment |
| `OBJECT_STORE_ACCESS_KEY`, `OBJECT_STORE_SECRET_KEY` | server-only; use IAM role in AWS when possible |
| `SUPABASE_JWKS_URL`, `SUPABASE_JWT_ISSUER`, `SUPABASE_JWT_AUDIENCE` | OIDC token validation |
| `LLM_PROVIDER`, `LLM_MODEL`, provider secret | server-only, may be disabled for Phase 1 |
| `INFERENCE_MODE` | `fixture` or `server_model` (never silently switch) |
| `MODEL_REGISTRY_PATH`, `MODEL_VERSION` | model artifact integrity |
| `IMAGE_MAX_BYTES`, `SCAN_RETRY_LIMIT`, `INVENTORY_MAX_AGE_HOURS` | explicit demo policy |
| `WEB_PUBLIC_API_URL`, `EXPO_PUBLIC_API_URL` | public endpoints only, no secrets |

Create an `.env.example` when coding, with placeholders and comments. Reject production startup if auth verification settings, private storage or critical secrets are absent.

## Observability

- API: HTTP status counts/p95 latency, request ID, store scoped ID in internal metrics without personal information, auth rejection and 429 rates.
- Worker: queue depth, job attempts, scan time, per-stage inference latency, model versions, failure categories, stale job recovery.
- Agent: tool count, provider latency, tokens/cost, schema errors, abstention, approval rate, policy denials; never log private full images/prompts unless consented and redacted.
- Business: scans/day, candidate anomalies, confirmed/dismissed ratio, tasks created/completed, median review time. All chart labels state measured population/window.

## Incident runbooks (minimum)

1. **Queue growing:** check Redis connectivity, worker logs, model memory and backlog; scale consumer after measuring; do not enqueue duplicates.
2. **Upload 403:** check presigned URL expiry, clock skew, bucket CORS policy, content-type/checksum mismatch; request new upload intent.
3. **Mismatch model version:** mark run failed, restore known-good model artifacts; do not serve predictions without version.
4. **Auth failures:** check issuer/audience/JWKS rotation and network; never temporarily disable auth in public env.
5. **DB unavailable:** return 503/readiness false; avoid accepting uploads with no durable scan record.
6. **Agent rate limited:** mark investigation failed/retryable; use read-only fallback, no proposed task.
7. **Stale worker lease:** reconciler safely requeues up to bounded attempts; monitor dead-letter/failure list.

## CI/CD suggestion

Pull request: Python lint/type/unit + migration check + API integration; TypeScript lint/type/unit + UI smoke; validate OpenAPI + generate TS client + compare for drift; secrets/dependency scans. Nightly: golden ML evaluation (if model artifacts available), agent 30-case eval (offline fixtures), web E2E. Release: staging migration + smoke + evidence checklist + manual promotion. Keep model weights out of normal git.

## Cloud decision

Start on one affordable AWS EC2 with Docker Compose only if adequate for demo; use managed S3 for images. ECS/Fargate is an option after reproducible deployment. GPU processing may be too expensive for 24/7 demo; make inference on-demand or use a lightweight CPU model. No cost claims until a measured estimate is documented.
