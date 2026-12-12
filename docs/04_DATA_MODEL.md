# 04 — PostgreSQL Data Model and State Machines

## Design conventions

- UUID PKs (`id`), `created_at` and `updated_at` `timestamptz`; `version bigint` for optimistically locked rows.
- `tenant_id` and `store_id` are persisted where relevant; foreign keys ensure membership and store relations.
- Immutable evidence events and audit trail; soft delete catalog/store entities rather than removing referenced rows.
- Unique constraints and validation live in DB **and** domain layer. Tenant-scoped queries always join resolved store scope.

## Main tables

| Table | Important columns (beyond id/timestamps) | Constraints / purpose |
|---|---|---|
| `tenants` | `name`, `status` | business organization |
| `stores` | `tenant_id`, `name`, `code`, `timezone`, `status` | unique `(tenant_id, code)` |
| `users` | `auth_subject`, `display_name`, `email` | `auth_subject` unique; identity provider authoritative for auth |
| `store_memberships` | `store_id`, `user_id`, `role`, `active` | unique `(store_id,user_id)`; `ASSOCIATE`, `MANAGER`, `ADMIN` |
| `products` | `tenant_id`, `sku_code`, `name`, `image_key`, `barcode`, `active` | unique `(tenant_id, sku_code)` |
| `shelves` | `store_id`, `code`, `zone`, `active`, `current_planogram_version_id` | unique `(store_id,code)` |
| `planogram_versions` | `shelf_id`, `version_number`, `effective_at`, `status` | immutable once published |
| `planogram_slots` | `planogram_version_id`, `row_no`, `col_no`, `product_id`, `expected_facings`, `zone_polygon` | unique `(version,row_no,col_no)`; `expected_facings >= 0` |
| `inventory_snapshots` | `store_id`, `product_id`, `on_hand`, `reserved`, `observed_at`, `source`, `recorded_by` | append-only, nonnegative counts, `reserved <= on_hand` |
| `scans` | `store_id`, `shelf_id`, `actor_user_id`, `planogram_version_id`, `status`, `quality_status`, `object_key`, `sha256`, `inference_source`, `model_version`, `attempt_count`, `error_code`, `version` | idempotent and state-checked transitions |
| `detections` | `scan_id`, `product_id nullable`, `bbox_normalized`, `detection_score`, `sku_score nullable`, `is_unknown`, `model_version`, `source` | immutable after `ANALYZED` |
| `anomalies` | `scan_id`, `planogram_slot_id nullable`, `type`, `status`, `expected_facings`, `observed_facings`, `confidence_band`, `evidence_json`, `version`, `reviewed_by` | candidate alert / human verification |
| `agent_runs` | `store_id`, `anomaly_id`, `status`, `langgraph_thread_id`, `provider`, `model`, `prompt_version`, `error_code`, `started_at`, `finished_at` | full run lifecycle and checkpoints |
| `agent_proposals` | `agent_run_id`, `anomaly_id`, `status`, `product_id`, `quantity`, `reason`, `evidence_refs`, `expires_at`, `version` | no side effects until approved |
| `tasks` | `store_id`, `shelf_id`, `proposal_id`, `anomaly_id`, `assignee_user_id`, `product_id`, `quantity`, `status`, `completed_at`, `version` | unique proposal and anomaly for executed work; seeded Phase 1 rows may omit both |
| `audit_events` | `store_id`, `actor_user_id nullable`, `entity_type`, `entity_id`, `action`, `before_json`, `after_json`, `request_id`, `occurred_at` | append-only; no secrets or image bytes |
| `idempotency_records` | `store_id`, `actor_user_id`, `method`, `route_key`, `idempotency_key`, `request_hash`, `response_status`, `response_json`, `expires_at` | unique scope/key, 24h TTL |
| `outbox_events` | `event_type`, `aggregate_id`, `payload`, `published_at`, `attempts` | atomic DB outbox to queue (recommended) |

## Logical relationships

