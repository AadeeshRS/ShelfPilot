# ShelfPilot repository review and remaining implementation plan

**Reviewed 12 December 2026.** The review covers commit `84976be09f02c2857548381bad29786fca66dcc5` on `main` and the local changes present at review time. The product is in Phase 1. Gate A remains blocked and Gates B–D have yet to run.

**Execution update, 12 December 2026.** The liveness repair and PostgreSQL lesson pass on the updated local checkout. The owner approved CR01–CR06 and pinned Garage for local development and CI. OpenAPI v1.1.0 and the generated types pass local validation. Independent reviewer sign-off and the freeze record are pending. The findings below describe the pre-repair checkout. See the [backend handoff](../handoffs/agent-b/2026-12-12-backend-baseline.md) and [current tracker](08_PROGRESS_TRACKER.md).

## Verdict and next move

1. **Restore the backend baseline.** Text embedded in the `/healthz` decorator broke Python parsing. Restore the contracted operation ID and rerun the checks on disk.
2. **Finish the PostgreSQL lesson and prove a real connection.** The local setup files exist. The connection code and its tests are still placeholders.
3. **Approve and freeze the API and permissions.** Resolve D01–D04 and CR01–CR06 before starting dependent product work. The existing OpenAPI hash is the original review baseline.
4. **Deliver one Android-to-web fixture slice.** A store member uploads a private shelf image, the worker persists a labeled result, and a manager reviews the same evidence on web. Demonstrate assignment and progress with a seeded task. Gate B is the first product milestone.
5. **Add model evidence and manager approval in Phase 2, then deploy and measure in Phase 3.** The plan keeps server inference, PostgreSQL, Redis/RQ, and the modular FastAPI app. ML, live model calls, and staging each depend on evidence and inputs listed below.

The controlled-shelf idea is feasible as an evidence and task workflow. The largest product risk is a confident missing-facing alert when the shelf is cropped or the SKU is ambiguous. Make the complete-shelf and inconclusive cases first-class demos, and measure abstention alongside accuracy. The main planning risk is activating both clients, the model, and the agent before one scan works end to end. The Phase 1 slice gives those tracks one working interface to build on. [Project charter](../00_PROJECT_CHARTER.md) · [Delivery plan](../10_DELIVERY_PLAN.md)

## What exists today

| Area | Observed in this worktree | Remaining proof or implementation |
|---|---|---|
| Repository and tooling | Git history exists. Python 3.12.5 and uv 0.12.5 are available. The Python workspace and local backend check scripts exist. The workflow contains Python lint, types, and default pytest checks. | Verify the repaired checkout and the workflow on the reviewed revision. Add contract, integration, TypeScript, and release checks as the corresponding packages land. |
| API | FastAPI factory and public `/healthz` with a syntax error in its decorator. Validated settings, test isolation, and 16 health/settings cases are present. | Restore importability. Implement release-gated readiness, JWT verification, store and object authorization, and the domain API. |
| PostgreSQL | Compose defines a pinned PostgreSQL image, a loopback port, a persistent volume, and a restricted app role. Local credential files are present. Compose configuration parsed. | Implement and run the connection tests. Add Alembic, migration and worker roles, domain constraints, and repeatable seeds after freeze. |
| API contract | OpenAPI 3.1.0, v1.0.0. Static parsing found 22 paths, 23 unique operation IDs, 35 structurally valid component schemas, and 184 resolvable local references. | Resolve the six proposed change requests, validate full OpenAPI conformance, freeze examples and role behavior, and generate the TS client. |
| Mobile and web | Reserved directories and README files. The UX spec defines the journeys, states, and overlay behavior. | Scaffold Expo Android and Next.js after freeze. Build real session, capture, review, and task journeys. Render and check the UI once those surfaces exist. |
| Worker, storage, ML, and agent | PostgreSQL is the only Compose service. Worker, ML, client generation, and fixture directories are reserved. Docs specify designs and targets. | Private object storage and RQ, fixture assets and worker, model/data pipeline, bounded investigation, approval transaction, and empirical evaluation. |
| Release | Runbooks and demo script describe intended operations and evidence. | Staging, backups, recovery, observability, physical Android, and measured demo results. |

