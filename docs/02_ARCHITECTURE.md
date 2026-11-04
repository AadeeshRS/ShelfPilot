# 02 — System Architecture

## Architecture style

Modular monolith API + separate asynchronous worker, two clients, single PostgreSQL database. Avoid early microservices, CQRS complexity and vendor-specific lock-in. The worker shares domain services/contracts but does not expose public business mutation endpoints.

```mermaid
flowchart LR
  A[React Native Android app] -->|JWT, HTTPS| API[FastAPI REST API]
  W[Next.js manager dashboard] -->|JWT, HTTPS| API
  ID[Supabase Auth] -->|JWKS validation| API
  API --> PG[(PostgreSQL)]
  API --> OB[(MinIO local / S3 cloud)]
  API --> R[(Redis queue)]
  R --> Q[Python RQ worker]
  Q --> PG
  Q --> OB
  Q --> CV[Detector + SKU recognizer]
  Q --> E[Deterministic discrepancy engine]
  Q --> LG[LangGraph investigation]
  LG -->|allowlisted read tools| API2[Store-scoped domain read services]
  API2 --> PG
  API -->|post-approval atomic service| T[Task creation]
  T --> PG
```

## Modules and ownership

| Area | Owned by | Responsibility |
|---|---|---|
| `apps/mobile` | mobile/frontend agent | Capture, review, upload, status polling, scan/results, task progress |
| `apps/web` | mobile/frontend agent or assigned web agent | Review queue, anomaly detail, proposal approvals, task board, metrics |
| `services/api/auth` | backend agent | Validate identity JWT, resolve memberships and role |
| `services/api/catalog` | backend agent | SKUs, shelves, planograms, inventory snapshots |
| `services/api/scans` | backend agent | Upload intent, finalize, scan query and state machine |
| `services/api/anomalies` | backend agent | Deterministic anomaly state, scoped evidence access |
| `services/api/proposals` | backend agent | Approval concurrency, task creation, audit |
| `services/worker/inference` | CV agent with backend integration | Image validation, model adapter, boxes and SKU predictions |
| `services/worker/agents` | AI agent owner | LangGraph read-only analysis, proposal draft, persistence |
| `infra` | backend/infra agent | Compose, migrations, CI, secrets handling |

## Architecture rules

1. `store_id` belongs to one tenant; every read/write checks caller's active membership and store scope. Never trust tenant ID from JSON over authenticated membership.
2. Data access: route → auth / policy → domain service → repository → PostgreSQL. Agent tools call domain **read services**, never raw SQL supplied by the LLM.
3. The worker has write permission only for scan observations, anomalies, agent runs and proposals; inventory and tasks remain server-controlled.
4. External LLM receives minimum needed structured records, not arbitrary image bytes by default. Untrusted OCR/product labels are sanitized/treated as data.
5. Storage uses private buckets; upload is presigned to a restricted key; `upload-complete` performs verification prior to queueing.
6. Database is source of truth for job state; RQ is delivery mechanism, not source of business state. Recovery reconciler requeues stale jobs idempotently.
7. All workflow operations have consistent correlation IDs: `request_id`, `scan_id`, `agent_run_id`, `proposal_id`.

## Scan sequence

```mermaid
sequenceDiagram
  participant App as Mobile
  participant API as FastAPI
  participant Store as Private object store
  participant DB as PostgreSQL
  participant Q as Worker queue
  App->>API: POST /stores/{id}/scans (shelf_id, metadata)
  API->>DB: insert scan CREATED
  API-->>App: scan_id, scoped PUT upload URL
  App->>Store: PUT JPEG (content-type, size)
  App->>API: POST .../upload-complete (checksum)
  API->>Store: HEAD / validate content and object
  API->>DB: transition UPLOADED then QUEUED
  API->>Q: enqueue scan_id idempotently
  Q->>DB: transition PROCESSING
  Q->>Store: read bytes
  Q->>Q: quality -> detection -> recognition -> discrepancy
  Q->>DB: detections/anomalies + ANALYZED (transaction)
  App->>API: GET scan (poll)
  API-->>App: status, evidence and summary
```

## Agent and approval sequence

```mermaid
sequenceDiagram
  participant M as Manager web
  participant API as FastAPI
  participant G as LangGraph worker
  participant DB as PostgreSQL
  M->>API: Confirm anomaly (decision)
  API->>DB: OPEN -> CONFIRMED with actor/audit
  M->>API: POST agent-runs for confirmed anomaly
  API->>DB: create agent run QUEUED
  API->>G: enqueue investigation
  G->>DB: read scoped anomaly, planogram, inventory, catalog
  G->>DB: save evidence-linked PENDING_APPROVAL proposal
  M->>API: POST proposal decision APPROVE + idempotency key
  API->>DB: transaction: re-check auth, version, expiry, duplicate key
  API->>DB: mark proposal EXECUTED + insert one task + audit
  API-->>M: created task_id and proposal state
```

## Deployment topologies

- **Local:** Docker Compose for `api`, `worker`, `postgres`, `redis`, `minio`, optional Supabase local auth; Next and Expo dev server separately. Tests can use a signed-test-token fixture, **never enabled in public deployments**.
- **Staging:** TLS HTTPS, private object bucket, managed relational DB/Redis where feasible, worker container, cloud logs.
- **Portfolio deployment:** same container architecture on AWS ECS/Fargate or EC2 (decide after cost review); S3 for images; no need for Kubernetes.

## Failure handling

- Upload interrupted: scan stays `CREATED`; client may retry via new upload intent before TTL, then cleanup sweeper expires abandoned scan.
- Worker crash: database lease expires and reconciler returns `PROCESSING` to `QUEUED` within configured max attempts; never duplicate detection rows.
- Inference unavailable: `FAILED` with classified error, retry if transient; no anomalies silently fabricated.
- Agent timeout: `FAILED`; manager can use deterministic read-only summary; no task created.
- Concurrent approvals: optimistic version check + unique `task.proposal_id` + transaction gives at-most-one task.
- Stale planogram: scan stores `planogram_version_id` at create time; compare only to that frozen version.

## Scalability boundaries

At v1 loads (~1 store, occasional scans) API and worker can run on one machine with 1–2 worker processes. Scale worker replicas based on queue depth; place GPU-enabled inference behind a versioned adapter only when volume justifies it. Do not promise production-grade throughput until load-tested.
