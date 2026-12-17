# Executor prompt — Complete the Phase 1 scan and review demo

> Work in `D:\Code playground\ShelfPilot` as the sole implementer. Deliver the remaining Phase 1 work as one integrated Android-to-web demo. Start at the accepted I1 bootstrap and finish with a Gate B review handoff. Implement, run the stack, exercise both clients, and gather evidence. Continue through the packages below in dependency order. Passing checks on a stable interface let you move to the next package in the same session. Use no sub-agents.

## Target demo

A demo associate signs in on Android, selects a store and shelf, previews a JPEG, uploads it privately and sees a persisted scan result. The manager signs in on web, sees the same scan, opens its image and evidence, and assigns seeded work. The associate starts and completes the task on Android. The dashboard reflects actual task progress and scan counts.

Demonstrate three distinct scan inputs through the real upload and worker path:

| Input | Expected visible result |
|---|---|
| Exact `fixture_good_full_shelf.jpg` bytes | Fixture evidence overlay and one open Slot A missing-facing candidate with two observed and four expected. |
| Exact `fixture_cropped.jpg` bytes | `INCONCLUSIVE` with `INCOMPLETE_COVERAGE` and zero anomalies. |
| A new native camera capture | Private upload completes. The result is `INCONCLUSIVE` with `UNSUPPORTED_FIXTURE`, empty detections and no anomalies. |

Use the existing canonical JPEGs and [expected results](../../contracts/fixtures/seed_manifest.json). Display fixture provenance on both clients. Observations describe visible facings. The task comes from the seed and assignment changes are real. Scans, assignments and completion leave stock balances unchanged.

## Starting point and boundaries

