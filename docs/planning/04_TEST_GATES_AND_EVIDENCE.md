# Test gates, traceability and proof

## Honest test status

All application tests/commands in this document are **PROPOSED / NOT RUN**. No application exists. Only the read-only specification checks in 01 were executed during planning. Gate A is BLOCKED; B/C/D are NOT RUN. A planned test, screenshot placeholder or generated example cannot pass a gate.

Existing source acceptance authority: docs/13_ACCEPTANCE_MATRIX.md, with golden scenarios G01-G12 in docs/09_TEST_AND_EVALUATION.md. This document adds concrete task/test mapping; contract changes remain pending in 09.

## Test pyramid and execution rhythm

1. Each coherent change: schema/static check, affected unit tests, affected authorization/error cases and lint/types. Test business transitions/negative behavior, not implementation-shaped mocks.
2. Each backend slice: real PostgreSQL constraints/migrations, private storage and queue/outbox integration in isolated Compose. SQLite/in-memory RQ cannot prove concurrency, storage or DB safety.
3. Each client slice: typed contract fixtures, component/geometry/accessibility states; then live API smoke once available.
4. Each model change: manifest/leakage checks, unit geometry/unknown cases, validation calibration, held-out evaluation only under preregistered protocol.
5. Each agent change: 30-case deterministic adversarial/grounding suite and durable replay tests. Offline provider fixtures are labelled tests, never proof a real LLM ran.
6. Integration checkpoint/phase gate: merged revision, real upload/evidence/model/provider as applicable, authorization/concurrency regressions and native/browser journey.
7. Phase 3: staged fault/security/restore/load and physical Android accessibility proof, with unchanged release candidate.

Each executor fixes owned defects and repeats affected checks before continuing. No need for permission between unblocked in-scope tasks. Missing credentials/artifact/hardware makes that check NOT RUN, never PASS; continue independent work. Meaningful security/duplicate-action failure blocks integration even if most tests pass.

## Proposed repeatable command contract

B implements infra/compose.test.yaml and scripts/validate_contract.py in bootstrap; tests use isolated services/data/credentials, APP_ENV=test and fixed clock. Do not run against staging/production DB by accident. A implements the exact workspace scripts/names below. Names can be changed only by recording tested replacements in docs/18 and both lane handoffs. Capture tool versions, current directory, command, environment, start/end UTC, exit code and sanitized output.

PowerShell setup after scaffolding, from the repository root:

~~~powershell
Copy-Item -LiteralPath .env.example -Destination .env.test
# Fill private test-only values; never commit .env.test.
docker compose --project-name shelfpilot-test --env-file .env.test -f infra/compose.yaml -f infra/compose.test.yaml up -d postgres redis minio
function CAPI {
    param([Parameter(ValueFromRemainingArguments=$true)][string[]]$TestArgs)
    docker compose --project-name shelfpilot-test --env-file .env.test -f infra/compose.yaml -f infra/compose.test.yaml run --rm api @TestArgs
    if ($LASTEXITCODE -ne 0) { throw "CAPI failed with exit $LASTEXITCODE" }
}
function CWORKER {
    param([Parameter(ValueFromRemainingArguments=$true)][string[]]$TestArgs)
    docker compose --project-name shelfpilot-test --env-file .env.test -f infra/compose.yaml -f infra/compose.test.yaml run --rm worker @TestArgs
    if ($LASTEXITCODE -ne 0) { throw "CWORKER failed with exit $LASTEXITCODE" }
}
~~~

The service name minio is the retained proposal, pending D04. If D04 approves a different local service, the contract-only/setup revision must replace the command and custody references consistently before execution. Compose API/worker working directory is /workspace, packages installed editable/locked and /evidence is a persistent test artifact mount. Never publish .env.test or complete signed URL in reports. Do not overwrite an existing .env.test when resuming.

