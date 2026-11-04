# Feasibility and specification audit

## Verdict and limits

**READY WITH DOCUMENTED CONDITIONS.** A one-store, 10-20 SKU, controlled-view Android capture -> private upload -> actual server CV -> human-confirmed discrepancy -> bounded investigation -> manager-approved internal task journey is technically coherent and interview-worthy. It exercises deep learning evaluation, mobile/native integration, asynchronous systems, transactional safety and grounded GenAI. Its strength depends on demonstrated uncertainty and empirical evidence. It cannot establish warehouse stock from photographs.

Planning can finish now. **Parallel implementation cannot start yet:** the initial public contract has contradictory nullability, errors, evidence and assignment semantics, and local object-storage maintenance requires an explicit decision. These are Phase 1 contract-lock prerequisites, not a fourth phase. Phase 2 separately depends on cleared assets, physical data collection and model/provider choices.

The proposed architecture is buildable as one API plus workers with a shared transactional PostgreSQL domain. Redis/RQ delivers work; it cannot supply transactional business state. MinIO/S3 supplies private object transport; signed URLs do not make uploaded bytes immutable. Supabase supplies identity, while application memberships supply authorization. LangGraph supplies persisted investigation, while a separate deterministic API transaction creates tasks.

## Sources and checks

**VERIFIED FROM FILES:** README.md, AGENTS.md, docs/00_PROJECT_CHARTER.md through docs/18_LOCAL_DEVELOPMENT.md, docs/ShelfPilot_Codex_Master_Planning_Prompt.md, contracts/openapi.yaml and MANIFEST.json were read. No listed source is missing. Repository inventory contains only those specifications and metadata, with no .git directory or application tree.

Read-only checks on 2026-11-04:

- YAML parse: success. OpenAPI 3.1.0/info.version 1.0.0, 22 paths, 23 unique operationIds, 35 schemas, 184 local references, zero unresolved local references.
- Draft 2020-12 check_schema passed for all 35 component schemas. This is structural JSON Schema checking, not full OpenAPI validation; openapi_spec_validator is not installed.
- Validating null against Scan.quality_status, Scan.inference_source and AgentRun.result_kind fails because their enums exclude null.
- ErrorEnvelope.error.details rejects an object containing current_version because additionalProperties is false and no properties are declared.
- All 22 original manifest file hashes match. Contract SHA-256 is the value in planning/README.md.
- git status fails because this folder is not a Git repository. Python reports 3.13.11, not the specified 3.12. No runtime service, test, benchmark or model evaluation was run.

## External verification register

These are source claims checked on 2026-11-04, not permission grants or compatibility test results.

