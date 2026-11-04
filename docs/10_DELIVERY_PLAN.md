# 10 — Three-Phase Implementation Plan and Gates

**Core promise:** three phases, each ending in a demonstrable vertical slice; no hidden fourth phase or open-ended agent delegation. Dates are estimates only; work is completed when gates pass, not after a fixed duration.

## Pre-flight contract lock (part of Phase 1, not an extra phase)

Independent reviewer/orchestrator confirms PRD, permission matrix, API schema, data model, AI safety rules and demo SKU assumptions. Backend and frontend agents agree on: request/response shape, status enums, error codes, authorization scope, and repo boundaries. Record deviations as ADRs; do not start parallel development if the contract is unclear.

## Phase 1 — Functional product skeleton and deterministic demo

**Outcome:** user can complete scan workflow without any trained model or external LLM.

| Workstream | Implementation | Owner | Dependencies |
|---|---|---|---|
| Monorepo & CI | scaffold web/mobile/API/worker, lint, format, tests, Compose | backend/infra | contract lock |
| Auth & tenancy | managed OIDC/JWKS validation, seed users/stores/roles, role tests | backend | schema |
| Domain data | catalog, shelves, fixed planogram, manual/synthetic inventory seed, DB migrations | backend | schema |
| Scan pipeline | create/upload/finalize/poll, MinIO, RQ, deterministic fixture engine, results API | backend | storage + contracts |
| Mobile | login, store/shelf, camera, upload, polling, result screen, own scans/task list | frontend | generated client + fixtures |
| Web | overview, scan list/detail, anomaly list/detail, task board scaffolds | frontend | generated client + fixtures |
| Quality | integration RBAC/idempotency tests, two visual fixtures, Android emulator capture | reviewer & implementers | all |

**Phase 1 gate:** valid token and store role; actual private image upload; stable DB-backed queue transitions; fixture evidence overlay; all G01/G02/G07/G08/G09 relevant tests; no task approvals yet; screenshot and test evidence. Status labels must show fixture provenance. No "AI-powered" claim for fixture-only demo.

## Phase 2 — Real CV, discrepancy engine, bounded agent

**Outcome:** owner-controlled shelf images produce actual model evidence and manager-approved internal tasks.

| Workstream | Implementation | Owner | Dependencies |
|---|---|---|---|
| Data collection | 10–20 SKUs, own labels, manifest, session-based splits, license verification | CV agent | rights + demo products |
| CV baseline | box detection, crop recognition + unknown threshold, confidence and image quality | CV agent | dataset |
| Deterministic rules | map boxes to slots, visible facings, missing/misplaced/unknown/inconclusive | CV/backend | frozen planogram |
| Agent | read-only scoped tools, schema proposal, source citations, LangGraph durable checkpoint | agent/backend | confirmed anomaly |
| Approval | immutable audit + optimistic lock + single task creation, no stock writes | backend | proposal contract |
| Web integration | confirmation, agent run detail, approvals, task assignment/status, metrics | frontend | API |
| Tests | model eval, 30 agent cases, security, G01–G12, end-to-end approval | reviewer & agents | all |

**Phase 2 gate:** model provenance `server_model`; valid experiment report; unknown/inconclusive handling; manager-only approval; one task on duplicate approval; explicit stock stale/no-stock abstention; genuine image-to-action demo; all P0 requirements in PRD.

## Phase 3 — Production hardening and portfolio showcase

**Outcome:** stable release suitable for technical interview demo; no unsupported enterprise claims.

- CI/CD integration, staging deployment, HTTPS, logs/metrics/traces, backups and queue recovery.
- Security audit: tenancy regression, private buckets, file validation, auth and rate limits, prompt injection tests.
- Real-device Android tests, reproducible demo script, load/latency measurement, failure gallery, documented limitations.
- Admin catalog/planogram UI and inventory imports if time permits; prioritize stability over optional features.
- **Stretch only:** on-device ONNX inference with Expo dev build and parity benchmark, durable offline capture queue, multi-store admin workflow, VLM explanation backed by deterministic evidence.

**Phase 3 gate:** security and release checklist green; observed metrics in report; safe failure demonstration; public repository docs and demo video; honest resume bullets based on results.

## Critical path

Contract lock → Backend + mobile/web mocks in parallel → image upload and worker → real model on held-out data → discrepancy rules → read-only agent → manager approval → evaluate/deploy.

## Work allocation (requested two-CLI approach)

- **CLI Agent A:** mobile + web UI, generated TS API client, UI tests, screens/UX.
- **CLI Agent B:** FastAPI + DB + worker + storage + queue + approval logic, integration tests.
- **Independent reviewer/orchestrator (Extra High):** owns plan/prompts/contracts, reviews PRs and test evidence; writes no product code, runs no subagents.
- **CV/agent track:** after Phase 1 integration, assign one CLI agent to ML domain while other maintains backend/UI; reviewer preserves API contract and evidence verification.

## Changes and scope control

If a requested feature is not required for current phase gate, add it to `16_PRODUCT_BACKLOG.md`. If it changes a boundary (auth, API, DB, approval), prepare an ADR and explicit reviewer approval before implementation. Any claimed performance improvement must have matched baseline and reproducible evidence.