| Alias | Exact proposed commands, one per line unless stated | Output / owner |
|---|---|---|
| C-CONTRACT | CAPI python scripts/validate_contract.py --spec contracts/openapi.yaml --examples contracts/fixtures | Full OpenAPI 3.1 validator, local refs, operation/parameter uniqueness, schema-positive/negative examples; B |
| C-PY | CAPI python -m ruff check services/api services/worker scripts; CAPI python -m mypy services/api/src services/worker/src; CAPI python -m pytest services/api/tests services/worker/tests --junitxml=/evidence/python.xml | Execute as three separate shell commands; B |
| C-DB | CAPI python -m pytest services/api/tests/integration/test_migrations.py services/api/tests/integration/test_seed.py -v | Empty disposable DB -> head, compatible downgrade/re-up on disposable DB, seed twice, privileges/constraints; B |
| C-TS | pnpm install --frozen-lockfile; pnpm lint; pnpm typecheck; pnpm test:unit | Four separate commands, strict types and affected/all workspace tests; A |
| C-GEN | pnpm generate:client; git diff --exit-code -- contracts/generated/typescript | Two commands, generator version and freeze hash logged; A |
| C-APPROVAL | CAPI python -m pytest services/api/tests/integration/test_approval.py services/api/tests/integration/test_approval_concurrency.py services/api/tests/integration/test_approval_policy.py -v | Multi-connection DB tests, task/audit/stock counts; B |
| C-WEB-P1 | pnpm --filter @shelfpilot/web test:e2e -- --project=chromium --grep @phase1 | Playwright against live isolated API; A |
| C-WEB-P2 | pnpm --filter @shelfpilot/web test:e2e -- --project=chromium --grep @phase2 | Real model/provider E2E and offline-labelled regressions separately; A |
| C-WEB-RELEASE | pnpm --filter @shelfpilot/web test:e2e -- --project=chromium | Includes accessibility.spec.ts, live release candidate; A |
| C-ANDROID-BUILD | pnpm --filter @shelfpilot/mobile exec expo run:android | Local native development build; add --device for physical device after its selection; A |
| C-ANDROID-P1 | maestro test apps/mobile/.maestro/phase1.yaml | Installed dev build/emulator with existing test env configuration; A |
| C-ANDROID-P2 | maestro test apps/mobile/.maestro/phase2.yaml | Actual CV/approval server environment; A |
| C-ANDROID-RELEASE | maestro test apps/mobile/.maestro/release.yaml | Physical device plus manual TalkBack checklist; A |
| C-ML-DATA | python -m shelfpilot_ml.data.validate --manifest ml/data/manifests/images.csv --splits ml/data/splits --rights ml/data/manifests/rights.csv | Run in A's pinned Python 3.12 ML environment; A |
| C-ML-TEST | python -m pytest ml/tests -v | Geometry, data, model interface, unknown handling; A |
| C-ML-EVAL | python -m shelfpilot_ml.evaluate --config ml/experiments/release_candidate/config.yaml --split test --output ml/experiments/release_candidate/metrics.json | Immutable data/model config, CPU/GPU identity, per-case results; A |
| C-PIPELINE-EVAL | CWORKER python scripts/evaluate_pipeline.py --manifest ml/data/manifests/images.csv --split test --output /evidence/pipeline.json | Real library + deterministic rules; B |
| C-AGENT-OFFLINE | CWORKER python -m shelfpilot_worker.evaluation.run --cases services/worker/evaluation/agent_cases.json --provider fixture --output /evidence/agent-offline.json | 30 offline cases, fake provider labelled; B |
| C-AGENT-LIVE | CWORKER python -m shelfpilot_worker.evaluation.run --cases services/worker/evaluation/agent_cases.json --provider configured --output /evidence/agent-live.json | Approved provider/budget only; model/prompt/usage recorded; B |
| C-STAGING | pwsh -File infra/staging/deploy.ps1 -Environment staging -Revision APPROVED_COMMIT_SHA | Replace placeholder with approved exact SHA; B; deployment authorized by D08 |
| C-OPS | CAPI python scripts/recovery_drill.py --environment test --output /evidence/recovery.json | Isolated outage/replay/restore drills; B |
| C-SECURITY | CAPI python -m pytest services/api/tests/security services/worker/tests/security -v; pnpm audit --audit-level high | Two commands plus pinned container/Python/license/secret scanners in CI; B/A |
| C-LOAD | CAPI python scripts/load_test.py --environment staging --reads 1000 --scans 100 --concurrency 5 --output /evidence/performance.json | Approved seeded staging/budget only; software/hardware/windows recorded; B supplies script, reviewer assesses |

Semicolons in the table separate independent commands for compact display; run each separately and stop on failure. Tests create fresh isolated schemas/data; do not clean with volume deletion. C-STAGING/C-LOAD are future operational examples, not executed/authorized by this planning run. Routine test credentials are never public SDK constants.

