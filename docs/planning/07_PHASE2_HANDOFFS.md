# Phase 2 two-CLI reassignment and integration

No additional CV/agent executor is created. A and B remain the two independent CLI sessions; reviewer plans/approves/tests but writes no product code.

## Entry and sequence

Gate B must be VERIFIED. Owner resolves D05 rights/SKUs/capture/framing, D06 provider/privacy/budget and D07 evaluation targets before dependent data/model/provider activity. Gate B can pass without paid provider access; Phase 2's live/provider gate cannot. Native device access must be planned; physical release evidence remains Phase 3.

| Interval / checkpoint | CLI A | CLI B | Join/release |
|---|---|---|---|
| I4 start | Accept temporary ml/** lease; P2-CV-001 validators/rights/data | P2-BE-001 public review/evidence and typed adapter/rule goldens | Agree internal contract below before parallel model/adapter coding |
| Data/model and domain parallel | P2-CV-001 -> P2-CV-002 detector/recognizer/quality/geometry | P2-BE-001 -> P2-BE-002 graph -> P2-BE-003 approval using labelled test observations | No actual accuracy claim from manual goldens; no graph mutations |
| I5 artifact handoff | Publish immutable library/model/dataset/eval bundle; fix library defects in ml/** only | Verify bundle, update owned runtime lock and P2-BE-004 adapter/rules/recovery | B smoke/evaluation proof; reviewer accepts join |
| A returns to clients | End ML lease and move to P2-FE-001 web/mobile | Fix backend integration/authorization/approval issues | A does not train/edit model while UI branch diverges; issue new lease if required |
| I6 final image/task proof | Android/web real review/approval/task UX + evidence | Actual model/provider/transaction tests, DB provenance | Reviewer P2-RV-001 Gate C; no Phase 3 before release |

If A data access blocks, A may complete validators/data documentation and return temporarily to already assigned Phase 1 UI defects via recorded branch/lease handoff. Do not invent a third worker or new feature. If B waits for models, finish graph/approval adversarial/offline tests, then checkpoint. If model results fail, A addresses data/model root cause under a new explicit lease; B does not retrain inside worker source.

## Internal inference contract — proposed, frozen at I4

This is a Python package boundary, not a new public endpoint or JSON field allowance. B owns services/worker/src/shelfpilot_worker/inference/protocol.py and API response mapping; A owns ml/src/shelfpilot_ml/{schemas.py,inference.py}. They share a versioned value schema/fixture contract checked by tests. No copy of public enums is edited independently.

| Value | Producer -> consumer | Required contents and invariants |
|---|---|---|
| InferenceInput v1 | B -> A library | Sealed image bytes/checksum; oriented image handling policy; requested immutable model/gallery versions and policy config; shelf framing/zone schema. No JWT, DB session, object-store credential or private URL |
| ObservationResult v1 | A -> B | Oriented dimensions, normalized ordered boxes x1< x2/y1< y2, detector score, product_id nullable, sku score nullable, is_unknown, calibration band, model/preprocess/gallery/threshold versions, quality reasons, frame transform and per-zone coverage confidence |
| GeometryResult v1 | A -> B | Valid homography/marker evidence or explicit insufficient geometry; polygons in documented normalized shelf-plane coordinates and source-image transform; no unfounded complete-coverage flag |
| DiscrepancyInput v1 | B internal | ObservationResult + frozen planogram slots/version, approved thresholds and complete-zone requirements |
| DiscrepancyResult v1 | B -> persistence/API | Candidate type/slot/count/confidence/detection refs and rule_version; INCONCLUSIVE is scan quality; no unsupported anomaly type or stock assertion |
| RuntimeRegistry v1 | A artifact -> B loader | Model/library versions, SHA-256, source URI, preprocessing/threshold/gallery/catalog compatibility, license records, split/config hash and supported device/backend |

The inference library is a pure bounded computation over supplied bytes/config, with no network download, database mutation, business approvals or task creation. Quality/coverage must be supported by validated markers/zones, never supplied by LLM certainty. B derives business eligibility and stores authority; A reports measured evidence. Public DTOs follow only the approved OpenAPI, including CR03 if accepted.

Tests: the same manually authored known/unknown/cropped/rotation fixtures feed both A's test_inference_contract.py and B's test_inference_protocol.py. Reject out-of-range/unordered boxes, unknown product IDs, model/catalog mismatch, missing provenance, wrong orientation/geometry and unsupported protocol version. Version changes require both acknowledgements and regression rerun.

## Controlled geometry and dataset procedure

Default pending D05: original distinctive packages in frontal shelf, four visible outer frame markers, 2 shelves expanding only within 2-4 target. Annotate shelf plane/slots/occlusion/coverage alongside boxes. Product boxes alone cannot prove empty or cropped zones. Missing marker, severe perspective, hidden expected zone or uncertain transform => INCONCLUSIVE and capture guidance. Never use expected slot SKU to force recognition.

Start with a small pilot; revise collection protocol before the split freeze. Proposed complete dataset minimums in P2-CV-001: >=5 independent sessions, >=300 shelf photos, held-out >=60 shelves, >=20 known test crops per SKU and >=100 unknown test crops; D07 approves final feasible strata/class/session counts before experimentation. Include empty visible slots, full stock, incorrect SKU, cropped/glare/blur and lookalikes. Parent image/crops/reference gallery share capture/setup groups, split before augmentation, check perceptual duplicates. Held-out reference leakage is forbidden. Store raw artifacts privately, checksum paths in Git; assets/weights/licenses are distinct.

A annotations are ground truth; A predictions are model output. Each has own provenance fields/manifests. B manually supplied goldens are unit-test data, not measured CV evidence.

## Model/data handoff bundle

~~~text
Handoff I5 / package P2-CV-002:
A branch/commit and library version; Python/PyTorch/Torchvision/CUDA/CPU versions:
Code license + exact pretrained-weight and training-data rights:
Dataset/splits/rights manifests and SHA-256; class/session/setup counts:
Reference gallery/catalog/planogram geometry versions:
Private artifact URI and weight checksum; no public unrestricted URL:
Input/output protocol version/hash; orientation and geometry rules:
Threshold/calibration config fitted on validation only:
Clean install command and runtime-only dependencies/lock:
C-ML-DATA / C-ML-TEST / C-ML-EVAL exact outputs:
Raw predictions, mAP/count MAE/F1/unknown metrics, per-class confusion:
Failure gallery/abstention/coverage/sample-count/confidence limits:
Hardware, cold/warm p50/p95 and memory:
Known unsupported cases; rollback model/library version:
B acceptance: clean worker import/inference, hash/license/catalog checks:
Reviewer join decision, date and next task:
~~~

B does not accept a weights filename without reproducible data/version/license and actual outputs. Untrusted model artifacts must be loaded with safe supported serialization/configuration; do not load arbitrary executable pickle from unknown source. Runtime files are installed offline/verified from approved artifact store. Missing model produces explicit failure, never fixture fallback.

## Agent and approval handoff

B owns LangGraph state, six read-only tools, durable Postgres checkpoint, provider adapter and strict internal draft. Structured record data only is sent to provider by default. Scope/record IDs are backend-set; provider output has no authority.

Inventory snapshot for investigation: latest observed_at<=run.started_at; at approval: latest observed_at<=transaction time with >24h stale policy, counts valid, full gap supported by available stock under CR06. Store original snapshot/citations, never rewrite evidence to make it look fresh. Current config/evidence change causes review conflict. No approved override/import route is assumed.

Actionable missing-facings only -> strict draft -> policy validation -> PENDING_APPROVAL; nonactionable types/unknown/coverage -> INSUFFICIENT_EVIDENCE; stale/zero/unknown/insufficient stock -> NEEDS_STOCK_CHECK; prior active task -> DUPLICATE_TASK. Draft quantity maps to public Proposal.quantity (visible facing target), not stock order units. Approval actor is human manager/admin through decideProposal with idempotency/If-Match; graph never resumes a write tool to create task.

B publishes approved request/response fixtures, safe tool-summary/provenance examples, concurrency outputs and all typed error/conflict/no-proposal cases for A. A generates exact types and integrates confirm/poll/citation/stock/expiry/approve/reject UI. Client disabling/double-click protection supplements, never replaces, backend checks.

## Required integration evaluation order

1. A dataset rights/leakage/label checks and model recognition/detection metrics with fixed holdout.
2. B clean runtime model/hash/protocol smoke, oriented coordinate/coverage tests and fenced job replay.
3. B deterministic rules on both manual goldens and actual held-out predictions; precision/recall/false-alert/abstention report with denominators.
4. B offline 30-case agent/effects suite and graph checkpoint replay. Actual provider outputs evaluated separately with D06 caps.
5. B transactional approval race/TTL/version/stock/config/assignee/auth failures; one task and unchanged inventory.
6. A native/browser full real-image -> confirmed -> provider evidence -> human approval -> task progression, plus cropped/stale/injection safe paths.
7. Reviewer evaluates D07 targets and Gate C proof from exact integration commit; no mock/provider/model provenance blending.

## Handoff failure and recovery

- Wrong protocol/hash/catalog/license: reject bundle, preserve known-good fixture and model configs explicitly; A repairs owned package, B does not rewrite artifacts.
- Model inadequate: report failure/abstention, inspect validation errors and collect newly versioned data; do not tune on held-out tests or silently lower targets.
- Provider unavailable: deterministic offline tests continue; live check remains NOT RUN. No cost-unbounded retries or fabricated provider provenance.
- Approval race/conflict: rollback failed transaction; authorize scoped replay/read state; no manual stock/task database edits.
- Interrupted CLI: use planning/10 plus own latest handoff. Library and branch lease state is part of checkpoint, so UI and ML code cannot be accidentally interleaved.