| ID | Label and finding | Official evidence | Consequence |
|---|---|---|---|
| X01 | VERIFIED EXTERNALLY: SKU-110K authors restrict use to academic/non-commercial purposes | [Original authors](https://github.com/eg4000/SKU110K_CVPR19) | Do not assume public hosting, redistribution or derived weights are cleared. Default to owned imagery. |
| X02 | VERIFIED EXTERNALLY: the maintained SKU-110K loader describes one object class and 11,743 images; no per-SKU class labels | [Dataset integration documentation](https://docs.ultralytics.com/datasets/detect/sku-110k/) | Localization research does not supply the product-recognition dataset. |
| X03 | VERIFIED EXTERNALLY: Ultralytics describes AGPL and enterprise licensing choices | [Vendor licensing](https://www.ultralytics.com/license) | Exact code/weight/service use needs recorded license review; no automatic proprietary-use assumption. |
| X04 | VERIFIED EXTERNALLY: MinIO repository was archived April 25, 2026; README says unmaintained and community distribution source-only | [Official repository](https://github.com/minio/minio) | D04 must resolve a pinned local-only exception or explicitly approve a maintained storage alternative. No silent substitution. |
| X05 | VERIFIED EXTERNALLY: development builds support app-specific native configuration; Camera has native configuration/permission requirements | [Expo development builds](https://docs.expo.dev/develop/development-builds/introduction/), [Camera](https://docs.expo.dev/versions/latest/sdk/camera/) | Build and test Android native binary; Expo Go is insufficient release evidence. |
| X06 | VERIFIED EXTERNALLY: asymmetric Supabase keys expose public JWKS; key caching affects revocation | [Supabase signing keys](https://supabase.com/docs/guides/auth/signing-keys) | Pin issuer/audience/algorithm, handle rotation and cache invalidation; project configuration still unverified. |
| X07 | VERIFIED EXTERNALLY: LangGraph persists thread-scoped state and interrupted nodes can be replayed | [Persistence](https://docs.langchain.com/oss/python/langgraph/persistence), [Interrupts](https://docs.langchain.com/oss/python/langgraph/interrupts) | Persist checkpoints; never put task creation in graph nodes. |
| X08 | VERIFIED EXTERNALLY: S3 presigned URLs can be reused before expiry and PUT replaces an existing same-key object | [S3 documentation](https://docs.aws.amazon.com/AmazonS3/latest/userguide/using-presigned-url.html) | Finalize into a private immutable processing object or pin an object version; test overwrite after finalize. |
| X09 | VERIFIED EXTERNALLY: RQ workers process jobs independently of the HTTP process | [RQ workers](https://python-rq.org/docs/workers/) | Use Linux worker containers on this Windows host; durable state/outbox/leases remain application responsibilities. |
| X10 | VERIFIED EXTERNALLY: Torchvision offers a MobileNet Faster R-CNN implementation; detection API is marked beta; code has its own license | [Model API](https://docs.pytorch.org/vision/stable/models/generated/torchvision.models.detection.fasterrcnn_mobilenet_v3_large_fpn.html), [Code license](https://github.com/pytorch/vision/blob/main/LICENSE) | Candidate baseline only. Pin versions and independently review pretrained-weight/data rights and actual shelf performance. |

UNVERIFIED/REQUIRES CHECK: exact dependency versions and binary compatibility; model weight licenses; data/photo permissions; Supabase project/JWKS and test subjects; Android hardware/SDK; cloud/provider billing and quotas. Recheck official terms at acquisition/release. No legal determination is claimed.

## Findings and execution effects

P0 means blocker before the specified gate; P1 means required risk treatment within its assigned package; P2 means improvement/defer candidate. Evidence is from the cited local file sections unless external IDs are given. CR/D IDs resolve in 09; none is approved by this report.

| Finding | Severity / gate | Affected requirement and evidence | Recommended resolution | Plan effect |
|---|---|---|---|---|
| F01 Nullable enums exclude null | P0 / A | OpenAPI Scan.quality_status, inference_source; AgentRun.result_kind declare null type but non-null enum | CR01: admit null consistently, define omitted vs pending vs failed fields, validate lifecycle examples | Blocks P1-RV-001 |
| F02 Error schema contradicts API behavior | P0 / A | docs/03 promises 404 concealment, 429, 503 and current_version; OpenAPI omits those responses and forbids details keys; readyz lacks 503 | CR02: explicit safe details schema and response matrix; keep existing envelope | Blocks all response contracts |
| F03 Finalize replay response differs | P0 / A | docs/03 says 202 initial/200 replay; OpenAPI only 202; docs/04 idempotency stores response | Prefer replay same 202/body/status, renew expired URLs separately; approve and update docs or add explicit 200 instead | Both clients and backend must agree |
| F04 Image/evidence display cannot meet full spec | P0 / A | FR-023/033, docs/05/07 require reasons, rule versions, aligned geometry; Scan has IDs/basic flags only; Planogram is current-only, Product has no photo field | CR03: define compact evidence metadata and frozen planogram snapshot in existing Scan; seed photo keys internally, add a scoped public reference-image flow only if UI needs it | Prevents UI invented fields and historical-planogram substitution |
| F05 Task assignment gap | P0 / A | FR-050 view/assign/progress in Phase 1; TaskUpdateRequest supports status/note only; assignee can be selected only during Phase 2 approval; no membership-directory route | CR04: explicit nullable assignment field and membership validation on updateTask; approve directory needs or use manually entered UUID for controlled demo | Needed to satisfy Phase 1 P0 without silently deferring assignment |
| F06 Filtering and task metrics incomplete | P0 / A | FR-051 date/status filters absent in listScans params; listAnomalies only scan_id; FR-052 tasks by state vs summary only open/in_progress | CR05: freeze bounded filters/pagination and DONE/CANCELLED counts; define local-store day boundaries | Client sorting alone cannot support future bounded paging |
| F07 Approval exactly-one semantics too narrow | P0 / A policy, C proof | docs/04 unique task.proposal_id; active proposal per recommendation_revision but no such column; two runs/proposals can race for one anomaly | D03/CR06: one live run/proposal and one executed task per anomaly in v1, serialize on anomaly, DB uniqueness plus proposal uniqueness | Prevents double tasks with different keys/runs |
| F08 Approval evidence freshness race | P0 / A policy, C proof | docs/04 snapshot at run.started_at; docs/03 latest stock recheck; graph tools count <=6; no deterministic transaction policy for changed stock/planogram/confirmation | CR06: retain run snapshot, revalidate latest snapshot and anomaly at approval, conflict on reduced/unknown stock, stale config or conflicting active task | B approval transaction cannot trust model/output/UI |
| F09 Presigned overwrite TOCTOU | P0 / B | docs/02/08 HEAD then later worker GET; X08 reusable overwriteable PUT | Private upload staging key -> server-validated sealed processing key/version, hash bytes again at worker; no renewed intent after CREATED | Security belongs in Phase 1, not hardening-only |
| F10 Queue transactional and fencing details absent | P1 / B | docs/02 DB truth, docs/04 outbox recommended; detection_index/lease columns not in main table list | Make outbox mandatory; add lease token, deadline, generation, detection index uniqueness and fenced completion; reconcile expired leases | B owns migrations and recovery tests from Phase 1 |
| F11 MinIO maintenance assumption obsolete | P0 / A | docs/11/18 expects local MinIO; X04 archive/source-only status | D04 explicit local-only pinned audited build exception or approved alternative; keep private S3 for deployed images | Storage acceptance/CI need real implementation proof |
| F12 Geometry/coverage cannot be inferred from product boxes alone | P0 / C | docs/05 optional polygons and framing guide; missing-facings claims require all zones observed | Controlled frontal view with four owned frame markers and normalized shelf-plane polygons; validate homography and every zone; conservative abstention | Freeze method before collection; no generic shelf-localization promise |
| F13 Recognition labels and collection effort unproven | P0 / C | docs/00/05 10-20 SKUs but no dataset/labels exist; X01/X02 | Owner supplies assets and capture access; grouped splits plus unknown products/negative shelves; two-person label spot-check or owner review | A becomes ML lane only after Phase 1 |
| F14 Metric gate inconsistency | P0 / C decision | docs/05 F1 >=.85 minimum target; docs/09 calls same target stretch; no denominators/sample counts | D07 preregister held-out counts, .90 alert precision and .85 F1 disposition before experiments; report abstention and coverage | Never lower threshold silently after test |
| F15 Restock action not valid for every anomaly | P1 / C | docs/06 restock schema vs MISPLACED/UNRECOGNIZED candidate types | Only confirmed actionable missing-facings yields restock proposal; other types return INSUFFICIENT_EVIDENCE/no proposal | B deterministic eligibility before LLM |
| F16 Phase 1 fixture hash vs real camera contradiction | P1 / B | ADR-008 exact known hashes; docs/17/18 suggest capturing fixture with camera; a recapture has different bytes | Separate exact-file private upload fixture demonstration and genuine camera-upload unknown-input demonstration | No fixture image matching claim for arbitrary recapture |
| F17 Seed tasks collide with proposal FK safety | P1 / B | docs/04 task proposal_id required; docs/10 Phase 1 no approvals; FR-050 fixtures allowed | Isolated deterministic synthetic historical executed proposal/task seed, explicit demo audit; public creation stays absent | B supplies assigned/unassigned fixture tasks without implementing Phase 2 approval |
| F18 Worker write privileges underspecified | P1 / B/C | docs/02 worker may write evidence/proposals but tasks/stock server-controlled; typical shared DB superuser defeats boundary | Separate migration/API/worker DB roles; grant worker only evidence/checkpoint/audit inserts needed; no task/stock mutation | Negative direct-SQL privilege tests |
| F19 Auth and offline expectations ambiguous | P1 / B | FR-001 recover without data loss; offline queue deferred; docs/07 restart behavior | Secure token storage/refresh, keep scan ID and retry key; temporary local draft persists through reauth; no durable offline capture queue promise | A distinguishes session recovery from stretch sync |
| F20 RBAC exceptions conflict | P1 / A | PRD allows other scans if assigned; security says own scans only; no scan assignment entity/API exists | Preserve owner-only associate scans; propose formally removing unsupported assignment exception (CR06) | Freeze permission matrix and exercise UUID substitutions |
| F21 Operational defaults are not implementation | P1 / D | docs/08 retention; docs/11 backups/metrics; no cleanup roles, queue schedule or costs | Implement retention sweeper, restore rehearsal, quotas, budgets and redaction; define environment-specific IDs/windows | P3 release needs real evidence |
| F22 Scope and lane competition | P1 / B/C | docs/02 separate CV/agent labels; docs/12 two CLIs; A otherwise owns both clients | A temporarily owns ml/ only for CV packages; B owns rules/worker/agent/API; return A to UI after CV handoff | Only two implementers; no overlapping source paths |
| F23 Build environment not ready | P0 / bootstrap/B | No Git history; Python 3.13 host; unspecified Node LTS/package versions; device/daemon unchecked | Initialize approved baseline and worktrees, install isolated Python 3.12, record dependency/version/license matrix, Linux worker images | No false setup/test claims |
| F24 P1 features differ across plans | P1 / B | docs/10 web task shell vs FR-050 actual status/assignment; playbook read-only task UI | Implement actual assigned progress and approved assignment contract in Phase 1; confirmation and approvals stay Phase 2 | Phase 1 briefs explicitly resolve scope |
| F25 Public trace and stock details underspecified | P0 / A | FR-044 and UX require tool/provenance details; AgentRun exposes summary/evidence_refs only; Proposal.inventory optional, snapshot identity absent | CR03: redacted typed tool summaries/provider provenance, inventory snapshot ID, required inventory for actionable pending proposal | Audit private full traces; public safe evidence only |
| F26 State/terminology mismatch | P1 / A | PRD FR-032 mentions INCONCLUSIVE anomaly; OpenAPI only three anomaly types; UNKNOWN absent from anomaly confidence bands | Keep INCONCLUSIVE in Scan.quality_status, unknown as Detection.is_unknown; omit unsupported anomaly instead of adding enum casually | All goldens/types use existing vocabulary |

## Recommended architecture decisions

PROPOSED ADR-010: sealed upload bytes, outbox and fenced job completion; ADR-011: evidence envelope and frozen planogram display; ADR-012: v1 anomaly-scoped approval uniqueness and revalidation; ADR-013: local storage maintenance disposition; ADR-014: fixed-view dataset/alignment and preregistered evaluation; ADR-015: two-CLI Phase 2 reassignment. Record final decisions in existing docs/15 only in a separately approved specification change, not this planning deliverable.

No new platform is needed. Keep React Native + Expo development build, Next.js, FastAPI/Pydantic/SQLAlchemy/Alembic, PostgreSQL, Redis/RQ, private object storage, Supabase asymmetric JWT verification, PyTorch and LangGraph. The storage exception/change is explicitly pending. A Python inference library under ml/ keeps training code separate from worker persistence. An internal typed proposal draft maps to the public Proposal; its action_type and requires_manager_approval fields are not invented wire fields.

## Scope, effort and cost assessment

PROPOSED planning allowance for an individual using two CLI sessions: Phase 1 80-140 focused hours, Phase 2 140-240 (including collection/annotation), Phase 3 60-100; 280-480 total, plus waits for access/approval. These are estimates, not delivery promises. At 15 hours/week, this is roughly 19-32 weeks. Two CLIs do not double the individual's review, device or annotation capacity. Reestimate after Gate B and the first data batch.

Data is the main schedule risk. A simple frontal shelf with distinctive owned packages and visible markers is appropriate; arbitrary aisles, lookalike packaging, unmarked perspective, OCR date/price reading and hidden stock are outside acceptance. The system should abstain rather than make a forced claim. OCR is optional supporting evidence, with no autonomous tool authority, and deferred from core tasks.

Cost categories requiring owner caps: auth development account/quotas, cloud VM/DB/Redis/S3 and egress, GPU hours, LLM tokens, Android device/build capacity and artifact storage. Prefer local CPU inference and supervised staging sessions; no current prices or free-tier eligibility were verified. D06/D08 must set currency, spend ceiling, shutdown schedule and alert threshold before paid usage.

Defer FR-003/014/025/035/053, on-device ONNX, offline synchronization, full admin CRUD/import, advanced analytics/export, pgvector, VLM reasoning, arbitrary layouts, iOS and multi-store admin enhancements. FR-002 membership/store selection and adversarial two-store tests remain mandatory despite the one-store demo. FR-013 freshness and FR-024 quality are needed to make Phase 2 safe. FR-045 read-only outage fallback is assigned to Phase 3. Scope cuts require no false claim that deferred P1/P2 priorities passed.

## Feasibility conditions

1. Release Gate A only after CR01-CR06/D01-D04 are reconciled, package/runtime choices are recorded and both agents acknowledge one new hash.
2. Gate B proves real private bytes, persisted queue/results, explicit fixture labeling, role isolation, safe retries and actual task progress/assignment.
3. Begin Phase 2 paid/data work only after D05-D07 rights, access, framing, metrics and budget decisions. Model accuracy remains unverified.
4. Gate C requires actual server_model evidence and measured evaluation, real bounded provider investigation, explicit human decision and no unauthorized/duplicate task.
5. Gate D requires staged failure recovery, real device evidence, observed performance and truthful limitations.

No finding is silently fixed in the original docs or contract by this audit. All application gates remain NOT RUN.