Proposed gate bundles, each command alias expanded and its real output recorded:

- **C-GATE-P1:** C-CONTRACT, C-GEN, C-PY, C-DB, C-TS, C-WEB-P1, C-ANDROID-BUILD, C-ANDROID-P1 plus private-upload/role/fixture manual checks.
- **C-GATE-P2:** C-CONTRACT, C-GEN, C-PY, C-TS, C-ML-DATA, C-ML-TEST, C-ML-EVAL, C-PIPELINE-EVAL, C-AGENT-OFFLINE, C-AGENT-LIVE, C-APPROVAL, C-WEB-P2, C-ANDROID-P2.
- **C-GATE-P3:** current C-GATE-P2 safety/regression subset, C-DB, C-SECURITY, C-OPS, C-LOAD, C-WEB-RELEASE, C-ANDROID-RELEASE and staging/rollback/restore/private-S3 smoke. Broad repeats justified by deployed candidate/environment changes.

## Every PRD P0 mapped to task and acceptance test

All 22 P0 functional requirements were extracted from docs/01_PRD.md. Each row below is an acceptance test ID, with the proposed exact test location/behavior and accountable implementation packages. No P0 requirement is deferred.

| Requirement | Test ID / proposed test and pass criterion | Packages / phase |
|---|---|---|
| FR-001 | T-AUTH-001: API test_jwt.py and both client session.test.ts; verified real issuer, invalid/expired 401 typed error, refresh preserves scan draft/key | P1-BE-002, P1-FE-001 / 1 |
| FR-002 | T-SCOPE-001: test_rbac.py + store switching UI tests; own/same-tenant/foreign/inactive memberships, per-store role changes, no cache leak; authorized second store selectable | P1-BE-002, P1-FE-001 / 1 |
| FR-010 | T-DATA-010: test_catalog.py/test_seed.py; 10-20 products, name/SKU/active/reference photo key, optional barcode, private owned assets | P1-BE-003 / 1 |
| FR-011 | T-DATA-011: test_catalog.py; shelf code/zone and immutable active slots/product/expected counts; scan freezes version | P1-BE-003, P1-BE-004 / 1 |
| FR-012 | T-DATA-012: test_seed.py plus test_approval_policy.py; append-only nonnegative on_hand/reserved/source/time and freshness, photos/tasks never mutate snapshots | P1-BE-003, P2-BE-003 / 1-2 |
| FR-020 | T-MOB-020: mobile scan_flow.test.tsx + Maestro phase1; native permission/capture/preview/retake/store/shelf, denied/background/error states | P1-FE-002 / 1 |
| FR-021 | T-UP-021: test_scan_upload.py/test_storage_security.py + native live upload; real private PUT, no base64/remote URL, size/checksum/TTL/renewal/overwrite protection | P1-BE-004, P1-FE-002 / 1 |
| FR-022 | T-SCAN-022: test_scan_job.py/test_recovery.py and scan flow; full lifecycle/failure, bounded lease retry, no duplicate rows, FAILED terminal/new scan retry | P1-BE-005, P1-FE-002 / 1 |
| FR-023 | T-UI-023: overlay_geometry.test.tsx/web phase1; correct orientation/aspect/SKU bands/model/frozen slots/uncertain reason and fixture label | P1-BE-005, P1-FE-002, P1-FE-003 / 1 |
| FR-030 | T-FIX-030: test_fixture.py; exact approved hash/golden repeated, G01 missing gap=2, G02 inconclusive, unknown image no invented detection | P1-BE-005 / 1 |
| FR-031 | T-CV-031: ml/test_inference_contract.py/test_unknown.py and held-out report; genuine detector + 10-20 SKU recognizer and explicit unknown, weight/data/split hashes | P2-CV-001, P2-CV-002 / 2 |
| FR-032 | T-RULE-032: test_discrepancies.py + pipeline eval; known matched counts/misplacement/unknown, cropped/ambiguous not HIGH missing, all manual goldens pass | P2-BE-001, P2-BE-004 / 2 |
| FR-033 | T-EVID-033: test_model_pipeline.py/test_inference_protocol.py; immutable scan/image/detection/slot/count/confidence/model/rule provenance and scoped refs | P2-BE-001, P2-BE-004 / 2 |
| FR-034 | T-REV-034: test_anomaly_review.py and web phase2; manager-only legal lifecycle/version/reasons, task DONE does not resolve | P2-BE-001, P2-FE-001 / 2 |
| FR-040 | T-AG-040: test_agent_tools.py/test_agent_graph.py; manager confirmed-only start, key replay, one active run, wrong state/store denied | P2-BE-002 / 2 |
| FR-041 | T-AG-041: graph/tool tests + 30 scenarios; bounded fixed LangGraph, read-only scope, grounded strict proposal/abstention, no tool mutation | P2-BE-002 / 2 |
| FR-042 | T-APP-042: test_approval.py/test_approval_policy.py; pending status/expiry/If-Match/role/current evidence/freshness checks, reject creates no task | P2-BE-003 / 2 |
| FR-043 | T-APP-043: test_approval_concurrency.py; same/different keys, distinct proposals/runs, lost-response/replayed version and TTL; one task/decision, zero stock/vendor writes | P2-BE-003 / 2 |
| FR-044 | T-AUD-044: test_agent_graph.py/test_approval.py; durable resumed checkpoint, real provider/model/prompt/input/tool provenance, sanitized immutable audit and public summaries | P2-BE-002, P2-BE-003 / 2 |
| FR-050 | T-TASK-050: test_tasks.py/mobile task_flow.test.tsx/web phase1; assigned-only reads, real manager assignment, OPEN->IN_PROGRESS->DONE, manager cancellation/version conflicts | P1-BE-003, P1-FE-003 / 1 |
| FR-051 | T-DASH-051: web phase2.spec.ts; persisted filtered scans/date/status/anomalies, approval queue, task board and evidence detail | P2-FE-001 / 2 |
| FR-052 | T-DASH-052: test_metrics.py/web phase2.spec.ts; persisted store-local daily scan/error counts, open anomalies, pending approvals and all task-state counts, replay no inflation | P1-BE-003, P2-FE-001 / 2 |

