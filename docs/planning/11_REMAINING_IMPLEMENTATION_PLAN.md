# ShelfPilot remaining implementation plan

**Reviewed 16 December 2026 against `main` at `d5e0d62`.** This is the execution plan for one person building an Android app and manager dashboard for a portfolio demo. Package IDs link the work to the existing [master plan](02_MASTER_EXECUTION_PLAN.md).

**Start with the [Phase 1 polish and demo prompt](../executor-prompts/PHASE-1-polish-and-demo.md).** The local fixture workflow is built and the first handoff contains rendered web and Android evidence. Refine the existing screens, verify the complete flow on the custom Android build, record the short walkthrough, then submit it for Gate B acceptance. [First demo handoff](../handoffs/agent-b/P1-RV-002-Gate-B-2026-12-14.md)

## What a finished app demonstrates

A store associate signs in on Android, selects a shelf, captures a photo and watches the scan finish. The manager opens the same private image and its evidence on web, confirms an anomaly, reviews a bounded investigation with stock and planogram citations, and approves one internal task. The assigned associate completes the task. The dashboard reflects the persisted outcome. A cropped image or insufficient stock produces a clear reason to retake the photo or verify stock.

Use one controlled demo store, two shelves to start, and 10–20 permission-cleared products. Seed a second store and extra identities for authorization tests. Show visible shelf facings and separately sourced inventory snapshots. Task approval and completion leave inventory balances unchanged. [Project charter](../00_PROJECT_CHARTER.md) · [Acceptance matrix](../13_ACCEPTANCE_MATRIX.md) · [Portfolio demo](../17_PORTFOLIO_DEMO.md)

## Current checkpoint

| Area | Verified or present | Remaining |
|---|---|---|
| Backend and data | Four Alembic migrations, verified JWT identity, store-scoped domain data, task updates, private uploads and RQ fixture processing are implemented. The review reran lint, mypy and 39 API tests. | Rerun isolated integration on the final demo revision and submit Gate B proof. The local PostgreSQL role check could not connect in this session. |
| Contract | OpenAPI v1.1.0 and generated types match Gate A. OpenAPI lint, 36 schema examples, four operation/header checks and both JPEG checks passed on review. | Keep the freeze while polishing the demo. |
| Infrastructure | The executor previously ran a disposable local stack with PostgreSQL, Redis, Garage and RQ. The local fixture walkthrough uses the loopback issuer. | Docker Desktop's Linux Engine was unavailable to the reviewer. Full demo runtime and hosted CI were not rerun here. Staging and release operations belong to Phase 3. |
| Product and evidence | Expo Android and Next.js web connect to the local API. The handoff shows full and cropped fixtures, native capture and seeded task completion. | Refine the UI, capture both fixture paths on the installed development build, check camera denial and interrupted upload, and record the final demo. Gate B acceptance is pending. |

