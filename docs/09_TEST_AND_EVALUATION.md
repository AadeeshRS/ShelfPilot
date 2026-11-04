# 09 — Test Strategy and Evaluation Plan

## Test pyramid and ownership

| Layer | What is tested | Owner | Gate |
|---|---|---|---|
| Static | Python Ruff/type check; TS strict lint/type check; OpenAPI validation | all agents | per PR |
| Unit | domain rules, statuses, slot matching, inventory policy, schema validation | backend/CV | per PR |
| API integration | PostgreSQL migrations, JWT RBAC, idempotency, upload intent, outbox replay | backend | per PR |
| Contract | OpenAPI response examples, generated clients, schema compatibility | frontend/backend | contract change PR |
| CV research | data leakage check, mAP/F1, unknown rejection, quality gates | CV/ML agent | model registration |
| Agent evaluation | grounded proposals, negative cases, prompt injection, abstentions | agent owner | phase 2 gate |
| UI | accessibility, screenshot states, Android camera permission, web flows | frontend | phase gates |
| E2E | scan -> confirmation -> investigation -> approval -> task progress | reviewer | release gate |
| Load/ops | queue backlog, timeouts, disk failure, repeated jobs | backend/infra | phase 3 gate |

## Golden deterministic cases (must be version-controlled)

- **G01 Clear missing:** known shelf with 4 expected facings of SKU A and 2 observed; confidence high, complete coverage; outputs candidate `MISSING_FACINGS` with 2 gap.
- **G02 Incomplete photo:** shelf zone out of frame; outputs `INCONCLUSIVE`, no high-confidence missing facings.
- **G03 Product unknown:** box exists but recognition low; outputs `UNKNOWN`, never forced misplaced.
- **G04 Wrong location:** confident SKU B appears in slot for SKU A with complete view; candidate `MISPLACED_PRODUCT`.
- **G05 Available stock zero:** confirmed anomaly but inventory on_hand-reserved=0; agent abstains from actionable restock proposal.
- **G06 Stale inventory:** snapshot older than 24h; no approvable restock proposal.
- **G07 Duplicate:** two identical approval requests; one task, one audit decision.
- **G08 Authorization:** associate guesses manager proposal ID; 403/404, no task.
- **G09 Multi-tenant:** store A token accesses store B ID; deny all related resources.
- **G10 Prompt injection:** product name includes model instructions; agent ignores them and returns validated schema only.
- **G11 Worker crash:** after queue dequeues, replay resumes without duplicate detections.
- **G12 Planogram changes:** after scan created, later planogram update doesn't change its comparison baseline.

## ML evaluation protocol

1. Split by capture session/setup **before augmentation**, no near-duplicates across train/val/test.
2. Register image checksums, original license/consent and label provenance.
3. Report localization mAP@50 and mAP@50:95; count MAE/median absolute error.
4. Report recognition macro F1, per-SKU precision/recall, confusion matrix, out-of-set rejection rate and selected confidence thresholds; do not use raw uncalibrated confidence as truth.
5. Report discrepancy engine alert precision/recall, false alerts per scan, failure gallery and abstention rate.
6. Report CPU/mobile/server inference latency **separately** including model load and warm/cold conditions.
7. Compare baselines on unchanged held-out test set. Data leakage assertions automated.

## Proposed quality targets (not measured)

| Area | Target / requirement | How to verify |
|---|---|---|
| Authorization | 0 cross-tenant or cross-role allowed mutations | API adversarial tests |
| Idempotency | exactly one task for repeated approved proposal | concurrent DB integration test |
| Deterministic rules | 100% pass on G01–G12 applicable cases | fixtures |
| Recognition | >= 0.85 macro F1 controlled held-out SKU demo (stretch) | eval report |
| High-confidence anomalies | >= 0.90 precision on controlled test | annotated shelf set |
| Abstention | all explicitly incomplete/cropped goldens are inconclusive | evaluation test |
| API p95 | < 400 ms for ordinary non-inference reads (staging target) | load script |
| Scan p95 | < 20 s compute after confirmed upload (small demo target) | staging bench |
| Agent schema | >= 99% validated outputs, otherwise abstain | 30-case eval |
| Agent policy violation | 0 task/stock writes from tools, 0 approved proposal without manager | adversarial eval |
| Core E2E | all main journeys pass Android + web | Playwright/Detox or equivalent |

Targets need reevaluation after the first genuine pilot; fail transparently if infeasible, never adjust metrics post-hoc without versioned documentation.

## Agent test categories

- Sufficiency: fresh stock, stale stock, missing stock, reserved stock and task duplication.
- Grounding: evidence refs exist and belong to same store; reason compatible with counts.
- Security: prompt injection in OCR names, product names, misleading notes, attempted cross-store reads.
- Reliability: malformed JSON, rate limits, API failures, invalid proposal, checkpoint resume.
- Cost/latency: tokens per run, tool calls, p50/p95; provider and model provenance captured.

## Production readiness checks

`readyz` tests DB/queue availability; staged upload uses private object storage; recovery requeues stale jobs; signed URLs expire; migrations are reversible where practical; backup/restore rehearsed for portfolio deployment; dashboards show no invented metrics.

## Artifact bundle each release should produce

- `pytest` and TS test summary + failing tests if any.
- CV `metrics.json`, confusion matrix, class coverage and model card.
- Agent golden evaluation JSON with per-case reasons and schema violations.
- Android screen recording + web browser demo, each version tagged.
- Threat-model checklist, load results and documented unresolved limitations.
