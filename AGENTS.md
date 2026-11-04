# AGENTS.md — Instructions to all coding agents

**Read `README.md`, `docs/00_PROJECT_CHARTER.md`, `docs/10_DELIVERY_PLAN.md`, and this file before coding.** Read the domain-specific spec for any assigned task. This specification takes priority over assumptions from scaffold templates.

## Hard boundaries

1. Deliver **one vertical slice at a time**. Do not implement future features unless assigned. Three project phases only; do not break execution into dozens of unreviewed phases.
2. **No sub-agents.** The independent reviewer/orchestrator plans, reviews, tests, and writes implementation prompts; it does **not** write product code. CLI agents implement explicitly assigned areas.
3. Freeze the API contract and shared types before parallel work. If blocked, propose a contract change instead of making incompatible local assumptions.
4. Backend validates all authorization and business rules. Frontend state and LLM instructions are never trusted for security or stock operations.
5. **No LLM inventory writes, purchasing or task creation without manager approval.** Actual agent tools are read-only; post-approval creation is a deterministic backend service.
6. A photo indicates **visible shelf condition**, never definitive warehouse/inventory truth. Show `uncertain` when coverage, recognition or matching is unreliable.
7. Use original/demo-owned assets or assets with verified permissions. No real customer credentials, protected photographs, proprietary shelf planograms, or unlicensed model weights in the repo.
8. Only `contracts/openapi.yaml` defines public v1 routes and wire shapes. API spec and typed clients are updated in the same PR.
9. Make deterministic fixtures the Phase 1 truth; do not mock a real accuracy result. Separate simulated vs model-produced evidence using provenance fields.
10. Every feature includes tests, error states, loading states, logs without secrets, and accessible interface labels.

## Technology choices

- Mobile: React Native + Expo development build + TypeScript, Android first.
- Web: Next.js + TypeScript + Tailwind.
- API: Python FastAPI, Pydantic, SQLAlchemy, Alembic.
- Database: PostgreSQL; object storage: MinIO locally / S3 in cloud; Redis + RQ for async jobs.
- Identity: Supabase Auth (OIDC/JWKS-verified access tokens); app-owned PostgreSQL membership/RBAC tables.
- CV: Python PyTorch-based detector + crop classifier/embedding recognition; model registry and reproducible evaluations. Initial inference on server.
- Agent: LangGraph with persistent checkpoints; tool calls through server-side typed functions; manager approval via backend API.
- Deployment: Docker Compose locally; AWS container hosting and object storage when ready. Avoid premature microservices.

## Proposed repository boundaries

```
apps/mobile/           # React Native client
apps/web/              # Next.js dashboard
services/api/          # FastAPI, business rules, persistence, auth
services/worker/       # scan inference/agent background jobs
ml/                    # data manifests, training, evaluation, export
contracts/             # openapi.yaml and generated clients/schemas
infra/                 # compose, cloud/IaC, deployment
scripts/               # seed data, data validation, maintenance
docs/                  # this documentation; ADR and reviewer notes
```

## Engineering conventions

- Python: 3.12 target; `ruff`, `pytest`, `mypy` (or pyright), type annotations, structured logs.
- TypeScript: strict mode, ESLint, consistent formatting, generated API types, no `any` unless justified.
- Use UUIDs for resources, UTC timestamps in ISO 8601 (`Z`), `snake_case` JSON keys, explicit enum strings.
- Every mutation that is retryable supports idempotency or optimistic locking as defined in the API spec.
- Schema changes require Alembic migrations and seed/test fixture updates.
- No API route returns raw presigned object URLs beyond short-lived image access flows; no unrestricted object access.
- New external dependency: justify version, license, maintenance, and impact in PR.

## Mandatory handoff

Each implementation agent reports: files changed, assumptions made, API/schema changes, tests run and results, screenshots/evidence if UI, limitations, known issues, and exact commands to reproduce. Do not claim success for tests that were not run.

## Definition of done

Feature behavior meets its acceptance matrix row; lint and type checks pass; unit/integration/contract tests pass; authorization tested; meaningful error/loading/empty states supported; documentation updated; independent reviewer signs off. See `docs/13_ACCEPTANCE_MATRIX.md`.
