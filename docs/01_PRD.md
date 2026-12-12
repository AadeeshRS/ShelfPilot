# 01 — Product Requirements Document

**Status:** Proposed v1 scope with phase labels. **Owner:** product owner / reviewer.  
**Requirements IDs:** `FR-*` functional; `NFR-*` non-functional. Acceptance tests map to `13_ACCEPTANCE_MATRIX.md`.

## Problem statement

A shelf may visually look underfilled or non-compliant, but staff must cross-reference a planogram, catalog, and stock record before taking action. Manual review is error-prone and disconnected from task management. ShelfPilot reduces this coordination gap using camera evidence, deterministic comparisons, and explainable agent assistance.

## Goals / non-goals

**Goals:** accurate evidence collection, useful candidate alerts, appropriate uncertainty, task workflow, auditable approvals, usable Android/web flows, measurable ML engineering.  
**Non-goals:** final stock truth from images, replacing POS/ERP, autonomous purchasing, barcode-only scanning as the core differentiator, unsupervised agent commands.

## Roles and permissions

| Operation | Associate | Manager | Admin |
|---|---:|---:|---:|
| View assigned store/shelves/catalog | Yes | Yes | Yes |
| Create/inspect own scan | Yes | Yes | Yes |
| View other scans in same store | No | Yes | Yes |
| Confirm/dismiss anomaly | No | Yes | Yes |
| Request AI investigation | No | Yes | Yes |
| Approve/reject agent proposal | No | Yes | Yes |
| View and update assigned task progress | Yes | Yes | Yes |
| Assign or unassign open tasks | No | Yes | Yes |
| Manage catalog, planogram, membership, inventory snapshots | No | No | Yes |

Role is evaluated per store membership in backend, not from arbitrary client claims.

## Epics, functional requirements and priority

### E1 — Identity and stores

- **FR-001 P0 (Phase 1):** Log in using external identity provider and receive a short-lived verified access token. On invalid/expired token, client can recover without data loss; API returns typed `401`.
- **FR-002 P0 (Phase 1):** Multi-store membership and store switcher. Every resource is tenant/store scoped. No cross-store leaks.
- **FR-003 P1 (Phase 3):** Admin-facing user invitation and membership management; seed/bootstrap fixture suffices earlier.

### E2 — Catalog, shelves, planograms and inventory

- **FR-010 P0 (Phase 1):** Seed/create catalog of 10–20 distinct SKUs with display name, identifier, active flag, reference photo, and optional barcode.
- **FR-011 P0 (Phase 1):** Shelves have human-readable code, zone and active planogram with slot IDs, expected SKU, row/column and expected facing count.
- **FR-012 P0 (Phase 1):** Inventory snapshot stores on-hand, reserved, timestamp, source (`manual`, `synthetic`, later `integration`), and freshness. Never treat photograph as inventory update.
- **FR-013 P1 (Phase 2):** Manager sees stale/unknown inventory indicators and never receives unqualified stock availability claims.
- **FR-014 P1 (Phase 3):** Admin CRUD/import of catalog/planograms/inventory via validated import with preview and audit trail.

### E3 — Mobile shelf scanning

- **FR-020 P0 (Phase 1):** Associate chooses store/shelf, grants camera permission, takes one high-resolution photo, reviews it, then uploads.
- **FR-021 P0 (Phase 1):** Use upload intent, short-lived presigned URL and `upload-complete` confirmation; avoid base64 image in JSON.
- **FR-022 P0 (Phase 1):** Display scan state (`CREATED`,`UPLOADED`,`QUEUED`,`PROCESSING`,`ANALYZED`,`FAILED`) and retryable failure details.
- **FR-023 P0 (Phase 1):** Mobile results show overlays for each detection, SKU candidate, score band, planogram expected/observed, model version and reason if uncertain.
- **FR-024 P1 (Phase 2):** Explain photo quality, missing shelf coverage, blur/occlusion and capture guidance. Mark low-coverage scans `inconclusive` instead of creating high-confidence missing-facings alerts.
- **FR-025 P2 (Phase 3):** Optional durable on-device capture queue for interrupted uploads; sync only when online and authenticated. **Not required for initial MVP.**

### E4 — Computer vision and discrepancy engine

- **FR-030 P0 (Phase 1):** Deterministic fixture model returns fixed detections for test images; all results labeled `fixture`. This enables end-to-end UI/API tests before ML training.
- **FR-031 P0 (Phase 2):** Versioned detector proposes product boxes; recognizer matches crops to 10–20 target SKUs with explicit unknown class.
- **FR-032 P0 (Phase 2):** Compare observed visible facings to active planogram using bounded matching and confidence thresholds. Candidate types: `MISSING_FACINGS`, `MISPLACED_PRODUCT`, `UNRECOGNIZED_PRODUCT`. Unsupported issues are `INCONCLUSIVE` or omitted, not fabricated.
- **FR-033 P0 (Phase 2):** Attach evidence: scan, image, detection IDs, planogram slot, observed/expected count, confidence band and model/rule versions.
- **FR-034 P0 (Phase 2):** Anomaly lifecycle: `OPEN -> CONFIRMED|DISMISSED`, and `CONFIRMED -> RESOLVED`. Human confirmation required for action planning.
- **FR-035 P1 (Phase 3):** Admin can view class-level false positives, error patterns, drift and quality dashboard.

