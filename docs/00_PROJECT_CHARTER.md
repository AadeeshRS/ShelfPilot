# 00 — Project Charter and Locked Assumptions

## One-sentence product definition

ShelfPilot is a store-operations tool that turns shelf photos into **reviewable evidence of planogram discrepancies** and **manager-approved internal restocking tasks**.

## User and business problem

Store employees manually inspect shelves, report missing visible facings, and coordinate replenishment. Counting and reporting are slow; mistakes create incorrect tasks. ShelfPilot accelerates inspections without pretending a single photograph reveals accurate warehouse inventory.

## Personas

- **Associate**: scans assigned shelves, sees machine observations, reviews own scans, performs assigned tasks.
- **Manager**: confirms/dismisses anomalies, approves/rejects task proposals, assigns/monitors tasks, views store-level metrics.
- **Tenant admin**: manages stores/users, catalog, shelves, planograms, initial/manual inventory snapshots, policy configuration.

## Target demo context

- One sample tenant and store, with a path to multiple stores via strict tenant/store scoping.
- 10–20 distinctive and permission-cleared products; 2–4 shelves, 1–3 rows per shelf.
- Android-first camera capture; stable network for Phase 1/2; offline capture queue is later scope.
- Manager web dashboard; associate mobile app; test identities in separate roles.
- Product catalogs and inventory are seeded or manually imported as **demo data**. Never represent them as a live POS integration.

## V1 outcomes

1. Associate can identify a shelf, capture a photo, upload it, and inspect scan processing status.
2. System returns product detections/recognitions, coverage status and candidate planogram anomalies with evidence.
3. Manager can verify observations and start an AI investigation of selected anomalies.
4. Agent can read scoped catalog, planogram, inventory snapshot and evidence, then produce an evidence-linked proposal with uncertainty.
5. Manager can approve/reject; approval deterministically creates an internal task; associate can mark progress.
6. Dashboard shows activity, open anomalies, task states, scan latency and error metrics.

## Explicit exclusions from v1

- Automatic purchase orders or vendor transactions.
- Autonomous modification of on-hand inventory and procurement records.
- Fully reliable recognition of arbitrary retail SKUs, expiry dates, real-time video, or cash-register integration.
- Full 3D shelf localization, perfect planogram geometries, multi-camera tracking, automatic product price verification.
- iOS release, offline inference, full background sync, and fully on-device CV in the first release.
- Fine-tuning a vision-language model from scratch; unrestricted web browsing by agents.

## Success is measured, not asserted

Primary: end-to-end reviewable scan-to-task flow; no unauthorized or duplicate tasks. Secondary: product-level identification metrics on a held-out set, real-device capture latency, per-stage runtime, use of fallback/uncertain state. Targets in `09_TEST_AND_EVALUATION.md` are goals, not results.

## Open questions requiring owner/reviewer sign-off before phase 2

- Exact demo SKU set and image collection rights; image labeling strategy and holdout splits.
- Availability of an Android test device and GPU/cloud training budget.
- Real-world shelf layout variability; one controlled viewing angle or multiple.
- External paid LLM/embedding choice (must be a provider-agnostic adapter).
- Dataset rights for public weights and demonstration screenshots.

## Principles

Evidence over claims; risk-calibrated uncertainty; human control over mutations; vertical slices; reproducibility; transparent provenance; simple modular monolith before unnecessary services.