The live checkout supersedes historical completion language in [README](../../README.md), [Start here](../../START_HERE.md), the [progress tracker](08_PROGRESS_TRACKER.md), and [Lesson 03](../lessons/03_POSTGRESQL_CONNECTION.md). The separate-copy lesson preview in Lesson 03 is historical evidence. Update the tracker and onboarding at the next verified checkpoint with the actual revision and test output.

### Review findings and evidence

| Priority | Finding | Effect and smallest next action |
|---|---|---|
| P0 | [`main.py` lines 19–20](../../services/api/src/shelfpilot_api/main.py) contain pasted plugin command text within the liveness decorator. The AST cannot parse it. [OpenAPI](../../contracts/openapi.yaml) specifies `getLiveness`. | API imports and both test modules fail. Restore the operation ID and reuse the existing handler and tests. |
| P0 | The three intended-null scan/agent fields reject null, the error details reject `current_version`, and `/readyz` lacks a documented `503`. The finalize success response in OpenAPI is `202` while prose specifies `200` on replay. | Pending, conflict, failure, and retry states cannot be implemented consistently against the baseline. Resolve CR01/02 before generated clients or dependent handlers. [Contract notes](../03_API_CONTRACT.md) · [Decision register](09_DECISIONS_AND_BLOCKERS.md) |
| P0 | `TaskUpdateRequest` offers only status and note. The P0 requirement includes assignment. The planned evidence views, filters, counts, and approval eligibility also exceed or conflict with the current contract. | Approve the smallest changes to existing operations through CR03–06. A client-side workaround cannot grant permissions, recover frozen evidence, or guarantee consistent counts. [PRD](../01_PRD.md) · [Decision register](09_DECISIONS_AND_BLOCKERS.md) |
| P1 | [`database.py`](../../services/api/src/shelfpilot_api/database.py), [`test_database.py`](../../services/api/tests/test_database.py), and [`test_postgres.py`](../../services/api/tests/integration/test_postgres.py) contain lesson docstrings. Default pytest excludes integration. | Local Compose preparation and a green default suite would still leave DB connectivity unproven. Require a non-skipped explicit DB check. |
| P1 | Phase 1 uses exact fixture image hashes. A fresh camera capture produces different bytes. | Use an exact file for the repeatable positive demo and a fresh capture to prove Android capture, private upload, and honest handling of unsupported input. [CV specification](../05_CV_ML_SPEC.md) · [Audit F16](01_FEASIBILITY_AND_SPEC_AUDIT.md) |
| P1 | `0.85` recognition macro F1 appears as both a minimum proposal and a stretch target. | Decide D07 before experiments. Record the held-out split, denominators, metrics and threshold policy so weak recall or high abstention cannot hide behind one precision number. [CV specification](../05_CV_ML_SPEC.md) · [Evaluation plan](../09_TEST_AND_EVALUATION.md) |

| Check performed during this review | Result |
|---|---|
| `scripts/check.ps1` | Stopped before checks because uv could not access its Windows user cache. |
| Ruff lint, Ruff format check, and mypy via the existing `.venv` | All stopped at the syntax error in the on-disk source. |
| Default pytest via `.venv` | Two collection errors, zero tests executed. |
| Diagnostic pytest with only the liveness operation ID corrected in memory | **16 passed** with one pytest plugin rewrite warning from the diagnostic import order. The on-disk source was untouched, so the checkout still fails. |
| PostgreSQL integration test collection | Zero tests collected, pytest exit 5. |
| `docker compose --env-file .env.postgres -f infra/compose.yaml config --quiet` | Exit 0 with local Docker config access warnings. Docker daemon query failed from this session. PostgreSQL runtime is unverified. |
| Contract SHA-256 and static YAML/JSON Schema validation | Hash matches the November baseline. Structural checks passed and the listed schema contradictions reproduced. Full OpenAPI conformance and generated client checks were unrun. |

No app server, database, queue, cloud deployment, or provider job was started during this review. Remote CI, emulator, device, model, and UI checks were unrun. The product source and public contract were left as found.

## Phase 1 — Prove the fixture workflow

### First assignment — restore health, then complete the DB lesson

**Owner:** The product owner continues the existing manual coding workflow. A later explicitly assigned backend implementer can use the same checks. The reviewer checks behavior and evidence.

