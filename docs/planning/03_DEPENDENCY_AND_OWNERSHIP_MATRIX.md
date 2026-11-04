# Dependencies, ownership and contract handshake

All work is proposed. Cross-lane interfaces and phase gates require completed and VERIFIED dependencies. A same-owner predecessor DONE with passing required tests and unchanged interface permits provisional same-phase continuation; reviewer verifies those slices at integration checkpoints. Code presence alone is insufficient. An executor may prepare tests/UI from frozen fixtures while waiting, but cannot mark an integrated package DONE before its backend dependency exists. One task ID means one package; repeated references are not additional tasks.

## Canonical task graph

This table is the dependency source of truth. Lane order also serializes work by the same CLI; it does not imply a third executor.

| Task ID | Phase | Owner | Upstream task IDs | Parallel eligibility |
|---|---:|---|---|---|
| P1-RV-001 | 1 | REVIEWER | - | Read-only acknowledgements only |
| P1-BE-001 | 1 | B | P1-RV-001 | Serial shared bootstrap |
| P1-FE-001 | 1 | A | P1-BE-001 | B auth/domain |
| P1-BE-002 | 1 | B | P1-BE-001 | A shells/client |
| P1-BE-003 | 1 | B | P1-BE-002 | A shells/client |
| P1-BE-004 | 1 | B | P1-BE-003 | A fixture-based UI preparation |
| P1-BE-005 | 1 | B | P1-BE-004 | A fixture-based UI preparation |
| P1-FE-002 | 1 | A | P1-FE-001, P1-BE-005 | B backend fixes; A completes live scan |
| P1-FE-003 | 1 | A | P1-FE-001, P1-BE-005 | B backend fixes; A executes sequentially |
| P1-RV-002 | 1 | REVIEWER | P1-FE-002, P1-FE-003, P1-BE-005 | Gate B review |
| P2-CV-001 | 2 | A | P1-RV-002 | B review/rules/graph |
| P2-CV-002 | 2 | A | P2-CV-001 | B graph/approval |
| P2-BE-001 | 2 | B | P1-RV-002 | A data/models |
| P2-BE-002 | 2 | B | P2-BE-001 | A data/models |
| P2-BE-003 | 2 | B | P2-BE-002 | A models |
| P2-BE-004 | 2 | B | P2-CV-002, P2-BE-001, P2-BE-003 | A model handoff/UI preparation |
| P2-FE-001 | 2 | A | P2-CV-002, P2-BE-003, P2-BE-004 | B integration fixes |
| P2-RV-001 | 2 | REVIEWER | P2-BE-004, P2-FE-001 | Gate C review |
| P3-BE-001 | 3 | B | P2-RV-001 | A accessibility/device |
| P3-BE-002 | 3 | B | P3-BE-001 | A accessibility/device |
| P3-FE-001 | 3 | A | P2-RV-001, P3-BE-002 | UI preparation alongside B; final live checks after ops |
| P3-RV-001 | 3 | REVIEWER | P3-BE-002, P3-FE-001 | Evidence/measurement review |
| P3-RV-002 | 3 | REVIEWER | P3-RV-001 | Gate D review |

~~~mermaid
flowchart TD
  R1[P1-RV-001 Gate A] --> B1[P1-BE-001 bootstrap]
  B1 --> A1[P1-FE-001 shells and SDK]
  B1 --> B2[P1-BE-002 identity]
  B2 --> B3[P1-BE-003 domain and tasks]
  B3 --> B4[P1-BE-004 upload and outbox]
  B4 --> B5[P1-BE-005 fixture worker]
  A1 --> A2[P1-FE-002 Android scan]
  A1 --> A3[P1-FE-003 web and tasks]
  B5 --> A2
  B5 --> A3
  A2 --> R2[P1-RV-002 Gate B]
  A3 --> R2
  R2 --> C1[P2-CV-001 data]
  C1 --> C2[P2-CV-002 models]
  R2 --> B21[P2-BE-001 review and rules]
  B21 --> B22[P2-BE-002 investigator]
  B22 --> B23[P2-BE-003 approval]
  B23 --> B24[P2-BE-004 real model join]
  C2 --> B24
  B24 --> A21[P2-FE-001 integrated UI]
  A21 --> R21[P2-RV-001 Gate C]
  R21 --> B31[P3-BE-001 staging]
  B31 --> B32[P3-BE-002 operations]
  R21 --> A31[P3-FE-001 device and accessibility]
  B32 --> A31
  B32 --> R31[P3-RV-001 measurements]
  A31 --> R31
  R31 --> R32[P3-RV-002 Gate D]