The frozen contract SHA-256 is `d2e64d5386448fb098c406602ad4d149a80c4232c5f0ec3f489e00100a92b255`. OpenAPI lint, 36 schema examples, four operation/header assertions, both JPEG checks, generated-type drift, strict TypeScript and the lock check passed again. [Gate A release record](08_PROGRESS_TRACKER.md#gate-a-release-record--2026-12-12-utc) · [Bootstrap handoff](../handoffs/agent-b/P1-BE-001-2026-12-12.md)

## Phase 1 — Ship a working fixture-based scan and review

### Gate A complete

**P1-RV-001 · VERIFIED.** The reviewer froze the contract and generated types at `407b79c` and accepted the solo preflight. The storage disposition approves the pinned Garage Linux amd64 build for isolated local development and ephemeral CI. The bootstrap handoff records the first successful integrated smoke. [Gate A release record](08_PROGRESS_TRACKER.md#gate-a-release-record--2026-12-12-utc) · [D04 storage review](../15_ADR.md#d04-amendment-for-review-2026-12-12)

### I1 bootstrap complete

**P1-BE-001 · VERIFIED.** The reviewer confirmed both invalid option cases fail at startup without exposing credentials, reran the backend and contract checks, and accepted the executor's isolated Docker results. Continue from I1 through the existing Phase 1 package dependencies. [I1 acceptance](08_PROGRESS_TRACKER.md#i1-acceptance-and-release--2026-12-14-utc) · [Executor smoke evidence](../handoffs/agent-b/P1-BE-001-I1-2026-12-14.md)

### Phase 1 package checklist

| Order and packages | What you build | Acceptance evidence |
|---|---|---|
| 1. P1-BE-002 | Add the identity migration for tenants, stores, users and memberships. Verify Supabase access tokens and resolve current roles from DB membership. Implement `GET /v1/me` and `GET /v1/stores` and the shared authorization policy for later resources. | Fresh migration, a verified development login, rejected invalid/expired tokens, active-store filtering, and denial for inactive or unauthorized identities. Use deterministic signing fixtures for automated tests and record live Supabase proof separately. |
| 2. P1-BE-003 | Add and seed domain data for SKUs, shelves, planograms, synthetic stock and assigned tasks. Implement scoped catalog/planogram/task operations, allowed assignment/progress and persisted metrics. Keep separate migration, application and worker permissions. | Repeatable seed, frozen planogram version, typed pagination, rejected out-of-store assignment and invalid task transitions, and verified counts. The seeded task may have a null proposal ID. |
| 3. P1-FE-001 | In `apps/mobile/` and `apps/web/`, scaffold the Android Expo development build and Next.js manager app. Use strict TypeScript and the generated contract types for the request client. Add sign-in, store switching and a minimal shell on each platform. | Android launches in a development build. Both clients can log in and select the right store. Session refresh and store changes preserve the correct isolation. The same contract hash governs both clients. |
| 4. P1-BE-004 | Implement scan creation, signed upload, renewal, finalize and authorized image access. Verify the uploaded JPEG's type, size and checksum and seal its bytes before queueing. Commit the scan transition and outbox event in one transaction. | A real private upload completes once under replay, a late PUT cannot replace sealed bytes, and an outbox event survives queue unavailability. Test scope, checksum and URL expiry. |
| 5. P1-BE-005 | Process scan jobs through Redis/RQ. Claim work with a lease, use exact fixture hashes and persist results, quality and provenance atomically. Expose status, detections and anomalies through the frozen API. | One logical result after retries and worker restart. The scan retains the planogram used at capture. Known fixtures return repeatable results and fresh unrecognized bytes return a labeled inconclusive result. |
| 6. P1-FE-002 | On Android, implement shelf selection, permission, camera, preview/retake, upload, polling, evidence and scan history. Add a fixture-file path for the exact-byte demo using the existing upload API. | A real camera capture uploads privately and shows the unsupported-fixture state. A known JPEG exercises the expected boxes and missing-facing result. Verify signed upload from the emulator, overlay orientation, retry, expired upload, denied camera, empty/error states and accessible evidence text. |
| 7. P1-FE-003 | On web, implement scan and anomaly lists, evidence detail and seeded task assignment. On mobile, implement assigned task progress. Use actual recorded rows for metrics exposed in this slice. | In a native development build and desktop browser, the two roles see the same authorized evidence. A manager can assign seeded work and the assignee can persist progress through completion. Capture the web evidence and Android recording. |
| 8. P1-RV-002 | Review the integrated build and sign Gate B with tests and a recording tied to one revision. | Prove private real uploads, the full fixture result and cropped result, fresh capture, tenant/role denial, idempotent upload, worker recovery and frozen planogram history. Approval concurrency is covered in Phase 2. |

Keep the capture and review screens task-focused. Put photo, shelf, scan status, evidence and the next action in the main visual order. Use text for uncertainty and fixture provenance, readable labels and keyboard focus on web, and a screen-reader equivalent for photo overlays. [UX flows](../07_UX_FLOWS.md) · [Gate B delivery evidence](04_TEST_GATES_AND_EVIDENCE.md#gate-b--phase-1-functional-fixture-slice)

## Phase 2 — Deliver real recognition and manager-approved work

| Order and packages | What you build | Acceptance evidence |
|---|---|---|
| 1. P2-CV-001 | In `ml/data/`, collect rights-cleared images and references. Record SKU, source, rights, labels, hashes and capture session. Include lookalikes, unknown products, partial views and glare. Agree on D07 data minimums and metrics before the experiment. Group and freeze train, validation and test splits before augmentation. | Reproducible manifests and disjoint session/setup groups. The holdout covers known classes, unknown products and incomplete views. |
| 2. P2-CV-002, P2-BE-001 | Build a PyTorch detector and one SKU recognition baseline. Calibrate recognition and unknown thresholds on validation. Build deterministic rules for geometry, visible facing counts and discrepancy candidates. Implement manager anomaly confirmation, dismissal and verified resolution using scoped immutable evidence. Freeze the internal model adapter. | Model and gallery hashes, a model card, held-out evaluation, deterministic rule cases, and conservative abstention for coverage/recognition failures. Manager role and version checks pass. |
| 3. P2-BE-002 | In the worker and API, implement a fixed LangGraph investigator with durable checkpoints, scoped read-only tools, bounded model use and typed citations. A deterministic precheck decides whether a proposal is eligible. Preserve provider, model and prompt provenance. Add the live provider only after D06 is resolved. | Run the 30-case offline suite and separate live-provider evaluation. Validate citations and output, safe abstentions, durable restart and provider failures. The graph has zero task or inventory write capabilities. |
| 4. P2-BE-003 | Implement the deterministic approval transaction in PostgreSQL. Recheck manager/admin scope, version, expiry, fresh stock, latest planogram and duplicate work. Commit one task and audit decision if approval is valid. | Authorized replay and concurrent requests produce exactly one task and one decision audit row. Other roles are denied. A rejected, expired or stale proposal creates no task. Inventory snapshots remain unchanged. |
| 5. P2-BE-004, P2-FE-001 | Wire the registered model into the worker. Persist `server_model` evidence and integrate web investigation, citations, approval/rejection, metrics and Android task completion. Display stale stock, unknown products, partial coverage and failures clearly. | A genuine photographed shelf reaches the dashboard, then review, real investigation, approval and completion. A cropped photo and stale/insufficient stock demonstrate safe outcomes. |
| 6. P2-RV-001 | Review Gate C with a common released revision, held-out model report, pipeline evaluation, real-provider evidence, role tests and approval concurrency results. | Record per-SKU performance, alert precision/recall, abstention, false alerts, latency, cost and failure cases. D07 settles the proposed macro F1 ≥ 0.85 and high-confidence alert precision ≥ 0.90 targets before experiments. Record denominators so high abstention cannot masquerade as quality. |

The main workload in this phase is data collection and evaluation. Start with a controlled shelf and one baseline. Expand the dataset where measured errors justify it. [CV specification](../05_CV_ML_SPEC.md) · [Agent workflow](../06_AGENT_WORKFLOW.md) · [Gate C delivery evidence](04_TEST_GATES_AND_EVIDENCE.md#gate-c--phase-2-actual-image-to-reviewed-task)

## Phase 3 — Make the demo deployable, reproducible and ready to show

| Order and packages | What you build | Acceptance evidence |
|---|---|---|
| 1. P3-BE-001 | After D08, set up controlled staging, private S3, HTTPS, runtime secrets and a repeatable release/migration process. Pin the model and application versions. | Clean staging rollout and smoke test of sign-in, private upload, model and approval. Rehearse a compatible rollback and verify that test authentication is disabled in staging. |
| 2. P3-BE-002 | Add operational telemetry, rate/size and spend limits, retention cleanup, backup/restore, queue recovery and a labeled read-only rule fallback for provider outages. | Test worker, DB, storage and provider failures. Restore a disposable copy, reconcile jobs, check private image retention and verify that logs omit secrets and signed links. |
| 3. P3-FE-001 | Test the real Android device and keyboard/screen-reader flows on web. Capture representative success and failure states. | Physical device capture and completion, accessibility checks, and reproducible runbook and demo media. |
| 4. P3-RV-001, P3-RV-002 | Measure system performance, gather the release evidence and record Gate D. Publish the reproducible README, architecture diagram, test and model reports, limitations and a 3–5 minute walkthrough. | Report actual sample counts, workload, hardware, p95 and cost. The current proposed targets are p95 reads under 400 ms and scan processing under 20 seconds after upload. Use measured results for resume bullets. |

The core release can use seeded administration. Keep iOS, offline sync, on-device inference, broad admin/import screens, arbitrary SKU recognition and live stock/POS integration outside this v1 delivery. [Operations](../11_INFRA_OPERATIONS.md) · [Backlog](../16_PRODUCT_BACKLOG.md) · [Gate D delivery evidence](04_TEST_GATES_AND_EVIDENCE.md#gate-d--phase-3-release-readiness)

## What you need to provide and when

| When | Your input |
|---|---|
| P1-BE-002 live identity proof | A development Supabase project with asymmetric signing keys and demo identities. Automated tests use synthetic signing keys. Record live login separately. |
| Phase 1 live sign-in and capture | A development Supabase project, its URL and client publishable key in your local client configuration, demo associate and manager identities, and an Android SDK/emulator. |
| Phase 2 data and model work | Rights-cleared demo products and capture access, an agreed evaluation protocol and suitable compute. A CPU baseline is sufficient to start the evaluation. |
| Phase 2 live investigation | A chosen provider and model, a data/retention decision and a spend cap. Add the provider token to server-only configuration when needed. |
| Phase 3 staging | Your approved hosting and storage budget, retention choices and access to a physical Android device. |

Phase 1 has no external LLM dependency. Keep passwords and server credentials in local ignored configuration or the deployment secret store. The reviewer needs the results and configuration shape to check the work. [Owner decisions and resources](09_DECISIONS_AND_BLOCKERS.md) · [Local development](../18_LOCAL_DEVELOPMENT.md)

## How to work through the list

Take one slice at a time. For each slice, commit the working revision, record the changed files and contract/schema impact, run the tests relevant to the slice, and save one reproducible proof of the behavior. For screens, include screenshots or a recording. Use the [master plan](02_MASTER_EXECUTION_PLAN.md) for proposed file paths, the [test matrix](04_TEST_GATES_AND_EVIDENCE.md) for commands and proof, and the [tracker](08_PROGRESS_TRACKER.md) for gate releases.

Stop release on a cross-store data leak, public private media, unauthorized or duplicate task creation, model write access, lost approved work, or a silent inference failure. Resolve the owning slice and repeat the affected evidence. Re-estimate the remaining work after the integrated fixture demo and again after the first rights-cleared data pilot. [Acceptance matrix](../13_ACCEPTANCE_MATRIX.md) · [Prior effort assumptions](01_FEASIBILITY_AND_SPEC_AUDIT.md#scope-effort-and-cost-assessment)