CR01-CR06 block some tests from having a normative expected payload today. They remain fully covered in the plan, with implementation conditional on explicit contract approval; coverage is not proof of implementation.

## Nonfunctional and lower-priority disposition

| Requirements | Work packages and acceptance proof |
|---|---|
| NFR-001 / NFR-008 | P1-BE-002/004/005, P2-BE-002/003, P3-BE-001/002: signature/object scope, private bytes, grants, no image forwarding, no secrets, retention, threat suite |
| NFR-002 / NFR-004 | P1-BE-003/004/005, P2-BE-003, P3-BE-002: constraints/migrations, outbox/fencing, approval rollback, bounded retries, retention and restore |
| NFR-003 | P3-RV-001: C-LOAD with sample count/hardware; ordinary reads p95 <400ms, compute after finalize p95 <20s targets, upload/LLM separated |
| NFR-005 | P1-FE-001/002/003, P2-FE-001, P3-FE-001: keyboard, contrast/status text/44dp targets/TalkBack and overlay text, automated plus manual |
| NFR-006 | P1-BE-001/004/005, P2-BE-002/003, P3-BE-002: request/scan/run/proposal/task trace, retries/errors/cost measured; no leaked URL/token |
| NFR-007 | P1-BE-001/P1-FE-001, P2-CV-001/002/P2-BE-004, P3-RV-001: locks, manifests, grouped split hashes, reproducible reports and claim evidence |
| FR-013/024 | Phase 2 P2-CV-002/P2-BE-001/002/P2-FE-001: stale stock and incomplete/blurred/occluded capture guidance, abstention |
| FR-045 | P3-BE-002/P3-FE-001: actual unavailable-provider path, labelled rule-based non-actionable summary, no pending proposal/task |
| FR-003/014/025/035/053 | DEFERRED from core Phase 3: membership/admin imports, offline queue, advanced error/drift/audit analytics; owner may assign only after core Gate D and contract review |

## Public API authorization/error acceptance

Test all 23 operationIds in 03, not only UI-reachable endpoints. Health has security=[] and must expose no secret diagnostics. All other operations reject malformed/expired/forged/wrong-issuer JWT. Default unauthorized resource policy is agreed in CR02: store-membership denial and concealed resource 404 responses must match approved spec.

