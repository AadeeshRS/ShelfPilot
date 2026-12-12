# Decisions, change requests and blockers

Planning completion does not release an implementation gate. See the execution record below for the current owner decisions. Reviewer sign-off and dependent package releases are tracked independently.

## Owner decisions, 2026-12-12 UTC

- **D01–D03.** The owner approved CR01–CR06 for a contract revision and reviewer sign-off. OpenAPI v1.1.0 is the resulting review candidate. All existing routes and operation IDs are preserved. The [contract guide](../03_API_CONTRACT.md), [validation examples](../../contracts/fixtures/README.md) and [generated TypeScript](../../contracts/generated/typescript/README.md) describe the revision.
- **D04.** The owner approved the [pinned Garage v2.6.0 build](../15_ADR.md#d04-amendment-for-review-2026-12-12) for local development and ephemeral CI on 2026-12-12 UTC. AWS S3 remains the staging and cloud store. The disposable compatibility probe passed. The reviewer still needs to approve the disposition as part of Gate A.

## Ranked decision register

| ID | Priority / must resolve before | Decision needed | Suggested default and justification | Decision authority / unblock proof |
|---|---|---|---|---|
| D01 | P0 / Gate A | Approve CR01/02 contract correctness corrections and full validator tooling | Preserve enums/routes; correct nullable values, safe errors and exact replay semantics | Product owner + reviewer; approved contract-only revision, validation examples and new hash |
| D02 | P0 / Gate A | Approve CR03/04/05 UI evidence, assignment and query/count contract additions | Add minimum fields to existing operations; no extra public endpoints by default; bounded demo assignee UUID entry | Owner/reviewer; request/response fixtures + regenerated types |
| D03 | P0 / Gate A | Approve CR06 approval scope, evidence freshness and missing-facings eligibility | One live investigation/proposal and one executed task per anomaly in v1; latest stock/config checks at approval; safe conflict on changed evidence | Owner/reviewer; state/permission/transaction contract signed |
| D04 | P0 / bootstrap/storage | MinIO archived/unmaintained (F11): approve local-only pinned build exception or stack change | Retain MinIO only in isolated local/ephemeral CI with exact source revision/digest, vulnerability/license review and no deployed use; use S3 in staging. If unsafe build cannot be obtained, choose maintained compatible alternative through ADR | Owner/security reviewer; exact build/license/risk disposition. No fallback chosen automatically |
| D05 | P0 / Phase 2 collection | 10-20 SKU rights, reference/capture assets, physical access and controlled shelf framing | Start with 12 distinctive original/demo-owned packages; four visible frame markers, 2 shelves initially, unknown packages reserved for test; rights record for every asset | Owner provides access/permissions, A validates manifest; missing rights blocks use, not all unrelated work |
| D06 | P0 / paid model calls | LLM provider/model, data retention and token/spend ceilings | Provider-agnostic adapter, structured facts only, no photo forwarding; choose one provider after terms/retention and budget review | Owner approves provider/currency/caps; B proves credentials are server-only and disabled in Phase 1 |
| D07 | P0 / model experimentation and Gate C | Reconcile .85 macro F1 minimum vs stretch, empirical sample requirements and thresholds | Treat .85 macro F1 and .90 HIGH-alert precision as Gate C targets; predeclare grouped test denominators/coverage, report intervals and all abstentions. Missed targets fail until reviewed scope/target revision | Owner/reviewer preregistration before test results; never silent threshold lowering |
| D08 | P0 / staging spend | Hosting, resource sizing, cloud credentials, deletion/retention and budget | One supervised CPU VM/container stack + private S3 if budget permits, no public unattended demo or GPU always-on; exact instance/DB topology chosen after benchmark | Owner budget + credentials; B cost inventory, shutdown and restore runbooks |
| D09 | P0 / Gate B emulator; D real device | Android SDK/emulator/dev build and physical Android availability | Local Android build; emulator for Phase 1, physical device by Phase 3; platform-specific URL configuration | Owner grants physical/device access; A build/device evidence, no Expo-Go-only substitute |
| D10 | P0 setup prerequisite / Gate A | SELECTED reversible default: initialize Git baseline and use separate worktrees; repository currently has no .git | In the later contract-lock execution, owner/reviewer initializes Git metadata and a specification-only baseline within P1-RV-001; B later bootstraps and worktrees use its reviewed commit. No additional product approval is required for this reversible setup | Git initialization EXECUTED for the user-authorized manual setup: baseline 1025d4d3ce0a4152a8b744a7ae70636b1ab71970; setup eb5f1f97d118fd9042c828c76721dc7e5992af7a; origin configured. Separate worktrees/parallel acknowledgements remain unused; no reset/destructive commands |

D05-D09 are resource/phase prerequisites, not reasons to skip all current independent preflight. Unapproved D01-D04 stop application bootstrap today; D10 is a selected setup default to execute during the later contract lock, not another approval request. No credentials were requested or tested by this planning run.

## Contract-only change requests

Existing baseline: OpenAPI 3.1.0/info.version 1.0.0/hash in planning/README.md. These are **proposals**, not current API fields or routes. Reviewer/contract custodian makes only specification changes in a separately authorized contract revision; implementers do not edit it unilaterally.

### CR01: nullability and lifecycle guarantees

Affected schemas: Scan.quality_status/inference_source and AgentRun.result_kind. Add null to their enum or use a non-null enum plus null union. Choose explicit null during pending/no-result states and mark lifecycle-dependent fields consistently required/nullable. Preserve CREATED, UPLOADED, QUEUED, PROCESSING, ANALYZED, FAILED and all current non-null enum strings. ANALYZED must include provenance/model and quality; unsupported fixture input becomes ANALYZED/INCONCLUSIVE with fixture-adapter provenance and no detections, or FAILED/MODEL_UNAVAILABLE if expressly selected. Default: the former, with a typed quality reason; no claim a model ran.

Tests: validate initial CREATED, intermediate PROCESSING, failed scan, completed fixture/model, pending agent and abstaining agent samples against exact schema; unknown enum strings must fail.

### CR02: error and idempotency response matrix

Add reusable documented 404/429/503 and consistent 500 references to applicable operations. readyz must document 503 for failed readiness. Health success currently has no typed body: keep a status-only probe or approve an explicit Health schema; do not invent JSON client types.

Define safe ErrorEnvelope.error.details fields: current_version (positive integer, authorized conflicts only), retryable (boolean), retry_after_seconds (bounded integer), reason_code (bounded enum/string). Keep additionalProperties false; do not return arbitrary exceptions/prompts. Fix code enum or document exact stable codes. Add ImageInput.size_bytes maximum 8388608 and Idempotency-Key printable-ASCII validation.

Default replay policy: replay original successful HTTP status and body, including 202 from completeScanUpload. Update docs/03's 200-replay text if accepted. Renewal uses renewScanUploadIntent. Authorization is rechecked before any stored response is disclosed; scoped key is store/user/method/route, canonical body hash is compared separately. Expiry is 24 hours; business uniqueness survives key expiry. If-Match is part of the canonical semantic request hash for operations using it; return stored successful replay before applying a now-stale version check, after authorization. Failed/rolled-back transient attempts do not become successful records.

Tests: every emitted error conforms; 404 concealment and no current_version leakage; identical replay including status; changed body/header conflict; expired key does not bypass proposal/task uniqueness.

### CR03: evidence and safe review payloads

Prefer extending existing Scan, AgentRun and Proposal rather than creating ad hoc detail endpoints.

Proposed Scan.evidence_metadata object: oriented_image_width/height, quality_reason_codes, preprocessing_version, rule_version, reference_gallery_version (nullable), and a frozen planogram_snapshot using existing Planogram plus explicit normalized zone geometry. Normalize once, show derivatives and boxes in the same orientation, record raw checksum and transform privately. New geometry needs a defined polygon coordinate schema; no arbitrary JSON blob. Detection needs a displayable calibrated confidence_band with UNKNOWN allowed for recognition only, or an explicit documented score-to-band mapping/version in metadata. Current anomaly confidence remains HIGH/MEDIUM/LOW. Unseen zones never receive missing overlays.

Proposed AgentRun public fields: provider, completed_at/started_at, safe typed tool_call_summaries (tool_name from the six allowlisted tools, evidence_refs array, elapsed_ms >=0 and status SUCCESS|FAILED|DENIED; no full prompt/token/URL), and execution_source enum provider|fixture|rule_based distinguishing actual provider from offline evaluation/fallback. These are proposed new AgentRun fields, not changes to Scan.inference_source. Full traces remain private audit/checkpoints. Proposal.inventory should be required for PENDING_APPROVAL and include snapshot_id; uncertainties/priority should be populated consistently. Evidence refs resolve server-side to scoped records; absent records cause abstention/conflict. Include enough inventory timestamp/source/quantity to satisfy review UI without adding a general stock mutation API.

Reference product photos may remain internal seed/gallery assets (FR-010). If catalog thumbnails become required, approve a separate scoped short-lived access contract; never return raw object_key or durable presigned URL.

Tests: historical scan displays frozen slots after current planogram changes; quality reason on inconclusive scan; provenance across fixture/server/provider/fallback; malicious cross-store evidence ID rejected; no prompt/secret/image URL in trace summary.

### CR04: Phase 1 task assignment

FR-050 requires assignment as well as progress. Extend existing TaskUpdateRequest with optional nullable assignee_user_id; make status optional and require at least one changed field. Manager/admin may assign/unassign only active members of the task's store; associate may update allowed status only on own assignment. If-Match guards both changes. Preserve status transitions OPEN -> IN_PROGRESS -> DONE and manager/admin OPEN|IN_PROGRESS -> CANCELLED. Default reassignment only while OPEN; IN_PROGRESS reassignment returns conflict. Assignment is not task creation.

There is no membership directory operation in current OpenAPI. Suggested bounded demo UI: manually enter seeded user UUID with backend validation; do not expose private fixture passwords or hard-code an assignee identity as authorization. A named selector would require an explicitly approved directory contract. Both UIs show accessible unassigned/assigned values.

Tests: assignment to wrong store/inactive member, associate reassignment, stale version, illegal terminal reassignment, empty patch, same task progressing without inventory mutation.

### CR05: bounded lists, filters and counts

Proposed existing listScans query: status, created_after, created_before, limit and cursor; listAnomalies: existing scan_id plus status/type, limit/cursor; listProposals: status, limit/cursor; listTasks: status, limit/cursor. Define strict enum reuse, UTC inclusive lower/exclusive upper time bounds, limit default 50/max 100, stable created_at+id ordering and opaque scope-bound cursors. Add next_cursor nullable to list envelopes; seed bounded demo pages. No fetch-all claim for paginated totals.

Extend MetricsSummary with tasks_done/tasks_cancelled (or approve a complete typed by-state map), window_start/window_end/timezone. scans_today and failures_today use store timezone; UI shows computed_at/window. Proposal approval queue uses actual persisted status, not local fabricated totals.

Tests: filters with pagination, stable next page/no unauthorized row, invalid cursor/scope/limit, local-day boundary with UTC persistence, repeat approval does not inflate metrics.

### CR06: deterministic approval policy and RBAC reconciliation

Freeze one active run/proposal per anomaly and one executed task per anomaly for v1; explicit later recurrence requires a new scan/anomaly, not a new opaque revision. Add schema/migration fields for anomaly-scoped uniqueness and task shelf_id; exact internal schema is B's reviewed migration design. Lock anomaly before run/proposal/task checks; serialize approvals sharing store/shelf/SKU to prevent duplicate active work across overlapping scans. An inactive terminal task does not automatically make an old anomaly eligible for a second task.

Approval rechecks actor/membership, proposal and anomaly status/version, expiry, evidence integrity, sufficient coverage/known product, frozen planogram versus current published configuration, and latest nonfuture inventory. Investigations use latest snapshot at or before run.started_at; approval uses latest snapshot at or before transaction time and rechecks freshness >24h, reserved<=on_hand, and quantity<=visible gap and available stock. Changed evidence/configuration returns a safe conflict requiring renewed human review, never automatic quantity inflation or inventory refresh. No manager stock override in v1. On a pending-proposal conflict, the manager explicitly rejects the stale proposal (or it expires), then starts a new investigation; changed shelf configuration requires a new scan/confirmation. A terminal rejected/expired proposal does not block a new run, but a pending one does. No automatic supersession or extra endpoint is assumed. No inventory reservation/write occurs: task quantity is a visible-facing work target, not a stock guarantee across unrelated shelves.

Only confirmed MISSING_FACINGS may yield an executable RESTOCK_SHELF draft in v1. Other anomaly types may be reviewed but yield INSUFFICIENT_EVIDENCE; zero/stale/unknown/insufficient stock yields NEEDS_STOCK_CHECK; existing task yields DUPLICATE_TASK. Current source docs disagree about partial quantity when stock is insufficient; default is abstain if available stock is below the full verified gap.

Resolve PRD's unsupported associate scan-assignment exception: retain own scans only plus assigned tasks; no scan assignment mechanism in v1. Freeze reason requirements (CONFIRM may use empty string; DISMISS/RESOLVE nonempty), resolution verification acknowledgment representation, and approval expiry default 30 minutes. Strictly map conceptual agent draft fields to existing wire Proposal.quantity; no public model-write tools.

Tests: distinct keys/runs/proposals racing one anomaly, overlapping same shelf/SKU anomalies, lost response after commit, stale If-Match replay, expired key, stock/planogram/confirmation changes while pending, worker SQL cannot create task, exactly one logical decision audit, rejected/expired proposal no task.

## Reversible planning defaults

These are directions for approved implementation, not new product decisions: pnpm workspace for TS with an exact compatible version pinned during bootstrap; isolated Python 3.12 with exact resolved lock; Linux Docker API/worker for consistent Windows behavior; pytest + Ruff + mypy; generated OpenAPI TS types plus thin typed fetch wrapper; Vitest/React Testing Library/Jest as appropriate, Playwright for web and Maestro for Android development-build smoke; original fixture drawings, UTC persistence, store-local metrics boundaries.

B initially owns root workspace skeleton/CI/.gitignore; A takes root package.json/pnpm-workspace.yaml/pnpm-lock.yaml/TS settings and client generation script after serial bootstrap handoff. No concurrent lockfile edits. Dependency additions require version/license/maintenance/impact entry in the handoff. Exact versions remain UNVERIFIED until installed/tested; do not use unpinned latest tags.

## Ranked residual risks and mitigations

| Risk | Probability / impact (qualitative, proposed) | Treatment and checkpoint |
|---|---|---|
| Data insufficient or mislabeled | high / high | Small first collection batch, annotation validation, grouped splits, owner-reviewed negatives; P2-CV-001 |
| Coverage/recognition unreliable | high / high | Controlled markers, abstention, unknown tests, fixed denominators; P2-CV-002/P2-BE-004 |
| Scope overwhelms individual | high / medium | Only 23 core packages, three gates; defer stretch, reestimate after first slice |
| Duplicate approvals/jobs | medium / critical | DB uniqueness, anomaly lock, idempotency, outbox/lease fencing; P1-BE-004/005 and P2-BE-003 |
| Cross-store leakage | medium / critical | Resolved membership, object authorization, separate worker role, table-driven tests every endpoint |
| Public asset/license exposure | medium / critical | Fail-closed manifest and weight review before acquisition/publication |
| Provider/device/cloud unavailable | medium / high | Independent tasks continue; offline fixtures remain labeled tests, paid/live/device gate stays NOT RUN |
| Cost/time overruns | medium / medium | Owner caps, no unattended paid loops, staged supervised demo; D06/D08 |

## Decision record template

~~~text
Decision/change ID:
Owner/reviewer/approver and UTC date:
Choice and why:
Approved scope and deferred scope:
Affected docs/schemas/roles/migrations:
Contract version/hash before and after:
Tests/examples required:
Rollback or alternate path:
Both executor acknowledgements:
Gate(s) released, or still blocked:
~~~

Escalate only genuine product/contract choices, rights/security concerns, unavailable credentials/data/device, destructive operations, or a gate failure beyond safe in-scope repair. Continue independent unblocked packages; do not treat silence or elapsed time as approval.
