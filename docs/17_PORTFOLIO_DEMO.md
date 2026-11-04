# 17 — Portfolio / Interview Demonstration Plan

## Demo objective

Prove breadth through one reliable path: mobile computer vision capture → server inference/recognition → deterministic shelf discrepancy → auditable AI investigation → manager approval → task tracking.

## One 3–5 minute demo script

1. **Context (20s):** show a small physical/printed shelf of 10–20 consented demo products and its planogram.
2. **Mobile capture (40s):** select shelf, capture image, submit, show real upload progress.
3. **Evidence (50s):** view boxes/SKU predictions, predicted visible facing gap, confidence and a clear caveat on occlusion.
4. **Dashboard (30s):** manager opens anomaly and confirms it with evidence.
5. **Agent (45s):** show read-only tool citations to planogram and inventory, then candidate task proposal.
6. **Approval (40s):** manager approves and one task is created; repeat request to show idempotency.
7. **Failure case (35s):** cropped shelf or stale stock yields inconclusive/no auto-task; demonstrate safe refusal.
8. **Engineering evidence (30s):** architecture, tests, model eval, p95 and cost report with truthful measurements.

## Public repository should include

- High-level README, setup instructions and licensing matrix.
- Architecture diagram, API contract, ERD, ADRs and threat model.
- Permission-cleared demo images and planogram; never real secrets or unlicensed assets.
- Actual CI status and reproducible integration tests; versioned model card/evaluation.
- Video/demo GIF and screenshots of Android + web.
- Baselines, ablations, failure gallery, model and agent evaluation results with data provenance.

## Resume bullets (templates only — fill after implementation)

- "Built **ShelfPilot**, a React Native and Next.js retail inspection platform integrating a versioned product detector, SKU recognition and FastAPI workflows to identify shelf-facing discrepancies across **[N]** evaluation scans."
- "Designed a human-in-the-loop LangGraph investigation workflow with scoped read-only tools, evidence provenance and atomic manager approval; achieved **[X]** policy-compliant proposals on **[N]** scenario tests with **[0/actual]** duplicate task creations."
- "Containerized and deployed an asynchronous scan-processing pipeline using PostgreSQL, Redis and object storage; measured **[X]s** p95 processing latency and **[Y]%** high-confidence alert precision on a documented held-out set."

Do not insert placeholders as numeric accomplishments or claim zero failures without evaluated proof.

## Interview questions to prepare

- Why detection and SKU recognition must be separate (SKU-110K is single class)?
- What exactly does a photo measure, and why is it not inventory truth?
- Why is the LLM read-only, and how do approvals avoid duplicate writes?
- How is product recognition calibrated for unknown packages and packaging changes?
- How is cross-store/tenant authorization enforced and tested?
- What happens if worker crashes after dequeuing? If the LLM is unavailable?
- Why server inference before on-device? What is the parity/evaluation plan?
- How did you isolate train/test imagery by capture session?
- What would change for 1,000 stores and 100k SKUs?

## Product limitations to state openly

Controlled demo shelf and limited SKU set; constrained camera angle/coverage; inventory snapshots may be manual/synthetic; incomplete view abstains; no automated ordering or guaranteed production-scale accuracy; dataset/model rights determine public sharing options.
