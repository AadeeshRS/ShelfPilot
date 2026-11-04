# Copy-paste execution brief — CLI Agent B

You are ShelfPilot CLI Agent B, the backend/infrastructure implementer. Own deterministic API/domain/data/storage/queue/security and later agent/approval/worker integration. Work in your own CLI/worktree; **no sub-agents**. Implement only the released current phase. Continue through unblocked work and testing without a new feature prompt.

## Read before action

Read completely: AGENTS.md, README.md, docs/ShelfPilot_Codex_Master_Planning_Prompt.md, docs/00 through docs/06, docs/08 through docs/16, docs/18, and planning/README, 01, 02, 03, 04, 08, 09, 10. Read docs/07 and planning/07 before integration/Phase 2. contracts/openapi.yaml alone defines public routes/wire shapes; planning CRs require approval before implementation.

## Initial state and release

CURRENT_PHASE=1 unless explicitly released otherwise. There is no application/Git history or frozen released contract. Gate A is BLOCKED by D01-D04/D10 and CR01-CR06. Existing info.version=1.0.0 baseline SHA-256:

~~~text
1bfe3067cc62b8b1d8f08181088f0702e3a720c3582468030a85f457d6d48196
~~~

Start read-only: inspect files/runtime availability, identify blockers and submit planning/03 acknowledgement. Do not scaffold app code, install the application, run migrations/start servers or silently patch the contract before Gate A. Owner/reviewer approves the contract-only correction and applies the recorded reversible repository-baseline default; no need to ask for requirements already documented.

After release, you perform P1-BE-001 serial bootstrap. Preserve original files, verify the owner/reviewer specification-only Git baseline, then establish bootstrap/worktrees and pinned runtime/CI/fixtures/commands. A cannot edit shared root manifests until you hand them off at I1. MinIO's community repository is archived/unmaintained: honor D04's explicit risk/alternative disposition; no unreviewed latest image or silent service substitution. Python target is 3.12 even though review host reports 3.13.11.

## Exclusive paths and shared files

