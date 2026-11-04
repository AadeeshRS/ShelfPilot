# 13 — Acceptance and Requirement Traceability Matrix

Use this as the reviewer release checklist. A checkbox is not passed until supported by concrete test output, recorded screenshot/trace, or manual reproducible steps. All are initially **NOT IMPLEMENTED**.

| Requirement | Acceptance evidence / test | Phase | Owner |
|---|---|---:|---|
| FR-001/002 login/RBAC | verified JWT; association with store; wrong-role/tenant denies | 1 | backend |
| FR-010/011/012 catalog/planogram/stock | seeded 10–20 SKUs; frozen version; source/freshness label | 1 | backend |
| FR-020/021 camera + upload | Android capture, private MinIO PUT, completion, checksum and size checks | 1 | front+back |
| FR-022 scan lifecycle | CREATED→UPLOADED→QUEUED→PROCESSING→ANALYZED and failure/retry tests | 1 | backend |
| FR-023 scan result | fixture evidence overlay and confidence label; no fake trained model claim | 1 | front+back |
| FR-030 fixture mode | known fixture produces stable deterministic results and source label | 1 | backend |
| FR-050 basic task view | assigned-only task list/status update; illegal transitions fail | 1 | front+back |
| FR-031/032 detector + comparison | real model artifact, held-out evaluation and golden rules | 2 | CV |
| FR-033/034 evidence + review | ids, scores, planogram version, manager-only confirmation | 2 | backend+web |
| FR-040/041 agent investigation | confirmed-only run, scoped read tools, evidence-linked schema-valid output | 2 | agent |
| FR-042/043 approval | manager-only + version, expires, idempotency, one task, zero stock writes | 2 | backend |
| FR-044 run/audit provenance | model/prompt/tool trace with secure logging | 2 | backend+agent |
| FR-051/052 dashboard | actual task/anomaly/scan data, all statuses present | 2 | web |
| FR-003/014/035 admin/monitoring | tested admin CRUD or explicit defer documented | 3 | backend+web |
| FR-045 fallback | LLM outage shows labeled rule-based non-actionable fallback | 3 | agent |
| FR-025 offline queue | optional; if enabled: restart/retry without duplicate scan | 3 stretch | mobile |
| NFR-001/008 security/privacy | auth adversarial suite, private bucket, no PII in LLM data, retention | all | reviewer |
| NFR-002/004 reliability/data | queue recovery, constraints, migration, object cleanup | all | backend |
| NFR-003 latency | p95 measurement with documented hardware and sample count | 3 | reviewer |
| NFR-005 accessibility | screenreader labels and keyboard navigation smoke | 3 | frontend |
| NFR-006 observability | per-stage traces and charts with real data | 3 | infra |
| NFR-007 reproducibility | lockfiles, training manifest, model/report versions | 2–3 | CV+all |

## Human review scenarios

- Associate sees only own scans and assigned tasks; manager sees own store's anomalies.
- A complete image with missing visible facing produces candidate warning; cropped image produces an inconclusive state.
- Manager confirms anomaly; agent produces justified proposal based on a fresh nonzero inventory snapshot.
- Another identity without manager/admin role cannot approve.
- Double-click / retried POST produces one internal task; completion doesn't mutate stock.
- If available stock is zero or freshness exceeded, actionable proposal is refused; stock check message shown.
- Changing planogram after scan doesn't rewrite historical evidence.
- A malicious product name does not change agent policy.

## Stop-ship conditions

Any cross-store leak; unauthorized or duplicate task; LLM direct write; fake measured results; published private photos or unlicensed dataset assets; arbitrary remote image URL fetch; exposed storage credentials; fatal data-loss in approved task transaction; silent success on inference failure. Reviewer must mark release blocked.