~~~

Critical path: contract/decision release -> serial bootstrap -> identity/domain -> sealed upload/outbox -> fixture worker -> live Android/web joins -> Gate B -> slower of (cleared data/models) and (review/rules -> graph -> approval) -> real-model join -> integrated human approval UI -> Gate C -> staging/recovery and device evidence -> measurements -> Gate D. Data/physical access may dominate elapsed time. No future phase starts simply because a lane is idle.

## Exclusive path ownership

| Paths | Custodian | Rules |
|---|---|---|
| apps/mobile/**, apps/web/**, UI tests inside those apps | A | All phases; Phase 2 ML lease means A does not do concurrent UI implementation |
| contracts/generated/typescript/**, scripts/generate_client.mjs | A | Generated output from approved hash only; no hand edits |
| package.json, pnpm-workspace.yaml, pnpm-lock.yaml, root tsconfig*, TS lint config | B during serial bootstrap, then A | Explicit commit/path handoff before parallel work; B requests changes through A |
| services/api/**, services/worker/** and their tests/migrations | B | Includes worker inference wrappers, discrepancy rules, LangGraph, approval and DB permissions |
| infra/**, .github/**, root Python config/uv.lock, .python-version, .env.example, .gitignore | B | CI integration requests from A are handoffs; one lockfile writer |
| scripts/seed_demo.py, validate_contract.py, evaluate_pipeline.py, load_test.py, recovery_drill.py, backup_restore.ps1 | B | All script names here are proposed |
| contracts/fixtures/** | B, after reviewer freezes IDs/schema examples | A consumes only; fixture edits need shared hash acknowledgement, never alternate per-client truth |
| ml/** | A only during P2-CV-001/002 lease | B consumes library/artifacts, does not edit training code; A changes require new versioned model handoff |
| contracts/openapi.yaml and normative API/RBAC/status/approval specs | REVIEWER contract workflow | Specification-only approved change; CLI implementation cannot mutate unilaterally; both consumers regenerate/retest |
| docs/planning/** canonical graph/tracker/decisions | REVIEWER | A/B send lane handoffs from worktrees; reviewer integrates canonical status, avoiding simultaneous tracker writes |
| docs/handoffs/agent-a/** / docs/handoffs/agent-b/** | A / B respectively | Proposed append-only handoff records, sanitized evidence paths and immutable checkpoint references |
| docs/18_LOCAL_DEVELOPMENT.md and operations runbooks | B | A supplies its commands as handoff; B incorporates without concurrent edit |
| docs/evidence/frontend/**, docs/demo/** | A | UI/media only, rights checked |
| docs/evidence/backend/**, phase2/pipeline-report.md, operations evidence | B | Raw sanitized test/metrics outputs, no false result labels |
| docs/evidence/phase1/**, phase2/gate.md, phase3/{gate,performance,cost,architecture-tradeoffs,release-checklist}.md, original charter/PRD/ADR/acceptance docs | REVIEWER | Review/specification/documentation; do not write product code |

The package path examples do not override this table. If a work package needs a shared file it does not own, send a minimal change request/handoff to its custodian and continue elsewhere. No two simultaneously active lanes own the same path. Root/backend lock updates for ML runtime installation are done by B after A publishes its ML lock and artifact manifest. Separate worktrees alone do not prevent logical conflicts; explicit custody does.

## Git baseline, worktrees and integration

VERIFIED FROM FILES: no Git repository currently exists. D10 records the reversible initialization/worktree default; no extra product approval is needed. It is not executed in this planning run. During the later contract lock, the owner/reviewer applies D10 and initializes Git metadata and commits only the reviewed specification baseline within P1-RV-001 (no product code). B then preserves files and establishes the exact bootstrap commit. Proposed sibling worktrees: D:\Code playground\ShelfPilot-agent-a and ShelfPilot-agent-b; verify existing paths before creation. Never recursively move/delete them or reset branches.

Proposed branch sequence:

- contract/v1: reviewer approved specification changes, no app source.
- feat/backend-phase1 and feat/mobile-web-phase1: from reviewed bootstrap SHA; B's bootstrap branch is merged before A parallelizes.
- feat/cv-phase2 (A), feat/agent-phase2 (B): from Gate B integration SHA.
- feat/mobile-web-phase2 (A after model handoff), B continues worker integration on its own branch.
- feat/backend-phase3 (B), feat/mobile-web-phase3 (A): from Gate C SHA.

Git commands are future examples, not executed now:

~~~powershell
git worktree add -b feat/mobile-web-phase1 'D:\Code playground\ShelfPilot-agent-a' <approved-bootstrap-sha>
git worktree add -b feat/backend-phase1 'D:\Code playground\ShelfPilot-agent-b' <approved-bootstrap-sha>
~~~

Do not type angle-bracket placeholders literally. B/owner records actual commands after baseline approval. No remote pushing/PR publication is implied; use local reviewed commits unless separately authorized.

Integration checkpoints:

1. **I0 / Gate A:** one approved contract/role/status/fixture-design freeze, baseline/version/hash, both written acknowledgements.
2. **I1 / bootstrap release:** actual fixture assets/JSON/hash checks, root TS ownership handoff, CI/runtime commands tested. Both re-acknowledge fixture hashes; A starts code.
3. **I2 / protected reads:** B auth/domain merged into integration branch; A tests live sign-in/store/catalog/task reads, retains offline fixture UI tests.
4. **I3 / image pipeline:** B upload/worker merged; A SDK matches contract; live PUT/results/task updates integrated; Gate B evidence.
5. **I4 / Phase 2 internal handshake:** B typed adapter/rule contracts and reviewed evidence payload version; A ML lease active; B runs graph/approval against goldens.
6. **I5 / real-model join:** A immutable artifact/library/data handoff -> B worker integration -> A return to UI; no extra CLI.
7. **I6 / approval demo:** backend/SDK/UI exact same revision; real model/provider/transaction tests -> Gate C.
8. **I7 / staging/device:** B deployment/ops and A native device/accessibility evidence converge -> measurements -> Gate D.

Reviewer controls merges/review and canonical ledger. Implementer who owns the failing source fixes it. Reviewer can run existing tests in disposable environments and review artifacts but writes no product code. Contract merge order: approved contract/specs -> B implementation + A regenerated types (same reviewed change set) -> integrated clients/workers -> revalidation. Pause only impacted work on drift; no private substitute API.

## Required preflight acknowledgement

Both agents append this to their lane-specific handoff; reviewer records acceptance in 08. Blank values never count as acknowledgement. Fill only after approved revision; initial baseline hash is not authority to code.

~~~text
Agent A|B; CURRENT_PHASE:
UTC timestamp; worktree absolute path; branch; baseline commit (approved content hash before Git initialization); git status:
AGENTS/readme/master prompt and domain specs read:
OpenAPI info.version; SHA-256; approved contract change IDs:
RBAC: ASSOCIATE own scans/assigned tasks; MANAGER/ADMIN scoped store;
       no client role trust; no scan-assignment exception unless approved:
Allowed public operationIds for current phase:
Scan states: CREATED, UPLOADED, QUEUED, PROCESSING, ANALYZED, FAILED
Quality: OK, LOW_QUALITY, INCONCLUSIVE; source: fixture, server_model
Anomaly types: MISSING_FACINGS, MISPLACED_PRODUCT, UNRECOGNIZED_PRODUCT
Anomaly states: OPEN, CONFIRMED, DISMISSED, RESOLVED
Agent states: QUEUED, RUNNING, COMPLETED, FAILED
Proposal states: PENDING_APPROVAL, EXECUTED, REJECTED, EXPIRED, FAILED
Task states: OPEN, IN_PROGRESS, DONE, CANCELLED
Headers: Idempotency-Key; quoted numeric If-Match; approved replay policy:
Errors/envelope/details and authorization concealment policy:
Seed tenant/store/shelf/planogram/product/user/task IDs + manifest hash:
Fixture image hashes + response JSON hashes (pending only before bootstrap):
Generated client strategy and exact generator version/output/hash:
Owned paths and any released shared-file custody:
Runtime/tool versions; auth/storage/device access (verified or missing):
First eligible task/dependencies and tests:
No sub-agents; no stock/order/graph task writes; no unapproved contract changes:
Conflict escalation: reviewer + task/CR IDs; no unilateral API/schema fix:
Acknowledgement ACCEPTED by reviewer/date, or BLOCKED with exact mismatch:
~~~

Re-acknowledge any approved contract/fixture/role/version change. Permission to perform reversible in-scope implementation persists after release; do not ask to continue after every feature. Stop for true blockers listed in 09; leave a resumable checkpoint.

## Current operation catalog

The table below is generated from the reviewed YAML. P1 means implementation in Phase 1; P2-only routes are not operational in Phase 1 and must not falsely return mock approval success. If mounted early, their unavailable behavior must already be approved/documented. CR01-CR06 change fields/parameters/responses, not routes by default. There are no current ShelfPilot login, inventory write, public task-create, membership-directory, anomaly-detail or proposal-detail routes.

| operationId | Method / exact existing path | Request -> successful response | Phase | Current successful status |
|---|---|---|---:|---|
| getCurrentUser | GET /v1/me | none -> CurrentUser | 1 | 200 |
| listStores | GET /v1/stores | none -> StoreList | 1 | 200 |
| listShelves | GET /v1/stores/{store_id}/shelves | none -> ShelfList | 1 | 200 |
| getCurrentPlanogram | GET /v1/stores/{store_id}/shelves/{shelf_id}/planogram | none -> Planogram | 1 | 200 |
| listCatalog | GET /v1/stores/{store_id}/catalog | none -> ProductList | 1 | 200 |
| createScan | POST /v1/stores/{store_id}/scans | CreateScanRequest -> CreateScanResponse | 1 | 201 |
| listScans | GET /v1/stores/{store_id}/scans | none -> ScanList | 1 | 200 |
| completeScanUpload | POST /v1/stores/{store_id}/scans/{scan_id}/upload-complete | UploadCompleteRequest -> Scan | 1 | 202 |
| getScan | GET /v1/stores/{store_id}/scans/{scan_id} | none -> Scan | 1 | 200 |
| listScanDetections | GET /v1/stores/{store_id}/scans/{scan_id}/detections | none -> DetectionList | 1 | 200 |
| listAnomalies | GET /v1/stores/{store_id}/anomalies | none -> AnomalyList | 1 | 200 |
| decideAnomaly | POST /v1/stores/{store_id}/anomalies/{anomaly_id}/decision | AnomalyDecisionRequest -> Anomaly | 2 | 200 |
| startAgentRun | POST /v1/stores/{store_id}/agent-runs | AgentRunCreateRequest -> AgentRun | 2 | 202 |
| getAgentRun | GET /v1/stores/{store_id}/agent-runs/{run_id} | none -> AgentRun | 2 | 200 |
| listProposals | GET /v1/stores/{store_id}/proposals | none -> ProposalList | 2 | 200 |
| decideProposal | POST /v1/stores/{store_id}/proposals/{proposal_id}/decision | ProposalDecisionRequest -> ProposalDecisionResponse | 2 | 200 |
| listTasks | GET /v1/stores/{store_id}/tasks | none -> TaskList | 1 | 200 |
| updateTask | PATCH /v1/stores/{store_id}/tasks/{task_id} | TaskUpdateRequest -> Task | 1 | 200 |
| getMetricsSummary | GET /v1/stores/{store_id}/metrics/summary | none -> MetricsSummary | 1 | 200 |
| getLiveness | GET /healthz | none -> status-only | 1 | 200 |
| getReadiness | GET /readyz | none -> status-only | 1 | 200 |
| getScanImageAccess | GET /v1/stores/{store_id}/scans/{scan_id}/image-access | none -> ImageAccess | 1 | 200 |
| renewScanUploadIntent | POST /v1/stores/{store_id}/scans/{scan_id}/upload-intent | none -> UploadIntent | 1 | 200 |

## Planning graph validation

This plan's own static verification checks unique task definitions, dependency existence/acyclicity, one owner per task, tracker coverage and every P0 FR mapped to packages/tests. It does not validate any unbuilt application. Actual check results are recorded in 04 after files are written.