1. In [`main.py`](../../services/api/src/shelfpilot_api/main.py), restore the liveness decorator to the operation ID `getLiveness`. Preserve public empty HTTP 200, disabled generated docs endpoints, and the existing settings integration. Run the existing health and settings checks before introducing DB changes.
2. Use [Lesson 03](../lessons/03_POSTGRESQL_CONNECTION.md) to extend [`config.py`](../../services/api/src/shelfpilot_api/config.py) and add the connection helpers in [`database.py`](../../services/api/src/shelfpilot_api/database.py). Validate the optional local application DB configuration, keep credentials out of redacted output, and preserve liveness when the database is unconfigured. Follow the lesson's engine/session cleanup and connectivity checks.
3. Update [`conftest.py`](../../services/api/tests/conftest.py), [`test_config.py`](../../services/api/tests/test_config.py), [`test_database.py`](../../services/api/tests/test_database.py), and [`test_postgres.py`](../../services/api/tests/integration/test_postgres.py) as described in the lesson. Prove that unit tests cannot consume the developer's private DB configuration, and exercise the actual DB with the app role. Use the existing setup and integration scripts. If the daemon is unavailable, record that separately and keep prior database files and volume.
4. Review, record the exact revision and command outputs in a dated handoff, and bring `START_HERE.md` and the tracker into line with that evidence. This lesson is part of partially completed P1-BE-001. Readiness, migrations, domain APIs, and Gate A decisions belong to the later assigned work below.

Run from the repository root, after the corresponding change:

~~~powershell
.\scripts\check.ps1
docker version --format '{{.Server.Version}}'
.\scripts\setup-db.ps1
.\scripts\check-db.ps1
~~~

If the uv cache is inaccessible, use the installed environment directly for lint, formatting, types, and pytest. Give pytest a unique writable base directory if the shared Windows temp directory is inaccessible. For the checked-out health/settings suite, the expected baseline is 16 passed after repair. Lesson 03 describes 25 default tests and one explicit integration case as expectations. Record the actual results and any deselection.

<details>
<summary>Commands for the installed Python environment</summary>

~~~powershell
$reviewPython = '.\.venv\Scripts\python.exe'
$reviewTemp = Join-Path (Resolve-Path -LiteralPath .venv) ('review-pytest-' + [guid]::NewGuid().ToString('N'))
$reviewTypeCache = Join-Path (Resolve-Path -LiteralPath .venv) ('review-mypy-' + [guid]::NewGuid().ToString('N'))
& $reviewPython -m ruff check --no-cache --config services/api/pyproject.toml services/api
& $reviewPython -m ruff format --no-cache --check --config services/api/pyproject.toml services/api
& $reviewPython -m mypy --no-incremental --cache-dir $reviewTypeCache --config-file services/api/pyproject.toml services/api/src
& $reviewPython -m pytest --basetemp $reviewTemp -p no:cacheprovider -c services/api/pyproject.toml services/api/tests
~~~

</details>

### Gate A — Freeze the interfaces and shared data (P1-RV-001)

The owner and reviewer record four decisions in the existing register. Drafting and validating candidate schema examples can run alongside the manual environment lesson. Product implementation that depends on those decisions waits for the approved freeze.

| Decision | Candidate for review | Evidence required to close |
|---|---|---|
| D01 / CR01, CR02 | Align pending and failed values, safe error fields/statuses, size limits, and authorized idempotent replay. The existing proposal returns the original successful `202` status and body on finalize replay. | Lifecycle and error examples validate. Authorization is rechecked on replay. Routes and docs agree on readiness and replay. |
| D02 / CR03, CR04, CR05 | Extend existing responses with minimal frozen and oriented evidence, typed safe traces, stock provenance, validated task assignment, bounded list filters, and consistent metric windows. | Validated response fixtures, generated TS types, and owner agreement on the demo assignee interaction. A UUID entered for a seeded member is the current bounded proposal. A named directory needs a scoped contract. |
| D03 / CR06 | Agree on eligible anomaly types, immutable scan evidence, latest stock rules, expiry, replay, duplicate-work scope, and who may act. The current proposal limits actionable restock to confirmed missing facings with sufficient visible evidence and stock, and one executed task per anomaly. | One role and transition matrix matches PRD, data model, security, API and acceptance docs. Record the boundary for insufficient stock and overlapping shelf/SKU work so backend and clients give the same result. |
| D04 | Approve a pinned, reviewed local object-storage build or a maintained compatible alternative via ADR. Preserve the private deployed storage boundary. | Verify the proposed build's source, version/digest, maintenance and licensing at the decision checkpoint. Run create, private access, checksum and expiry smoke against the approved service during bootstrap. |