- Read [AGENTS.md](../../AGENTS.md), [README](../../README.md), [charter](../00_PROJECT_CHARTER.md), [delivery plan](../10_DELIVERY_PLAN.md), [I1 acceptance](../planning/08_PROGRESS_TRACKER.md#i1-acceptance-and-release--2026-12-14-utc), the [work packages](../planning/02_MASTER_EXECUTION_PLAN.md#phase-1--contract-lock-and-functional-vertical-slice), [API behavior](../03_API_CONTRACT.md), [data model](../04_DATA_MODEL.md), [UX flows](../07_UX_FLOWS.md), [security spec](../08_SECURITY_PRIVACY.md) and [Gate B evidence](../planning/04_TEST_GATES_AND_EVIDENCE.md#gate-b--phase-1-functional-fixture-slice).
- Run `git status --short --branch`, `git log -6 --oneline` and inspect the diff. The accepted bootstrap is `680bdb38a954ec4420f6d8f3369ba97008858879`. Reuse any newer verified implementation. Preserve existing user changes and local reviewer records. Reuse Docker Compose, readiness, PostgreSQL, Redis/RQ and the approved local Garage configuration from I1.
- Stay on [OpenAPI v1.1.0](../../contracts/openapi.yaml), SHA-256 `d2e64d5386448fb098c406602ad4d149a80c4232c5f0ec3f489e00100a92b255`, and [generated types](../../contracts/generated/typescript/schema.d.ts), SHA-256 `3a528c065dcca72ab043561c41ba1e6c905d43859e0b5851408dc413d2511c3c`. Add typed transport around those types. Record a specific contract conflict for review before changing routes or fields. Keep the canonical image bytes and manifest expectations stable.
- Phase 1 ends with fixture analysis, read-only anomaly review and seeded task assignment/progress. Real recognition, anomaly decisions, investigation, proposal approval, new task creation, cloud deployment and offline sync are later work. This assignment needs a development Supabase project for live sign-in, an Android SDK/emulator and Docker Engine for live integration. Use private owner-managed config for credentials and generated secrets. No paid provider is required.

## 1. Establish the backend workflow

### Verified identity and domain reads — P1-BE-002, P1-BE-003

1. Implement the [identity prompt](P1-BE-002-identity-and-store-membership.md) as the first checkpoint. Add Alembic, tenant/store/user/membership data and repeatable identity seeds. Verify Supabase JWTs against the configured JWKS with the agreed asymmetric algorithms, issuer, audience and expiry. Resolve the current role from active DB membership on each request. Ship typed `GET /v1/me` and `GET /v1/stores` and the shared store-scope policy. Continue after the migration, token verification and store isolation tests pass. Keep any unavailable live-provider proof listed separately.
2. Add the domain migration and idempotent seed for the manifest's demo store, 12 SKUs, two shelves, frozen planogram data, labeled synthetic stock snapshots and seeded tasks. Use stable manifest IDs and separate migration, API and worker grants. Seed task and identity data through the trusted seed path. Exercise migration and repeatable seed on disposable PostgreSQL.
3. Implement scoped shelf, current planogram, catalog, task and metrics operations from the contract. Use bounded pagination and persisted store-local metrics. Enforce optimistic task updates with `If-Match`. Manager or admin can assign open work to an active member of the same store. An associate sees and progresses only their assignments. Audit successful changes and confirm persisted progress after reload. Cover inactive memberships, same-tenant stores without membership, foreign tenants, invalid assignees and stale versions.

### Private upload and fixture evidence — P1-BE-004, P1-BE-005

4. Implement scan creation, signed JPEG PUT, renewal while `CREATED`, completion, polling, image access and history. Freeze the planogram at creation. Bind upload intent to its original size, type and SHA-256. Verify JPEG signature, dimensions and exact bytes and use a separate sealed processing object. Issue short-lived read access after object-level authorization. Keep client-reachable signed hosts configurable for local web and Android where needed.
5. Persist the state transition and unique outbox event together before queue delivery. Scope idempotency by store, actor, method and route as specified. Reauthorize replay and return the original successful status and body. Reject changed requests using the same key. Renew an expired upload intent through the existing operation. Exercise retry after a lost response, Redis unavailability after commit, parallel finalize requests and replacement of the original upload after sealing.
6. Use RQ to claim a queued scan by lease and generation. Verify sealed bytes, select fixture evidence by the exact JPEG hash and persist results with the approved fixture source and model version from the manifest. Commit evidence and terminal status atomically. Keep bounded retries and a recovery path for expired leases. A stale worker cannot finish after a replacement claim. Test duplicate delivery, crash and recovery, an unrecognized valid JPEG, cropped coverage, and a planogram update after scan creation.
7. Before live client integration, run an API-to-worker smoke on isolated PostgreSQL, Redis and Garage. Capture sanitized request/scan IDs and persisted outcome counts for both canonical fixtures. Pass the authorization, private storage, idempotency and recovery cases before treating the backend path as ready.

## 2. Deliver the Android and web experience

### Shared contract client and sign-in — P1-FE-001

1. Scaffold the Android Expo development build and Next.js/TypeScript/Tailwind manager app. Pin compatible tool and dependency versions and the workspace lockfile. Share the generated wire types, bearer requests, error handling and required headers. Keep server permissions authoritative.
2. Connect Supabase sign-in, sign-out and refresh to the identity routes. Keep sessions in the appropriate platform storage and scope caches and requests to user and store. Clear scoped data on store changes and sign-out. Exercise no memberships, expired session, unavailable API, and store switching.

### Native capture and manager review — P1-FE-002, P1-FE-003

3. Implement the Android path from store and shelf selection through permission, framing, preview, retake, signed upload, processing, results and history. Keep a demo file picker for the exact fixture bytes and a separate native capture path. Handle expiry, interruption, useful upload progress, polling and retry without duplicate scans. Preserve the scan ID and retry key through reauthentication where supported.
4. Render the authorized oriented image with boxes that match its aspect ratio and a text alternative that can be read by a screen reader. Show unknown products, inconclusive coverage, unsupported fixtures and failed scans. Explain the next action. Test boxes at different aspect ratios and verify on an Android emulator development build.
5. Build the web overview, scan/anomaly list and evidence detail, and seeded task assignment. Show the authorized image, detections, quality and frozen planogram. Use actual metrics and store context. On Android show assigned work and start/complete actions. Refetch after a stale update and keep keyboard navigation, labeled controls, and loading, empty and error states. Capture desktop and Android screenshots of representative success and failure states.

## 3. Verify the integrated slice and hand it back

| Check | Evidence for Gate B |
|---|---|
| Contracts and builds | Frozen OpenAPI and type hashes, validated fixtures, lint/type/unit checks, Python and JS lockfiles, web production build and Android development build. |
| Backend and isolation | Disposable migration and seed run, real private PUT/GET, frozen planogram proof, scope/role and version checks, duplicate-request counts, outbox/worker recovery and sanitized logs. |
| Live sign-in and clients | A real development login for each demo role, one browser run against the live test API, and an Android emulator capture and evidence run. Fixtures or test issuers may serve component and automated regression tests. Report real sign-in and device evidence separately. |
| Demo walkthrough | Record exact-file full and cropped outcomes plus fresh-camera capture. In the same test data, show manager assignment, associate progress and a persisted dashboard refresh. Include a safe failure case and the fixture label on both clients. |

Start with the existing commands. Add reproducible commands for migrations, seed, worker integration, web and Android as they land, following the [Gate B command matrix](../planning/04_TEST_GATES_AND_EVIDENCE.md#proposed-repeatable-command-contract). Record exact commands, working directories, tool versions, exit codes and sample/test counts.

~~~powershell
.\scripts\check.ps1
.\scripts\check-db.ps1
uv lock --check
uv run --no-project contracts/fixtures/validate.py
uv run --frozen --package shelfpilot-api --extra dev python scripts/bootstrap-runtime.py --test
Get-FileHash -Algorithm SHA256 -LiteralPath contracts/openapi.yaml,contracts/generated/typescript/schema.d.ts
~~~

- Implement and verify serially in the same session. Checkpoint passing work with a local commit and evidence. If access to Docker, Supabase or Android blocks one check, finish independent implementation and automated checks, record the missing prerequisite, and leave the affected integration unverified. If a frozen interface must change or a cross-store leak, private upload failure or duplicate write is found, resolve or escalate that concrete blocker before relying on it.
- Finish with one integrated handoff in `docs/handoffs/agent-b/`. Map the seven packages to the commits and files, migration and grant evidence, tests, screenshots/recordings, known limits and exact rerun commands. Keep demo credentials, signed URLs and private connection strings out of the handoff. Report hosted CI separately if it has yet to run.
- Submit the integrated result for `P1-RV-002` Gate B review. The reviewer records each verified package and releases Phase 2 after accepting the evidence. No per-package prompt is required for this solo run.
