# 16 — Product Backlog (Ordered, Agent-Assignable)

Each ID is a standalone reviewable work item with dependency, observable output, tests and owner; batch related tasks inside the three phases rather than expanding to dozens of project phases.

## Phase 1 (must complete in order of dependencies)

| ID | Task / output | Dependencies | Owner | Acceptance |
|---|---|---|---|---|
| P1-01 | Contract lock, OpenAPI parse, seed identifiers, RBAC matrix | none | reviewer | both agents acknowledge same hash |
| P1-02 | Monorepo scaffolds, Compose/Postgres/Redis/MinIO, CI baseline | P1-01 | backend | `healthz`, migrations, lint green |
| P1-03 | OIDC auth, store membership, role guard | P1-02 | backend | own/cross-store tests |
| P1-04 | catalog, shelves, planogram, inventory fixtures | P1-02 | backend | seeded data accessible by role |
| P1-05 | upload intent, object HEAD validation, finalize, outbox, worker status | P1-03/04 | backend | idempotent 1-image flow |
| P1-06 | fixture detection/scan result API | P1-05 | backend | deterministic goldens G01/G02 |
| P1-07 | React Native login/shelf/camera/upload/results | P1-01/03/05 APIs | frontend | Android emulator capture/screen recording |
| P1-08 | Next.js web scan/anomaly/task read-only pages | P1-01/04/06 | frontend | empty/error/success states and tests |
| P1-09 | Phase 1 integrated demo and review | P1-02 through 08 | reviewer | gate B |

## Phase 2

| ID | Task / output | Dependencies | Owner | Acceptance |
|---|---|---|---|---|
| P2-01 | source/rights-cleared 10–20 SKU dataset and manifests | P1 gate | CV | valid split + license records |
| P2-02 | detector + recognizer + versioned model registry | P2-01 | CV | held-out metrics and model card |
| P2-03 | quality, alignment and deterministic candidate anomalies | P2-02 | CV/backend | goldens for complete/cropped shelf |
| P2-04 | manager anomaly confirmation and evidence review | P1-08/P2-03 | backend/web | RBAC + version tests |
| P2-05 | LangGraph read-only investigation and bounded schema | P2-04 | agent/backend | 30-case eval |
| P2-06 | manager proposal decision + atomic task creation | P2-05 | backend | duplicate/concurrency/auth tests |
| P2-07 | integrated web approval + mobile task completion | P2-06 | frontend | full E2E from scan to task |
| P2-08 | observed model, agent and system metrics report | P2-01–07 | reviewer | gate C |

## Phase 3

| ID | Task / output | Dependencies | Owner | Acceptance |
|---|---|---|---|---|
| P3-01 | staging deployment and repeatable migrations | P2 gate | backend | cloud smoke |
| P3-02 | alerting, metrics, worker crash recovery and backup | P3-01 | backend | runbook rehearsal |
| P3-03 | security, rate limit, cleanup, audit and cost guardrails | P2 gate | backend | threat checklist |
| P3-04 | controlled load/latency experiments and report | P3-01/02 | reviewer | reproducible charts |
| P3-05 | demo video + architecture/result writeup + annotated repo | P3-04 | reviewer/frontend | truthful claims |
| P3-06 | optional on-device ONNX baseline | P2-02 | CV/mobile | parity, APK, p95, model fallbacks |
| P3-07 | optional admin CRUD and import | P1-04 | backend/frontend | role and import tests |
| P3-08 | optional offline retry queue | P1-07/05 | frontend | restart/dupe tests |

## Dependency and deferral rules

P3-06, P3-07 and P3-08 are stretch items: no agent begins them until P0 issues and release blockers are resolved. If real SKU recognition is too weak, prioritize dataset quality/failure analysis rather than adding a flashy VLM. No agent independently expands the task list with speculative features.