Publish the approved diff, version, commit, SHA-256, example set, and seed ID design. Run a pinned full OpenAPI 3.1 validator plus positive and negative example validation. Change [OpenAPI](../../contracts/openapi.yaml), dependent specs, and [generated types](../../contracts/generated/typescript/README.md) together. The current SHA-256 is `1bfe3067cc62b8b1d8f08181088f0702e3a720c3582468030a85f457d6d48196`. When the two external CLI lanes are assigned, both acknowledge the approved revision before parallel work, then the actual image and fixture hashes at bootstrap handoff. D10 Git initialization is recorded as executed. [Decisions and proposed wire changes](09_DECISIONS_AND_BLOCKERS.md) · [Ownership and dependency matrix](03_DEPENDENCY_AND_OWNERSHIP_MATRIX.md)

### Build to Gate B

The table gives the order of integrated delivery. It preserves the existing package IDs and dependencies. Use the package file lists in the [master plan](02_MASTER_EXECUTION_PLAN.md) for assignments and finalize generated scaffold filenames during the owning package.

| Order and owner | Work and affected paths | Reviewer acceptance |
|---|---|---|
| 1. B · P1-BE-001 after Gate A | Finish serial bootstrap around the existing uv workspace. Extend `infra/compose.yaml` and test setup for API, worker, Redis and approved private storage. Add readiness, explicit network and startup configuration, locked runtime and CI, and a worker package. In `contracts/fixtures/`, create original complete/cropped JPEGs, the seed manifest, digests and response examples. | Fresh isolated environment runs checks and starts the services. Liveness and readiness have distinct semantics. Fixture digests match approved assets. Shared TypeScript and lockfile custody is recorded before A begins. |
| 2. B · P1-BE-002, P1-BE-003, A · P1-FE-001 | In `services/api/`, implement verified Supabase identity, app-owned membership, object scoping, Alembic revisions and repeatable demo seeds. Deliver typed store, catalog, shelf, planogram and task behavior. In `apps/mobile/`, `apps/web/`, and `contracts/generated/typescript/`, create the strict typed shells, auth and store switching. A can test with frozen examples while B proves live auth. | Fresh migration and idempotent seeds. JWKS rotation/expiry/issuer/audience coverage, same-tenant unauthorized and foreign-tenant denial, inactive membership and own-scan rules. Frozen planogram history and test tasks with role-checked assignment and progress. Clients clear store-scoped data on store changes. |
| 3. B · P1-BE-004, P1-BE-005 | Implement private upload intents, renewal while `CREATED`, finalize validation, sealed processing input, authorized image access, and status/result reads. Commit scan transition and outbox event together. Relay to RQ, fence worker claims so stale workers cannot commit, and write detections, quality, and provenance atomically. Match fixture results using exact checksums. | Real private PUT/GET, bad upload/old URL denial and persisted scan lifecycle. Retried finalize, duplicate queue delivery, and worker crash leave one logical result. A late upload cannot change sealed evidence. Changed planogram leaves historical results intact. |
| 4. A · P1-FE-002, P1-FE-003 | Android development build handles login, shelf selection, camera permission, preview, submit, retry, polling, result and own history/tasks. Next.js handles store-scoped overview, scan evidence, candidate anomaly reads and seeded task assignment/progress. Both use the generated client and render photo and boxes in the same orientation. | Native development build, real API, box overlay and accessible text equivalent. Verify expired session or upload, denied camera, partial photo, no results, processing failure, no tasks, forbidden action and stale task version. Capture Android and 1366px web evidence. |
| 5. Reviewer · P1-RV-002 | Walk the private scan cycle from Android and inspect it on web. Use an exact fixture file for labeled positive evidence, a cropped fixture for the known inconclusive result, and a fresh camera image to prove capture and unsupported-input handling. Show manager assignment and assignee progress on a seeded task. | Gate B requires the same approved contract and generated client across the tested revision. Pass G01/G02, applicable G08/G09, G11/G12 and upload idempotency. G07's approval concurrency belongs to Phase 2. Record actual commands, screenshots and persisted counts. |