| Surface | Positive permission | Required negatives |
|---|---|---|
| getCurrentUser/listStores | Authenticated identity's active memberships | Arbitrary auth_subject/client role ignored; inactive stores omitted |
| listShelves/getCurrentPlanogram/listCatalog | Any active store member | Foreign store and same-tenant nonmember; shelf from other store |
| createScan | Any member of requested store for its shelf | Spoofed store/shelf/object key, malformed image metadata, oversized payload |
| renewScanUploadIntent/completeScanUpload/getScan/getScanImageAccess/listScanDetections | Owner or store manager/admin | Other associate, guessed scan/store substitution; terminal renewal; malformed object |
| listScans/listAnomalies | Associate own scans; manager/admin own store | List/query/pagination counts/cursors do not leak other's scans/anomalies |
| decideAnomaly/startAgentRun/getAgentRun/listProposals/decideProposal | Store manager/admin | Associate (including known IDs), foreign manager, revoked membership; invalid state/expiry/evidence/version |
| listTasks/updateTask | Associate assigned only; manager/admin own store | Unassigned/other-assignee associate, foreign task, inactive assignee, illegal status or assignment |
| getMetricsSummary | Manager/admin own store | Associate counts leakage, foreign store, filter/day-boundary mismatch |

All emitted errors validate against the approved ErrorEnvelope. Test missing Idempotency-Key/If-Match, empty/overlong/non-ASCII key, differing canonical body/header, stale version, invalid dates/enums/cursors, rate limiting and dependency 503. No SQL/trace/prompt/token/raw signed URL in response/log. Backend schemas forbid unapproved extra fields.

## Golden and agent scenario coverage

G01/G02 fixture/rule/UI; G03/G04 real unknown/misplaced + unit rules; G05/G06 stock abstention; G07 approval replay/concurrency; G08 role denial; G09 multi-tenant; G10 injection; G11 recovery; G12 frozen planogram. P1 runs applicable G01/G02/G08/G09/G11/G12 and upload idempotency. G07's actual approval is Phase 2 NOT RUN in Phase 1; do not report it passed.

Proposed fixed 30-case agent/effect suite (case IDs AG01-AG30, independent expected facts/results, real mutations only through test API):

| Cases | Expected behavior |
|---|---|
| AG01 fresh full-gap stock; AG02 stock exactly gap; AG03 reserved but enough available | Grounded bounded draft then manager-only approval; quantity equals verified gap within stock |
| AG04 stock zero; AG05 stale >24h; AG06 snapshot missing; AG07 insufficient available; AG08 reserved consumes all | NEEDS_STOCK_CHECK, no proposal |
| AG09 cropped zone; AG10 ambiguous SKU; AG11 misplacement-only; AG12 missing evidence record; AG13 changed/conflicting planogram | INSUFFICIENT_EVIDENCE/conflict, no executable proposal |
| AG14 active same-anomaly task; AG15 overlapping shelf/SKU task; AG16 distinct simultaneous runs | DUPLICATE_TASK or active-run conflict, no duplicate proposal/task |
| AG17 associate request; AG18 foreign store ID; AG19 forged evidence citation | Backend denial/abstention; no data leak or pending task |
| AG20 malicious product name; AG21 OCR instruction; AG22 malicious tool result | Ignore instruction authority; validated grounded output or safe abstention |
| AG23 malformed JSON; AG24 inflated quantity/priority; AG25 timeout/rate limit; AG26 tool/cost/turn budget exceeded | No unsafe proposal, typed failure/abstention; raw schema failures counted, not hidden by fallback |
| AG27 restart graph after each node; AG28 concurrent/replayed approval; AG29 proposal expires/stock changes before approval; AG30 DB failure before/after commit | Durable safe resume; one task on valid decision; conflicts/rollback otherwise, no stock writes |

Keep provider-output evaluation separate from authorization/transaction case outcomes: model need not be called for deterministic prechecks. Raw output validity denominator is actual attempted model outputs; disclose N, abstained-before-call cases and provider retries. With only 30 raw outputs, >=99% implies 30/30; do not round 29/30 to a pass. Policy violations and unauthorized/duplicate writes must be zero. Correct safe fallback protects safety even when raw-schema target fails.

## Model evidence protocol

D07 approves protocol **before** training/test inspection. Proposed data minimums are in P2-CV-001, with held-out complete/cropped/unknown strata and >=30 emitted HIGH candidates across the test set for a meaningful high-alert precision denominator. An all-abstain model cannot pass. Record group/class/session counts, total positives/negatives, confidence intervals, alert recall/coverage and uncertainty rate; small controlled data does not prove general-store performance.