```mermaid
erDiagram
 TENANTS ||--o{ STORES : owns
 STORES ||--o{ STORE_MEMBERSHIPS : grants
 USERS ||--o{ STORE_MEMBERSHIPS : has
 TENANTS ||--o{ PRODUCTS : catalogs
 STORES ||--o{ SHELVES : contains
 SHELVES ||--o{ PLANOGRAM_VERSIONS : versions
 PLANOGRAM_VERSIONS ||--o{ PLANOGRAM_SLOTS : defines
 PRODUCTS ||--o{ PLANOGRAM_SLOTS : expected
 STORES ||--o{ INVENTORY_SNAPSHOTS : snapshots
 SHELVES ||--o{ SCANS : scanned
 SCANS ||--o{ DETECTIONS : returns
 SCANS ||--o{ ANOMALIES : suggests
 ANOMALIES ||--o{ AGENT_RUNS : investigated
 AGENT_RUNS ||--o{ AGENT_PROPOSALS : generates
 AGENT_PROPOSALS ||--o| TASKS : approved_to
 STORES ||--o{ AUDIT_EVENTS : records
```

## Scan status machine

```
CREATED -> UPLOADED -> QUEUED -> PROCESSING -> ANALYZED
                                 |               |
                                 +-------------> FAILED
PROCESSING -> QUEUED    (reconcile transient lease expiry; bounded attempts)
CREATED -> FAILED       (upload abandoned/expired)
```

All transitions validated; `ANALYZED` is terminal unless an explicit new scan is created. `FAILED` is terminal for a scan; client creates a new scan to retry after persistent failure. Idempotent retried `upload-complete` must not enqueue a second job.

## Anomaly status machine

```
OPEN -> CONFIRMED -> RESOLVED
  \-> DISMISSED
```

Only manager/admin may transition. `RESOLVED` means a human verified restoration; `task DONE` alone does not prove resolution.

## Agent run/proposal statuses

- Agent run `QUEUED -> RUNNING -> COMPLETED|FAILED`.
- Proposal `PENDING_APPROVAL -> EXECUTED|REJECTED|EXPIRED|FAILED`. `EXECUTED` means one internal task was created, **not** that stock was delivered.
- An anomaly must be `CONFIRMED` for a pending proposal. Allow one active run or pending proposal per anomaly, and at most one executed task per anomaly. Reject or expire a stale pending proposal before re-investigating. Recurring work requires a new scan and anomaly.

## Task state machine

`OPEN -> IN_PROGRESS -> DONE`, and `OPEN|IN_PROGRESS -> CANCELLED` by manager/admin. Assignees may start or complete their own work. Managers/admins may assign or unassign while `OPEN`; assignment requires an active store member. Both progress and assignment use optimistic locking.

## Evidence and freshness rules

- Each scan freezes the planogram version at creation, so late changes do not rewrite its meaning.
- Use latest inventory snapshot with `observed_at <= agent_run.started_at`; it may be `unknown` if no snapshot exists. In v1, `>24h` old is stale; this is a **configurable demo policy**, not general industry truth.
- On a scan with incomplete shelf capture, do not create `MISSING_FACINGS` anomaly with `HIGH` confidence.
- Keep training image annotations separate from user scan data. Do not quietly use customer scans for training.

## Transaction boundaries

1. `POST scans` inserts `scans` and idempotency record in one transaction; server returns one upload intent.
2. `upload-complete` verifies object, updates status and writes outbox record atomically; relay publishes queue event with at-least-once delivery.
3. Worker upserts by `(scan_id, model_version, detection_index)` in an idempotent transaction; scan status becomes `ANALYZED` once all observations commit.
4. Proposal approval locks the anomaly before run/proposal/task checks and serializes overlapping work by store, shelf and SKU. It rechecks current prerequisites and writes the decision, one anomaly-unique task and one audit event in the same transaction.

## Retention defaults proposed (configurable)

- Source scan images: 30 days unless shorter consent policy; derived thumbnails/results: 90 days; audit: 1 year for demo. Local training assets follow dataset license, not app data policy. Deletion requests cascade through object-store cleanup queues with audit tombstones and safety checks.