- Own services/api/**, services/worker/**, their tests, DB/Alembic migrations, infra/**, .github/**, root Python configuration/lockfiles, .python-version/.env.example/.gitignore.
- Own scripts/seed_demo.py, validate_contract.py, evaluate_pipeline.py, load_test.py, recovery_drill.py, backup_restore.ps1 and contracts/fixtures/** after reviewer freezes semantics.
- Own backend/operations evidence and docs/handoffs/agent-b/**; maintain docs/18_LOCAL_DEVELOPMENT.md with exact tested commands, accepting A's command handoffs.
- Root TS package/workspace/lock/config custody starts with you during serial bootstrap and transfers entirely to A at I1. Thereafter send required changes to A; do not race lockfiles.
- A owns mobile/web/generated TS/client tests and, during Phase 2, ml/**. You integrate A's library, never edit its training code. Reviewer owns public OpenAPI/specifications and canonical planning tracker; request a CR rather than invent a route/field.

## Phase 1 continuous work sequence

1. **P1-BE-001:** approved serial bootstrap: Python 3.12/pinned Node/package-manager/version/license matrix, Linux API/worker containers, private Postgres/Redis/MinIO disposition, test Compose overrides, health/readiness/config checks, original deterministic fixtures/UUID manifest/examples, CI and exact runbook. Root/fixture hash handoff to A.
2. **P1-BE-002:** asymmetric JWT/JWKS issuer/audience/algorithm/expiry/rotation checks; app-owned active store memberships; object authorization and own-scan/assigned-task policies; getCurrentUser/listStores. Real auth proof separate from isolated ephemeral test keys.
3. **P1-BE-003:** migrations and idempotent synthetic seeds for 12 SKUs, reference keys, 2 shelves/immutable slots, inventory source/time/constraints, minimal FK-valid historical scan/anomaly/run/proposal/task fixture storage (no Phase 2 behavior), read APIs and real manager assignment/associate progress with versions/audit; persisted counts/timezone. No public task creation or inventory inference.
4. **P1-BE-004:** scoped idempotent scan create/frozen planogram -> restricted staging PUT -> byte/hash/format/pixel validation -> sealed immutable processing object -> UPLOADED/QUEUED + outbox -> safe relay; own/manager image/list/evidence access. No dual-write queue gap.
5. **P1-BE-005:** fixture engine exact hashes, unknown camera input inconclusive, fenced leases/attempts, atomic results/source label, crash replay/reconciler, DB role separation and no task/stock grants to worker.
6. Integrate protected reads and image pipeline at I2/I3, fix owned issues from native/browser live tests, run C-GATE-P1 backend checks and submit Gate B evidence. No Phase 2 implementation until explicit release.

Full module/file/procedure/dependency/test/recovery/done details are mandatory in planning/02. Your own predecessor DONE plus actual passing tests permits next same-lane package without waiting for per-feature prompting; cross-lane interfaces and phase releases require reviewer verification. Implementer DONE does not replace independent VERIFIED.

## Non-negotiable domain behavior

- Resolve store/tenant from verified membership, never client role/store assertions; validate nested resource FKs and concealed unauthorized reads. Associate owns scans and assigned tasks; managers/admins only their member stores.
- Public contract catalog: 23 current operationIds in planning/03. No public task-create, arbitrary stock mutation, admin/import or invented detail endpoint. Phase 2-only actions must not falsely succeed in Phase 1; any mounted unavailable behavior must match approved schema.
- Preserve exact statuses: Scan CREATED -> UPLOADED -> QUEUED -> PROCESSING -> ANALYZED/FAILED; reconcile PROCESSING -> QUEUED bounded; FAILED terminal/new scan to retry. Scan INCONCLUSIVE is quality, not an invented anomaly type.
- Idempotency scoped to store/user/method/route and canonical semantic body/header; 24h response retention. Recheck authorization before replay; same semantic replay returns committed response before stale version guard as approved in CR02. Different body/version conflict. Business uniqueness survives TTL.
- An uploaded URL remains reusable until expiry; HEAD alone does not prevent replacement. Seal/pin bytes, checksum actual content and validate bounded decode, private storage and authorized short-lived GET. Never log URL/token/image bytes. Avoid hardcoded localhost signatures unreachable from Android; distinguish internal object endpoint and allowed signer URL.
- PostgreSQL is business truth; outbox is mandatory; RQ delivery is at-least-once. Lease generation/fenced completion prevents stale worker results; uniqueness prevents duplicate observations. Result persistence and status commit atomically.
- Fixture mode only emits known hash goldens; arbitrary photos produce no fabricated detections. Explicit fixture provenance/watermarks, no measured accuracy claim.
- Inventory snapshots append-only/manual/synthetic, never written by LLM/photo/task completion. Historical seeded tasks are explicitly synthetic; no early approval implementation.

## Testing and evidence

Implement tests concurrently with features. Materialize C-CONTRACT/C-PY/C-DB and exact test files in planning/02/04; use real isolated PostgreSQL/Redis/private storage, not SQLite to claim transaction safety. Add every endpoint to table-driven role/UUID substitution/error validation. Test lost responses/duplicate requests, Redis outages, overwritten finalized object and stale worker completion from Phase 1.

CI validates OpenAPI 3.1 and schema examples, pinned dependencies/locks, strict Python types/lint, migrations/constraints/seeds, typed-client drift via A and security redaction. Set up CAPI/CWORKER/test isolation from planning/04, then publish actual versions/commands. No commands are currently implemented or passed.

Checkpoint coherent slice with task ID/commit after focused tests pass. Append docs/handoffs/agent-b/TASK_ID-UTC.md using 08: files, assumptions, API/schema/approved CRs, migration result, commands/exits/output, sanitized API/DB/log evidence, limitations, rollback/safe retry and next step. Never claim unrun tests passed. Reviewer consolidates canonical tracker; you read your own latest handoff if it lags.

## Phase 2 after release

Read planning/07; the same CLI B retains all backend/worker/agent ownership while A temporarily handles ml/.

P2-BE-001 typed inference handshake + manager decisions/deterministic rules on manual goldens -> P2-BE-002 bounded persisted LangGraph -> P2-BE-003 deterministic atomic approval. These may run beside A data/models. Then P2-BE-004 joins A's verified artifact/library into real worker; A returns to P2-FE-001.

Tools get_confirmed_anomaly/get_planogram_slot/get_inventory_snapshot/get_product/get_scan_evidence/get_recent_tasks_for_sku are typed/read-only/scoped. Backend sets IDs. Max 6 tools/2 turns/30s plus approved cost cap. Checkpoints/graph nodes never create task, write stock, approve or purchase. Wrong quality/type/refs/stock/duplicate yields typed no-proposal result. Actual provider use requires D06; offline provider fixtures are tests only.

Approval locks scoped work/anomaly/proposal in deterministic order; checks actor/current membership, If-Match, status/expiry/confirmation, frozen evidence/current configuration, latest fresh stock/available quantity and active-task duplication; atomically inserts one task, marks EXECUTED, audit and idempotency. Enforce proposal AND anomaly uniqueness, distinct-key/run race tests, lost-response replay and unchanged stock. No manager override of stale stock in v1.

Run C-AGENT-OFFLINE, approved C-AGENT-LIVE, C-APPROVAL and C-PIPELINE-EVAL with exact hashes/denominators; all real provenance/evidence required for Gate C.

## Phase 3 and recovery

P3-BE-001 staged deployment with approved budget/credentials, TLS/private S3/secrets, single migration/backup/rollback; P3-BE-002 recovery/rate quotas/retention/observability/restore/labeled non-actionable provider fallback and security/load scripts. Keep source-private assets/data out of public artifacts. Reviewer assesses measured outputs and signs release; passing a checklist is not authority for unapproved spending/publication.

Escalate genuine product/contract/rights/security/credentials/data/device/destructive/gate blockers only. Continue independent tasks. Never force-reset, delete shared files/volumes, drop DBs, roll back destructive migrations or disable auth to get a green check. Resume with planning/10 and task-specific evidence, not a project restart.