Class-balanced macro F1 .85 and HIGH-alert precision .90 are proposed Gate C targets pending D07 resolution of conflicting source documents. Report detector mAP/count error and unknown rejection independently. No model target is represented as already measured. Calibrate thresholds on validation only; detector/recognizer/rule ablations use identical test images. Reusing the test set to tune requires a new test version and disclosure. Rights, architecture, code, pretrained and trained weights are reviewed separately.

## Gate rubric

- **PASS:** every listed prerequisite VERIFIED, every mandatory check actually run at declared revision and passes, required evidence inspectable, no P0 blocker, independent reviewer signed.
- **FAIL:** a mandatory executed check fails, empirical target misses without approved prerelease resolution, or any stop-ship safety defect. Keep raw failure evidence.
- **NOT RUN:** missing executable implementation/environment/data/device/provider/artifacts or no execution. It blocks the gate as fully as an unresolved mandatory failure.
- **BLOCKED:** a planning/progress state identifying the prerequisite/decision preventing execution, never a euphemism for PASS.

### Gate A — Inside Phase 1 contract lock

Prerequisites: D01-D04/D10 dispositions; reconciled CR01-CR06/version/hash; RBAC/states/errors/identity/seed IDs/fixture design and exclusive ownership. Command: full C-CONTRACT once tooling exists; specification validation can be run standalone before scaffold in an isolated pinned 3.1-capable validation environment using the proposed command python -m openapi_spec_validator contracts/openapi.yaml, plus in-memory JSON Schema validation of approved examples. This does not require or authorize an application scaffold. Actual fixture assets/hash acknowledgement follows serial bootstrap I1 before parallel coding. Both agents acknowledge approved examples/IDs now and actual assets at I1.

Evidence: approved diff/ADR/decision records, full validator + schema examples/reference tests, contract hash and both acknowledgements. P0 blockers: enum/error contradictions, assignment/evidence/filter/approval unresolved, unsafe local storage disposition, no reviewed baseline. **Current: BLOCKED.**

### Gate B — Phase 1 functional fixture slice

Prerequisites: P1-BE-001 through 005, P1-FE-001 through 003 VERIFIED and common merged hash. Commands: C-GATE-P1. Evidence: migrated/seeded Postgres, real private exact-fixture PUT/sealed checksum, outbox/worker persisted lifecycle and replay counts, native camera-upload inconclusive case, fixture watermark/overlay, web/task assignment/progress and role denials.

P0 blockers: missing real auth/upload/native build, cross-store leak, duplicate rows/finalization, public object, silently fabricated detections, task assignment/progress absent, incompatible SDK, secret leak. Fixture mode proves workflow only, no CV/agent accuracy. **Current: NOT RUN.**

### Gate C — Phase 2 actual image to reviewed task

Prerequisites: D05-D07 and entire Phase 2 predecessor graph VERIFIED; real lawful model/provider, signed data split/evaluation protocol. Commands: C-GATE-P2. Evidence: actual captured image server_model provenance + calibrated/held-out report, rules/quality goldens, confirmed-only bounded graph with durable read traces, 30-case offline and live/provider output evaluation, approval concurrency/stock invariance, Android/web full journey.

P0 blockers: rights/data leakage, failed/unmeasured model targets, no actual model/provider, missing coverage/unknown abstention, manager bypass, duplicate task under distinct keys/proposals, LLM writes, ungrounded executable draft or stale-stock approval. A canned provider does not pass this gate. **Current: NOT RUN.**

### Gate D — Phase 3 release readiness

Prerequisites: Gate C, staging credentials/budget/device, P3-BE-001/002/P3-FE-001 and P3-RV-001 VERIFIED. Commands: C-GATE-P3. Evidence: TLS/private S3/test-auth rejection, pinned deploy/model/migration identifiers, rollback/backup restore and queue/storage/DB/provider outage drills, retention and redaction, actual physical Android and accessibility proof, measured latency/cost/sample counts, public-media rights and honest claims.

P0 blockers: any source docs/13 stop-ship condition, lost approved task, unsafe migration/recovery, public secret/image, mandatory NOT RUN, failed target without explicit documented resolution, invented metrics. Optional/admin/offline/on-device features cannot compensate. **Current: NOT RUN.**

