# ShelfPilot — AI-Powered Retail Shelf Operations

**Version:** Planning specification v1.0 (2026-11-04)  
**Status:** Phase 1 local fixture demo is in Gate B review handoff. Start with the [local walkthrough](docs/18_LOCAL_DEVELOPMENT.md#phase-1-fixture-walkthrough) and [Gate B evidence](docs/handoffs/agent-b/P1-RV-002-Gate-B-2026-12-14.md).

**Audience:** Product owner, independent reviewer/orchestrator, mobile/web agents, backend agent, CV/ML agent.

ShelfPilot allows a store associate to scan a shelf with an Android phone, compares observed products to a planogram, surfaces evidence-backed discrepancies, and helps a store manager approve internal restocking tasks. A web dashboard exposes scans, alerts, tasks, and operational metrics. The AI agent is a *bounded assistant*, not an autonomous inventory writer.

## Read in this order

1. [Local infrastructure](infra/README.md): PostgreSQL setup and integration checks.
2. [`docs/00_PROJECT_CHARTER.md`](docs/00_PROJECT_CHARTER.md): product position, assumptions, decisions.
3. [`docs/01_PRD.md`](docs/01_PRD.md): roles, use cases, features, scope, acceptance conditions.
4. [`docs/02_ARCHITECTURE.md`](docs/02_ARCHITECTURE.md): system structure and sequence diagrams.
5. [`docs/03_API_CONTRACT.md`](docs/03_API_CONTRACT.md) and [`contracts/openapi.yaml`](contracts/openapi.yaml): source-of-truth API surface.
6. [`docs/04_DATA_MODEL.md`](docs/04_DATA_MODEL.md): database ownership and entity relationships.
7. [`docs/05_CV_ML_SPEC.md`](docs/05_CV_ML_SPEC.md): data, model pipeline, uncertainty, and evaluation.
8. [`docs/06_AGENT_WORKFLOW.md`](docs/06_AGENT_WORKFLOW.md): LangGraph, tool permissions, approval.
9. [`docs/07_UX_FLOWS.md`](docs/07_UX_FLOWS.md): screen inventory and UI states.
10. [`docs/08_SECURITY_PRIVACY.md`](docs/08_SECURITY_PRIVACY.md): threat model, tenancy, image handling.
11. [`docs/09_TEST_AND_EVALUATION.md`](docs/09_TEST_AND_EVALUATION.md): tests, thresholds, guardrails.
12. [`docs/10_DELIVERY_PLAN.md`](docs/10_DELIVERY_PLAN.md): three implementation phases and gates.
13. [`docs/11_INFRA_OPERATIONS.md`](docs/11_INFRA_OPERATIONS.md): environments and deployment.
14. [`docs/12_MULTI_AGENT_PLAYBOOK.md`](docs/12_MULTI_AGENT_PLAYBOOK.md): agent responsibilities, handoffs and prompts.
15. [`docs/13_ACCEPTANCE_MATRIX.md`](docs/13_ACCEPTANCE_MATRIX.md): traceability / done criteria.
16. [`docs/14_DATA_LICENSES_AND_SOURCES.md`](docs/14_DATA_LICENSES_AND_SOURCES.md): dataset and license caveats.
17. [`docs/15_ADR.md`](docs/15_ADR.md): accepted / deferred architecture decisions.
18. [`docs/16_PRODUCT_BACKLOG.md`](docs/16_PRODUCT_BACKLOG.md): implementation-ready work items.
19. [`docs/17_PORTFOLIO_DEMO.md`](docs/17_PORTFOLIO_DEMO.md): reproducible demo and eventual resume evidence.
20. [`docs/18_LOCAL_DEVELOPMENT.md`](docs/18_LOCAL_DEVELOPMENT.md): proposed bootstrap and environment contracts.

## Run the API locally

From the repository root, use PowerShell with Python 3.12 and uv 0.12.5.

~~~powershell
.\scripts\setup.ps1
.\scripts\check.ps1
.\scripts\dev-api.ps1
~~~

The liveness probe is at `http://127.0.0.1:8000/healthz`.

## Fixed v1 vocabulary

- **Tenant**: one retail organization; **store**: retail location owned by a tenant; **shelf**: physical scan target.
- **SKU**: one catalog product identity. **Facing**: one visible front-facing unit; not equal to total stock on hand.
- **Planogram**: expected visible facings by shelf slot. **Observation**: machine evidence from a scan.
- **Anomaly**: a *potential* difference between observed and expected visible facings. It is **not** proof of backroom stockout.
- **Inventory snapshot**: stored inventory numbers supplied by a mock/manual system in v1; not inferred from the photo.
- **Restock task**: internal work item created *only after manager approval*, not a supplier purchase order.

## Versioning policy

This document pack is an initial build specification, **not evidence that the app, models, or benchmarks already exist**. Decisions and threshold targets are *proposed acceptance targets*, not measured results. Open issues are identified as such.

If a change affects the API, permissions, task state or schema, update the contract and dependent docs in the same change and request reviewer approval. See `docs/12_MULTI_AGENT_PLAYBOOK.md`.