### E5 — Agentic operations

- **FR-040 P0 (Phase 2):** Manager can request investigation only for `CONFIRMED` anomalies.
- **FR-041 P0 (Phase 2):** LangGraph uses a fixed graph and allowlisted, store-scoped **read-only** tools. Return citations to source records, uncertainty, proposal reason and recommended task fields.
- **FR-042 P0 (Phase 2):** Proposal state `PENDING_APPROVAL` allows approve/reject; backend checks permissions, status, expiry and optimistic version.
- **FR-043 P0 (Phase 2):** Approval atomically creates one internal restock task using idempotency. Approval cannot mutate inventory, order stock, or call vendors.
- **FR-044 P0 (Phase 2):** Preserve agent tool traces, run status, model/prompt versions, input evidence IDs and human decisions in audit log.
- **FR-045 P1 (Phase 3):** Graceful deterministic recommendation when LLM provider is unavailable; clearly label it as rule-based, not AI-generated.

### E6 — Tasks and dashboard

- **FR-050 P0 (Phase 1):** View/assign tasks and progress `OPEN -> IN_PROGRESS -> DONE`, with `CANCELLED` by manager/admin. Phase 1 manual task creation may exist only in test fixtures, not a public API.
- **FR-051 P0 (Phase 2):** Dashboard supports anomaly filters, scans by date/status, proposal approval queue, task board and evidence detail panel.
- **FR-052 P0 (Phase 2):** Activity widgets use persisted data: scans today, open anomalies, pending approvals, tasks by state, processing errors.
- **FR-053 P1 (Phase 3):** Audit filters/export and per-store scan analytics.

## Core journeys

**Journey A:** Login → choose store/shelf → capture/preview → upload → processing → review overlays/anomalies → return to assigned work.  
**Journey B:** Manager selects confirmed alert → agent investigates → proposal with planogram and inventory citations → approves → task appears for associate.  
**Journey C:** Associate starts/completes task → manager dashboard reflects progression; anomaly may be manually marked resolved after verification.

## UX requirements

- Clearly distinguish `detected`, `candidate SKU`, `confirmed anomaly`, `agent suggestion`, and `approved task`.
- Show `Unknown` and `Inventory stale` instead of inventing confident values.
- Support camera-denied, invalid shelf, expired token, upload retry, upload timeout, scan failed, no results, empty queue, unavailable LLM.
- Mobile: touch targets, overlay color + text/shape, reasonable low-bandwidth messages. Web: keyboard navigation, labelled buttons, focus management.

## Nonfunctional requirements

- **NFR-001 Security:** JWT verification, store-scoped RBAC, object-level checks on every endpoint; immutable audit events for sensitive actions.
- **NFR-002 Reliability:** retry-safe upload completion and manager approvals; separate background worker; failed jobs visible and recoverable.
- **NFR-003 Latency targets (proposed):** p95 JSON read API < 400 ms in local/staging test environment; p95 single-image total scan pipeline < 20 seconds excluding upload, for small controlled demo. Validate with real hardware/cloud, not just mocks.
- **NFR-004 Data:** PostgreSQL transactional constraints, schema migrations, image size/type validation, images deleted via retention policy.
- **NFR-005 Accessibility:** important statuses not color-only; contrast; screen-reader labels; keyboard for web.
- **NFR-006 Observability:** correlation/scan IDs in API, job, agent logs; metrics for errors, latency, approvals, model uncertainty.
- **NFR-007 Reproducibility:** pinned versions/lockfiles, deterministic tests, dataset manifests, split controls, model evaluation reports.
- **NFR-008 Privacy:** no background camera stream, consented capture, private object storage, no default third-party image forwarding.

## Proposed MVP acceptance walkthrough

1. Authenticated associate creates a scan of `SHELF-A1`; image appears in private storage and completes asynchronously.
2. Fixture service yields missing visible facing count for one SKU, with evidence overlay; an inconclusive sample yields no confirmed claim.
3. Manager confirms the anomaly; starts agent run; agent queries approved read-only tools and emits one auditable proposal.
4. Non-manager cannot approve. Manager approval creates exactly one task even if API request is retried twice.
5. Associate marks task done; dashboard updates. Cross-store access is denied; no stock quantity changes.

## Explicit launch criteria

All P0 requirements implemented for selected phase; every acceptance row passes; unauthorized action tests pass; documented real-device demo; genuine metrics are reported separately from proposed targets.