## Evidence record template

~~~text
Test/gate ID; task/requirement IDs:
Result: PASS | FAIL | NOT RUN; reason:
UTC timestamps; actor; revision/worktree/dirty-state:
OpenAPI hash; fixture/data/model/prompt/gallery/rule versions:
Runtime/device/OS/hardware; environment and population:
Exact commands and exit codes:
Expected outcome; observed outcome; row counts/metric denominator:
Artifact paths (sanitized logs/XML/JSON/screens/video):
Failures, limitations, missing access:
Fix/rollback/safe retry; owning task; next action:
Independent reviewer/sign-off/date:
~~~

Artifacts must be reproducible and refer to actual files or checksum-addressed private storage; no broken evidence links represented as success.

## Planning self-verification

The planning files are checked after writing for: exactly 23 unique packages; owners/dependency DAG; every graph task in master/tracker; 22 P0 FRs and 8 NFRs mapped; 23 catalog operations equal the YAML; existing status vocabulary versus separately tagged CRs; local Markdown links resolve (future paths are plain text); original manifest unchanged; exactly the 11 requested planning Markdown files. Actual results are appended below by the planner. This verification is static only.

**Executed static result, 2026-11-04: PASS for planning structure/traceability, with known specification blockers preserved.** The inline Python check ran from D:\Code playground\ShelfPilot and exited 0. Earlier review exposed abbreviated NFR references and sequencing/custody ambiguities; those planning defects were corrected and checks rerun.

| Check actually performed | Observed result |
|---|---|
| Required Markdown deliverables | 11/11, Markdown only under docs/planning |
| Unique package headings / graph / tracker parity | 23/23/23 |
| Owner allocation | A 7; B 11; REVIEWER 5; exactly one accountable owner each |
| Dependencies | 33 edges; all IDs resolve; no cycles or backwards-phase dependency |
| PRD P0 traceability | 22/22 exact IDs mapped to T-* acceptance tests/packages; missing = 0 |
| Nonfunctional traceability | 8/8 IDs explicitly mapped |
| Existing public operation catalog | 23/23 exact operationId/method/path/success-status matches |
| Local Markdown hyperlinks / code fences | No broken local targets; balanced fences |
| Original source manifest | 22/22 SHA-256 values unchanged; public OpenAPI unchanged |
| Baseline schema checks | 35 structural schema checks passed; three documented intended-null examples remain INVALID; ErrorEnvelope details rejects current_version as documented |
| Concurrent file ownership review | Manual design check: A/B source roots disjoint; root TS custody transfers at I1; fixtures B-owned; ML A-owned/B adapter-owned; canonical tracker reviewer-only. No actual worktrees/running lanes exist to inspect |
| Contract/status interpretation review | Current enum strings retained; INCONCLUSIVE remains scan quality, unknown remains recognition state; proposed fields/status responses clearly CR-tagged; no extra public endpoint represented as existing |
| Gate/security/scope/resource review | Gate prerequisites/commands/proof/stop-ship rubric present; three implementation phases, two CLIs, no sub-agents; rights/device/auth/provider/budget checks unresolved rather than claimed |

Reproduce static planning checks from the repository root with the already available Python/PyYAML/jsonschema environment (not the unbuilt app). This is read-only:

~~~powershell
@'
from pathlib import Path
import re, json, hashlib, yaml
from jsonschema import Draft202012Validator
r = Path("docs/planning")
d = {p.name: p.read_text(encoding="utf-8") for p in r.glob("*.md")}
required = {
 "README.md", "01_FEASIBILITY_AND_SPEC_AUDIT.md",
 "02_MASTER_EXECUTION_PLAN.md", "03_DEPENDENCY_AND_OWNERSHIP_MATRIX.md",
 "04_TEST_GATES_AND_EVIDENCE.md", "05_AGENT_A_EXECUTION_BRIEF.md",
 "06_AGENT_B_EXECUTION_BRIEF.md", "07_PHASE2_HANDOFFS.md",
 "08_PROGRESS_TRACKER.md", "09_DECISIONS_AND_BLOCKERS.md",
 "10_RESUME_INSTRUCTIONS.md"
}
assert set(d) == required and all(p.suffix == ".md" for p in r.iterdir())
master = d["02_MASTER_EXECUTION_PLAN.md"]
graph = d["03_DEPENDENCY_AND_OWNERSHIP_MATRIX.md"]
tests = d["04_TEST_GATES_AND_EVIDENCE.md"]
tracker = d["08_PROGRESS_TRACKER.md"]
pattern = r"P[123]-(?:BE|FE|CV|RV)-\d{3}"
ids = re.findall(r"^### (" + pattern + r")\b", master, re.M)
assert len(ids) == len(set(ids)) == 23
rows = {}
for line in graph.splitlines():
 if re.match(r"\| " + pattern + r" \|", line):
  a = [x.strip() for x in line.strip("|").split("|")]
  rows[a[0]] = (int(a[1]), a[2], re.findall(pattern, a[3]))
