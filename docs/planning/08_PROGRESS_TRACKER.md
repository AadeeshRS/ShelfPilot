# Canonical progress tracker and handoff protocol

Initialized 2026-11-04 by the independent planner. **As of 2026-12-14, the local bootstrap passed I1.** This register records executor evidence and reviewer acceptance. Cross-lane interfaces and phase gates require independent verification and explicit release.

## Freeze and release status

- CURRENT_PHASE: 1. Gate A and I1 passed. **Phase 1 implementation is submitted for Gate B at `d5e0d62`.** Refine the current UI and collect the final local walkthrough. Gates B–D remain pending. [Phase 1 polish and demo prompt](../executor-prompts/PHASE-1-polish-and-demo.md)
- Frozen OpenAPI 1.1.0 revision: `407b79c7d4a644843967b14e9c35ff1ef3403e50`. Contract SHA-256: `d2e64d5386448fb098c406602ad4d149a80c4232c5f0ec3f489e00100a92b255`. Generated type SHA-256: `3a528c065dcca72ab043561c41ba1e6c905d43859e0b5851408dc413d2511c3c`.
- D01–D04 are owner-approved. D04 reviewer disposition accepts the tested pinned Linux amd64 Garage build for isolated local development and ephemeral CI. D10 Git initialization is complete. [Storage disposition](../15_ADR.md#d04-amendment-for-review-2026-12-12)
- The owner retains implementation and the reviewer signs off on evidence. Separate worktrees and the frontend lane remain inactive. Both canonical JPEGs and their manifest expectations passed independent review.
- On `680bdb3`, Ruff lint and format, mypy, 36 default tests, one real PostgreSQL role test and frozen contract checks passed in the reviewer session. The executor supplied a passing isolated Docker smoke for the rebuilt API. Docker Engine access was denied in the reviewer session. GitHub-hosted CI is pending. [I1 fix handoff](../handoffs/agent-b/P1-BE-001-I1-2026-12-14.md)

### Gate A release record — 2026-12-12 UTC

- **Reviewer:** Codex in reviewer role, separate from implementation. **Disposition, 09:00 UTC:** VERIFIED, release P1-BE-001 only for serial execution. Freeze applies to the committed contract and generated types at the revision above. The original v1.0.0 baseline is `84976be` with SHA-256 `1bfe3067cc62b8b1d8f08181088f0702e3a720c3582468030a85f457d6d48196`.
- **Independent checks:** Redocly CLI 2.88.0 lint, openapi-typescript 7.10.1 drift check, TypeScript 5.9.3 strict compile, 36 JSON Schema cases and four operation/header assertions passed. Compared the candidate to the November baseline and verified 22 paths and 23 unchanged HTTP method/path/operation ID combinations, 43 structurally valid component schemas, 277 resolvable references, bearer auth on every business route, and the prescribed retry and version headers. Both local artifacts matched the committed bytes. [Reproduction commands](../handoffs/agent-b/2026-12-12-contract-candidate.md#reproduction)
- **Policy interpretation:** Use the [API role table](../03_API_CONTRACT.md#public-endpoint-catalog) for manager/admin permissions, including wherever a route summary abbreviates the role to “manager.” Reauthorize retries, replay the original success and keep writes and approval checks in the backend. Phase 1 uses a seeded task with null proposal/anomaly links. Adopt the [canonical seed identifiers](02_MASTER_EXECUTION_PLAN.md#proposed-canonical-seedfixture-inputs) and [fixture responses](../../contracts/fixtures/README.md#phase-1-fixture-design-for-review).
- **Solo acknowledgement and fixture evidence:** Accepted the implementer's submitted preflight for this single-person release. It identifies both hashes, the Phase 1 scope, the intended fixture outcomes and the pending runtime work. Both original-label sketches were visually inspected. The 640 × 480 full image shows two of four expected facings in Slot A and three of three in Slot B. The 492 × 480 crop removes part of Slot A and the adjacent frame edge. The local executor handoff is `.venv/shelfpilot-fixture-sketches/executor-preflight.md`. The committed manifest, JPEGs, coordinates and hashes will be reviewed at I1. A future parallel split requires the documented acknowledgements from both lanes.
- **Release boundary:** Implementer can produce the canonical JPEG fixtures and build readiness, Redis/RQ, approved private storage and the isolated runtime/CI bootstrap. Docker Engine access denied here affects runtime verification. A real startup and private-storage proof in the implementer's environment are required for I1. Identity, domain API, UI and later work retain their package dependencies.

### I1 bootstrap review — 2026-12-12 UTC

- **Revision and disposition:** Reviewed `1c90d3eb03c4cd34ef628e0d94ceb7e0f66a0eec`. Changes requested. P1-BE-001 remains in progress. Identity and client packages retain their bootstrap dependency.
- **Evidence accepted:** Visually checked both JPEGs and revalidated their bytes, dimensions and expected results. Confirmed one open missing-facing candidate on the full image and zero anomalies on the inconclusive crop. Both frozen contract hashes match Gate A. Independently passed the lock check, 36 contract examples, four operation/header checks, generated-type drift, strict TypeScript, 33 default backend tests, the real PostgreSQL role test and both Compose configuration parses. The executor's [handoff](../handoffs/agent-b/P1-BE-001-2026-12-12.md#reproduction-and-results) records the running stack, an RQ job, planned dependency outages and private storage checks. Engine access was denied in the reviewer session. GitHub-hosted CI has yet to run.
- **Required fix:** [Settings](../../services/api/src/shelfpilot_api/config.py) accepts a Redis URL with a recognized query option whose value Redis cannot parse. With PostgreSQL healthy, settings accepts synthetic `redis://localhost:1/0?db=invalid` or `redis://localhost:1/0?socket_timeout=invalid`. The [readiness probe](../../services/api/src/shelfpilot_api/readiness.py) then lets Redis client initialization raise a `ValueError`, producing a plain-text HTTP 500 outside the frozen readiness error schema. The reviewer reproduced this with the real Redis client parser and a stubbed successful PostgreSQL probe. A valid URL for an unavailable Redis endpoint returned the expected JSON 503 in the same check.
- **Recheck:** Reject unusable Redis URL options during settings load with sanitized validation, or handle the specific client configuration error as a typed readiness failure. Add regression coverage for an invalid numeric option. Keep the empty liveness response and the typed 503 for an ordinary dependency outage. Rerun backend, contract and isolated Docker checks on the fix revision and attach the result to the I1 handoff.

### I1 acceptance and release — 2026-12-14 UTC

- **Reviewer disposition, 07:00 UTC:** VERIFIED at `680bdb38a954ec4420f6d8f3369ba97008858879`. The fix reuses Redis's async URL parser at settings load. Regression coverage includes both reported options, an invalid scheme and a valid authenticated URL with numeric options.
- **Independent verification:** Both invalid options now fail in fresh API processes with the sanitized settings error and no password or full URL in the output. Ruff, mypy, 36 default tests, one restricted-role PostgreSQL integration test, the lock check, 36 contract examples, four operation/header assertions, both fixture checks, OpenAPI lint, generated type drift and strict TypeScript all passed. Both frozen hashes matched and the manifest/fixture bytes were unchanged since review.
- **Runtime evidence:** Accepted the [executor's isolated smoke results](../handoffs/agent-b/P1-BE-001-I1-2026-12-14.md#reproduction-and-results) on the rebuilt fix revision. They cover real RQ execution, private signed storage, log redaction and recovery after separate Redis/PostgreSQL outages. The reviewer could not connect to Docker Engine from this session. GitHub-hosted CI remains pending.
- **Release boundary:** The solo implementer can start [P1-BE-002](../executor-prompts/P1-BE-002-identity-and-store-membership.md). Create the identity migration and scoped store reads. Domain data, scan processing and client work follow their package dependencies. The sole implementer retains ownership of the frozen client types and fixtures through this handoff.

### Phase 1 solo execution

The owner requested one implementation assignment for the full fixture demo. The [integrated executor prompt](../executor-prompts/PHASE-1-end-to-end-fixture-demo.md) covers P1-BE-002 through P1-BE-005 and P1-FE-001 through P1-FE-003. Work through dependencies serially in the same session. Checkpoint passing work and continue when the shared interface is stable. The reviewer retains Gate B acceptance and Phase 2 release. The A/B rows below retain package ownership labels from the original plan. The solo implementer handles both scopes for this run.

### Gate B handoff review — 16 December 2026

The [executor handoff](../handoffs/agent-b/P1-RV-002-Gate-B-2026-12-14.md) documents the implemented packages and local walkthrough. The reviewer confirmed the frozen hashes, fixture validator, and 39 backend tests. The local PostgreSQL role check could not connect. Docker Engine and ADB access prevented a fresh end-to-end run in this session. The prior image evidence covers both exact JPEGs through Expo Go, and native camera, scan history and task progression through the development build. The remaining demo check runs all three scan inputs in the custom build, with permission denial and an interrupted upload retry. Capture the revised web and Android walkthrough and bring it back for independent acceptance. [Executor prompt](../executor-prompts/PHASE-1-polish-and-demo.md)

## State semantics

NOT_STARTED = no implementation; IN_PROGRESS = owned active work; BLOCKED = named prerequisite/input prevents a required step; DONE = executor reports completed scope with actual required test evidence; VERIFIED = independent reviewer accepted behavior/evidence. DONE is not a released phase gate. FAIL/PASS/NOT RUN describe test/gate results, not task states. Reopen a previously VERIFIED task as IN_PROGRESS/BLOCKED when new defects invalidate proof, preserving prior evidence/history.

## Work-package status register

Dependencies are canonical in 03 and mirrored here. Every row must eventually include an actual commit and evidence, not a planned output. Hyphens mean no commit/evidence exists, not a pass.

| Task ID | Owner | State | Dependencies | Test/evidence | Commit hash | Next step |
|---|---|---|---|---|---|---|
| P1-RV-001 | REVIEWER | VERIFIED | - | [Gate A release record](#gate-a-release-record--2026-12-12-utc), committed contract and independent checks | `407b79c` | Serial bootstrap released to the solo implementer |
| P1-BE-001 | Solo implementer | VERIFIED | P1-RV-001 | [I1 acceptance](#i1-acceptance-and-release--2026-12-14-utc) | `680bdb3` | Identity package released |
| P1-FE-001 | A | DONE | P1-BE-001 | Typed client and local sign-in proof submitted. Lint, types and unit tests rechecked. | `50e8b40` | Review together with the integrated demo. |
| P1-BE-002 | B | DONE | P1-BE-001 | JWT verification and store membership evidence submitted. Backend tests rechecked. | `7beb4e7` | Review isolated identity evidence. |
| P1-BE-003 | B | DONE | P1-BE-002 | Seed, authorization and optimistic task transition evidence submitted. | `9aa3c52`, `6b5d5b8` | Review stored results on final demo revision. |
| P1-BE-004 | B | DONE | P1-BE-003 | Real private upload, outbox and retry evidence submitted. | `6b5d5b8` | Rerun integration on final demo revision. |
| P1-BE-005 | B | DONE | P1-BE-004 | RQ fixture results and recovery evidence submitted. Canonical bytes rechecked. | `6b5d5b8` | Review evidence from the refreshed client walkthrough. |
| P1-FE-002 | A | IN_PROGRESS | P1-FE-001, P1-BE-005 | Android walkthrough submitted. Custom build capture and task progression shown. | `50e8b40` | Polish and record all scan inputs and recovery checks in the custom build. |
| P1-FE-003 | A | IN_PROGRESS | P1-FE-001, P1-BE-005 | Live Playwright walkthrough and persisted assignment evidence submitted. | `50e8b40` | Polish and rerun web review and assignment in the integrated walkthrough. |
| P1-RV-002 | REVIEWER | IN_PROGRESS | P1-FE-002, P1-FE-003, P1-BE-005 | [First handoff](../handoffs/agent-b/P1-RV-002-Gate-B-2026-12-14.md) reviewed for outstanding evidence. | `d5e0d62` | Review the refreshed local demo and decide Gate B. |
| P2-CV-001 | A | NOT_STARTED | P1-RV-002 | NOT RUN; no application artifacts | - | After dependencies/release, follow exact package in 02 and tests in 04 |
| P2-CV-002 | A | NOT_STARTED | P2-CV-001 | NOT RUN; no application artifacts | - | After dependencies/release, follow exact package in 02 and tests in 04 |
| P2-BE-001 | B | NOT_STARTED | P1-RV-002 | NOT RUN; no application artifacts | - | After dependencies/release, follow exact package in 02 and tests in 04 |
| P2-BE-002 | B | NOT_STARTED | P2-BE-001 | NOT RUN; no application artifacts | - | After dependencies/release, follow exact package in 02 and tests in 04 |
| P2-BE-003 | B | NOT_STARTED | P2-BE-002 | NOT RUN; no application artifacts | - | After dependencies/release, follow exact package in 02 and tests in 04 |
| P2-BE-004 | B | NOT_STARTED | P2-CV-002, P2-BE-001, P2-BE-003 | NOT RUN; no application artifacts | - | After dependencies/release, follow exact package in 02 and tests in 04 |
| P2-FE-001 | A | NOT_STARTED | P2-CV-002, P2-BE-003, P2-BE-004 | NOT RUN; no application artifacts | - | After dependencies/release, follow exact package in 02 and tests in 04 |
| P2-RV-001 | REVIEWER | NOT_STARTED | P2-BE-004, P2-FE-001 | NOT RUN; no application artifacts | - | After dependencies/release, follow exact package in 02 and tests in 04 |
| P3-BE-001 | B | NOT_STARTED | P2-RV-001 | NOT RUN; no application artifacts | - | After dependencies/release, follow exact package in 02 and tests in 04 |
| P3-BE-002 | B | NOT_STARTED | P3-BE-001 | NOT RUN; no application artifacts | - | After dependencies/release, follow exact package in 02 and tests in 04 |
| P3-FE-001 | A | NOT_STARTED | P2-RV-001, P3-BE-002 | NOT RUN; no application artifacts | - | After dependencies/release, follow exact package in 02 and tests in 04 |
| P3-RV-001 | REVIEWER | NOT_STARTED | P3-BE-002, P3-FE-001 | NOT RUN; no application artifacts | - | After dependencies/release, follow exact package in 02 and tests in 04 |
| P3-RV-002 | REVIEWER | NOT_STARTED | P3-RV-001 | NOT RUN; no application artifacts | - | After dependencies/release, follow exact package in 02 and tests in 04 |

## Integration, acknowledgement and decision log

| Checkpoint | Required proof | Current state |
|---|---|---|
| I0 / Gate A | Decision approvals, frozen OpenAPI and hashes, reviewed seed/example design, and acknowledgement for the active workflow | PASS. Solo serial bootstrap released. |
| I1 bootstrap | Pinned tools/runtime/CI, actual fixture hashes and reviewed bootstrap commit | PASS on `680bdb3`. P1-BE-002 released for serial execution. |
| I2 reads | Protected store/catalog/task endpoints and identity proof | Executor submitted protected reads with the loopback issuer. Hosted auth was outside the local demo scope. |
| I3 / Gate B | Private sealed PUT/outbox/fixture worker/native + web/task integrated evidence | Evidence submitted. Updated UI, full custom-build walkthrough and reviewer decision remain. |
| I4 Phase 2 lease | Gate B; rights/targets; internal model protocol hash; A ML/B worker custody | NOT RUN |
| I5 model join | Data/model/license/eval bundle; B clean worker smoke; A returns to clients | NOT RUN |
| I6 / Gate C | Actual provider/model/manager decision, no duplicate/stock mutation and measured eval | NOT RUN |
| I7 / Gate D | Staging/recovery/security/device/accessibility/performance/claims accepted | NOT RUN |

Record each future release: UTC time, reviewer/owner, task IDs, exact contract/commit/hash, accepted test output, remaining limits and authorized next tasks/phase. A missing decision is never accepted by timeout. Canonical decisions are in 09.

## Mandatory implementation handoff

Proposed paths: docs/handoffs/agent-a/TASK_ID-UTC.md and agent-b equivalent. Each handoff is immutable/append-only; corrections reference the prior record. Link actual evidence under owned evidence paths or approved private artifact store. Avoid secret URLs/tokens/photo bytes.

~~~text
TASK ID / CURRENT_PHASE / OWNER:
STATE: IN_PROGRESS | BLOCKED | DONE
UTC date; worktree/branch; parent/base and checkpoint commit:
SUMMARY: behavior delivered and why
FILES CHANGED: exact paths, including shared custody approval
ASSUMPTIONS / DECISIONS: IDs; reversible defaults; unresolved blockers
PUBLIC CONTRACT: none | approved CR + version/hash + regenerated client hash
SCHEMA / MIGRATIONS: revision, constraints/grants, seed changes; commands/results
INTERFACES / FIXTURES: versions/IDs/hash; model/gallery/split/prompt provenance
TESTS ACTUALLY RUN:
  command; cwd/environment/tool versions; exit; observed counts/results
TESTS NOT RUN / FAILURES: exact reason and impact; never silently omitted
SECURITY / AUTHORIZATION: roles, UUID substitutions, storage/grants/negative checks
EVIDENCE: logs/JSON/XML/screens/recording/model report; actual artifact references
LIMITATIONS / KNOWN ISSUES / TRUE BLOCKERS:
FAILURE RECOVERY / ROLLBACK / SAFE RETRY:
EXACT REPRODUCTION COMMANDS:
NEXT TASK / DEPENDENCIES / SHARED PATH OR ML LEASE:
REVIEWER: accepted/rejected, UTC, VERIFIED state and release scope
~~~

## Checkpoint and continuation rules

Commit after a coherent passing vertical slice. If interrupted, preserve owned WIP with task/failed-test/next-step evidence; never reset/delete another lane's files. Same-owner task continuation needs actual tests, stable interfaces and current-phase authorization, not a new broad prompt. Cross-lane reviewer checkpoints are I1/I2/I3/I4/I5/I6/I7, with fixes assigned to the owning CLI. A context-window restart reads this register AND the latest own-lane handoff per 10; it does not replay completed implementation.

## Planning-only completion record

The November planning run produced 11 Markdown deliverables and left the original source specifications and OpenAPI unchanged. Its static checks are historical. The release section above records the current checkpoint.


## Manual setup handoff (2026-11-04)

The latest user explicitly requested repository initialization, necessary folders and setup files, while retaining manual authorship of application code. That request supersedes the earlier planning-only/mechanical-setup restriction for this narrow setup task. See ../../START_HERE.md and ../handoffs/agent-b/setup-baseline.md. The full P1-BE-001 package and all phase gates remain incomplete; setup checks are not application acceptance.


## Health review and next lesson (2026-11-05)

The four health tests and full local check script pass. A new pydantic-settings dependency, typed-configuration lesson, placeholder files and real-test CI configuration were prepared as mechanical setup; the user retains application/test authorship. No Gate A decision was approved and no business route added. Changes remain local and the user code is not automatically committed/pushed.