The v1.1.0 candidate permits a Phase 1 seeded task with a null proposal ID. Use that work item for the task demo. The historical run and proposal relationship described in the older master plan is unnecessary for this bootstrap. The [fixture design](../../contracts/fixtures/README.md#phase-1-fixture-design-for-review) reuses the existing seed ID proposal.

Phase 1 flow:

```text
Android capture or fixture file -> authorized scan intent -> private upload
  -> server verifies and seals bytes -> PostgreSQL status and outbox
  -> Redis/RQ worker -> persisted fixture evidence -> Android and manager web
```

**UX review.** Prioritize the photo and status. Show the current store and shelf, why the result is inconclusive, and what the associate can do next. Include text and a screen-reader equivalent for boxes and status. Keep loading, empty, retry, and terminal states distinct. Test Android permission denial, interruption and app restart, screen-reader reading order, labeled touch targets, and keyboard focus in web evidence and task views. This review used the UX spec because the clients have no renderable screens. [UX flows](../07_UX_FLOWS.md) · [Phase 1 test gates](04_TEST_GATES_AND_EVIDENCE.md#gate-b--phase-1-functional-fixture-slice)

## Phase 2 — Prove a real image-to-approved-task journey

| Order and owner | Work and affected paths | Reviewer acceptance |
|---|---|---|
| 1. A · P2-CV-001 | With D05/D07 settled, capture owner-cleared shelf and reference images of 10–20 controlled SKUs. In `ml/data/`, record rights, checksum, label, session, setup and split. Annotate observed zones and include unknown packages, cropped shelves, glare and lookalikes. Freeze grouped splits before augmentation. | Validate rights and annotation integrity. Hold out entire sessions/setups with all planned class and negative coverage. Freeze reported metrics, denominators and the significance of threshold failures before training. |
| 2. A · P2-CV-002 and B · P2-BE-001 | Build a compact detector and one recognition baseline in `ml/`, calibrate confidence/unknown on validation, and register the artifact with weights and gallery hashes. B implements deterministic projection, slot matching, facing counts, uncertainty, and manager anomaly decisions against golden inputs. Freeze the model adapter before joining lanes. | Assess localization and SKU recognition independently. Cropped, poorly aligned and ambiguous zones abstain. Counting matches visible facings. Phase 2 holds planogram history fixed. Record failure cases before expanding the model or gallery. |
| 3. B · P2-BE-002, P2-BE-003 | In API and worker modules, add the confirmed-only LangGraph run with persisted checkpoints, typed read-only tools, strict output and provenance. Start from the specified limits of six tool calls, two model turns, and 30 seconds per run. Enforce the approved spend cap. D06 must be approved for real model calls. Keep the API approval transaction separate. At approval, authorize the actor, recheck version/expiry/evidence/latest stock/planogram and assignment, then commit one task and audit event with the proposal decision. | Run the 30-case grounding, abstention and policy suite plus real-provider evaluation. Prove replay and concurrent approval on PostgreSQL including different keys/proposals, overlapping work, lost response after commit, and changed stock or planogram. Require zero inventory changes and zero write privileges for model tools. |
| 4. B · P2-BE-004, then A · P2-FE-001 | Wire and verify the registered model in the worker. Persist `server_model` provenance, version and quality reasons. Return the frontend owner to web/mobile work after the model handoff. Integrate evidence review, confirmation, run polling, approval/rejection, expiry, task completion, and source-labeled metrics. | Show actual measurements, versioned evidence, and worker failure on missing/incompatible model. Manager can inspect stock age/source, evidence and approved facing quantity. Stale stock, unsupported issues and provider failure show a safe outcome. Associate task completion leaves stock and anomaly verification separate. |
| 5. Reviewer · P2-RV-001 | Run Gate C on a common revision with real model and authorized provider. Save metrics, confusion matrix, false alerts per scan, abstention and coverage, latency, cost, examples of failures, screenshots and concurrency results. | Pass applicable G01–G12, Android and web journey, and the preregistered quality targets. Candidate targets are macro F1 ≥ 0.85 and high-confidence alert precision ≥ 0.90, subject to D07. Fixture model and fixture provider outputs count as regression evidence only. |

The critical dependency is lawful, representative data. If the first authorized capture batch cannot support a meaningful held-out set, narrow the supported scene with owner review and record the limitation before collection or experimentation continues. A classifier or retrieval baseline is preferable to multiple competing models until evaluation shows a specific failure to address. The agent can explain grounded facts, while eligibility, quantity bounds and approval remain deterministic. [CV specification](../05_CV_ML_SPEC.md) · [Agent workflow](../06_AGENT_WORKFLOW.md) · [Model and UI handoffs](07_PHASE2_HANDOFFS.md) · [Gate C](04_TEST_GATES_AND_EVIDENCE.md#gate-c--phase-2-actual-image-to-reviewed-task)

## Phase 3 — Prove repeatable deployment and operational recovery

| Order and owner | Work and affected paths | Reviewer acceptance |
|---|---|---|
| 1. B · P3-BE-001 | Approve D08 budget and staging topology. Add repeatable staging deploy and migration jobs under `infra/` and CI. Use private S3, HTTPS, isolated secrets, pinned release/model versions, and tested rollback. | Staging smoke of auth, scan, model and approval on the exact revision. Prove test-only auth is unavailable in staging. Capture deploy/redeploy and restore instructions. |
| 2. B · P3-BE-002 | Add correlated metrics/logs, quota and cost checks, queue recovery, backup/restore, retention cleanup, and labeled read-only provider-outage fallback. Test environment boundaries and operator actions. | Run failure drills for worker, storage, DB and provider. Restore a disposable copy, reconcile a backlog, and verify retention and private objects. Review logs for secrets and signed URLs. |
| 3. A · P3-FE-001; reviewer · P3-RV-001, P3-RV-002 | Validate physical Android capture and accessibility under D09, web keyboard/focus, and failure states. Measure reads and scan time with a named workload, hardware, version and sample count. Assemble the evidence and release checklist under `docs/evidence/phase3/`. | Gate D requires real-device and staging evidence, reproducible measurements, security/privacy review, recovery drills and consented demo media. Targets are p95 < 400 ms ordinary reads and p95 < 20 s scan compute after upload, measured separately from upload. Report actual values and sample counts. |

Defer on-device ONNX, durable offline capture, broader admin/imports and advanced analytics per the [backlog](../16_PRODUCT_BACKLOG.md). The first release needs a reliable controlled demo and an honest failure case. [Operations](../11_INFRA_OPERATIONS.md) · [Portfolio demo](../17_PORTFOLIO_DEMO.md) · [Gate D](04_TEST_GATES_AND_EVIDENCE.md#gate-d--phase-3-release-readiness)

## Inputs, handoffs and stop conditions

- **Owner inputs by checkpoint.** D01–D04 for Gate A. A development Supabase project with the agreed signing keys and an Android SDK/emulator for live Gate B. D05 data and rights, D07 evaluation protocol and compute availability for model work. D06 provider, privacy and caps before paid calls. D08 staging access, retention and cost limits before provisioning, and D09 physical Android at release. No additional provider, storage, or hosting selection was assumed. [Decision register](09_DECISIONS_AND_BLOCKERS.md)
- **One vertical slice at a time.** Keep the present manual backend workflow until the owner assigns implementation lanes. The first handoff is health and settings repair, then the DB lesson. For an assigned package, record exact files, revision, assumptions, contract/schema revision or impact, commands and results, screenshots when applicable, and unresolved limits. Capture exact failing outcomes and keep the reviewer acceptance separate from the implementer's report. [Master plan](02_MASTER_EXECUTION_PLAN.md) · [Handoff protocol](08_PROGRESS_TRACKER.md)
- **Stop release on failed critical evidence.** Cross-store disclosure, public photos or credentials, unauthorized or duplicate tasks, LLM writes, missing required rights, silent inference failure, data loss, or unsupported claims block verification. Preserve the affected test and revision. Reopen the owning package and rerun the affected gate on the repaired revision. [Acceptance matrix](../13_ACCEPTANCE_MATRIX.md)
- **Re-estimate from evidence.** The November audit's allowance was 80–140 focused hours for Phase 1, 140–240 for Phase 2, and 60–100 for Phase 3, plus access waits. It assumed two CLI sessions and predates the current manual worktree. Use it as a scale reference. Reforecast after the first integrated fixture and again after the rights-cleared data pilot. [Prior feasibility estimate](01_FEASIBILITY_AND_SPEC_AUDIT.md#scope-effort-and-cost-assessment)

**Review deliverable:** this Markdown plan. The existing master plan supplies detailed package files and test aliases. This review adds the current evidence, priorities, and decisions needed to resume. Gate release and product implementation approval remain with the owner and reviewer.