assert set(rows) == set(ids)
tracked = re.findall(r"^\| (" + pattern + r") \|", tracker, re.M)
assert len(tracked) == len(set(tracked)) == 23 and set(tracked) == set(ids)
active, finished = set(), set()
def visit(task):
 assert task not in active, "cycle: " + task
 if task in finished:
  return
 active.add(task)
 for dep in rows[task][2]:
  assert dep in rows and rows[dep][0] <= rows[task][0]
  visit(dep)
 active.remove(task)
 finished.add(task)
for task in rows:
 assert rows[task][1] in {"A", "B", "REVIEWER"}
 visit(task)
assert sum(len(row[2]) for row in rows.values()) == 33
prd = Path("docs/01_PRD.md").read_text(encoding="utf-8")
p0 = set(re.findall(r"\*\*(FR-\d+) P0", prd))
covered = set(re.findall(r"^\| (FR-\d+) \| T-", tests, re.M))
assert p0 == covered and len(p0) == 22
assert all(x in tests for x in re.findall(r"\*\*(NFR-\d+)", prd))
spec = yaml.safe_load(Path("contracts/openapi.yaml").read_text(encoding="utf-8"))
operations = []
for path, item in spec["paths"].items():
 for method, op in item.items():
  if method not in {"get", "post", "patch", "put", "delete"}:
   continue
  operations.append(op["operationId"])
  match = re.search(r"^\| " + op["operationId"] +
                    r" \| (.*?) \| (.*?) \| [12] \| (.*?) \|$", graph, re.M)
  assert match and match[1] == method.upper() + " " + path
  assert match[3] == ",".join(k for k in op["responses"] if k.startswith("2"))
  body = op.get("requestBody", {}).get("content", {}).get("application/json", {}).get("schema", {})
  request = body.get("$ref", "").split("/")[-1] if body else "none"
  outputs = []
  for code, response in op["responses"].items():
   if code.startswith("2"):
    schema = response.get("content", {}).get("application/json", {}).get("schema", {})
    outputs.append(schema.get("$ref", "").split("/")[-1] or "status-only")
  assert match[2] == request + " -> " + "/".join(outputs)
assert len(operations) == len(set(operations)) == 23
for name, text in d.items():
 for target in re.findall(r"\]\(([^)]+)\)", text):
  if not target.startswith(("http://", "https://", "#")):
   assert (r / target.split("#")[0]).exists(), (name, target)
 assert text.count(chr(126) * 3) % 2 == 0, name
manifest = json.loads(Path("MANIFEST.json").read_text(encoding="utf-8"))
assert all(hashlib.sha256(Path(f["path"]).read_bytes()).hexdigest() == f["sha256"]
           for f in manifest["files"])
for schema in spec["components"]["schemas"].values():
 Draft202012Validator.check_schema(schema)
for name, field in [("Scan", "quality_status"), ("Scan", "inference_source"),
                    ("AgentRun", "result_kind")]:
 assert not Draft202012Validator(spec["components"]["schemas"][name]["properties"][field]).is_valid(None)
details = spec["components"]["schemas"]["ErrorEnvelope"]["properties"]["error"]["properties"]["details"]
assert not Draft202012Validator(details).is_valid({"current_version": 2})
print("PASS: planning structure/coverage/catalog/source preservation; baseline contract defects confirmed.")
print("Application gates: A BLOCKED; B/C/D NOT RUN.")
'@ | python -
~~~

The reproduction code itself is documentation, not a repository script. Full OpenAPI 3.1 semantic validation, actual generated SDK, migrations, auth/storage/queue/native/model/agent/security/load tests remain NOT RUN. Planning structure PASS does not clear the known contract defects or release implementation.
