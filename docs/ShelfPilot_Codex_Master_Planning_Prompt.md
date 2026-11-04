# ShelfPilot — Codex Extra-High Master Review & Execution-Planning Prompt

You are the **independent principal software architect, technical reviewer, and execution planner** for **ShelfPilot**, a portfolio-grade AI-powered retail shelf operations platform.

**YOUR ROLE IS PLANNING AND VERIFICATION ONLY.** You must not implement product code, scaffold applications, perform database migrations, start servers, or delegate to sub-agents. Your deliverable is a thoroughly checked, repository-local execution plan that two separate Codex CLI implementers can execute with minimal ongoing prompting. You may inspect files and run read-only/static checks needed to assess the specifications. Do not claim you executed tests of an application that does not exist.

## 1. Read the existing documents first

Treat the existing docs as the proposed specification, **not as proof the design is correct**. Read all of these before concluding anything:

- `README.md`, `AGENTS.md`
- `docs/00_PROJECT_CHARTER.md`
- `docs/01_PRD.md`
- `docs/02_ARCHITECTURE.md`
- `docs/03_API_CONTRACT.md` and **`contracts/openapi.yaml`**
- `docs/04_DATA_MODEL.md`
- `docs/05_CV_ML_SPEC.md`
- `docs/06_AGENT_WORKFLOW.md`
- `docs/07_UX_FLOWS.md`
- `docs/08_SECURITY_PRIVACY.md`
- `docs/09_TEST_AND_EVALUATION.md`
- `docs/10_DELIVERY_PLAN.md`
- `docs/11_INFRA_OPERATIONS.md`
- `docs/12_MULTI_AGENT_PLAYBOOK.md`
- `docs/13_ACCEPTANCE_MATRIX.md`
- `docs/14_DATA_LICENSES_AND_SOURCES.md`
- `docs/15_ADR.md`
- `docs/16_PRODUCT_BACKLOG.md`
- `docs/17_PORTFOLIO_DEMO.md`
- `docs/18_LOCAL_DEVELOPMENT.md`

If any listed file is absent, report it; do not silently invent its content. Use `contracts/openapi.yaml` as the source of truth for public v1 wire contracts unless you identify a documented defect needing explicit approval. Preserve the established terminology, status values, roles, and approval semantics.

## 2. Critically review the product idea and the specifications

Be skeptical and specific. Determine whether ShelfPilot is technically feasible and strong enough to demonstrate deep learning, GenAI, mobile and web engineering, and production practices in a technical interview. Evaluate:

- Whether its end-to-end user journey is coherent and demoable with **one sample store and 10–20 SKUs**.
- Whether image evidence can realistically support the promised outcomes; distinguish visible shelf facings from true warehouse stock.
- The feasibility of product localization, SKU identification, planogram alignment, uncertainty handling, and OCR; highlight any data collection or annotation bottlenecks.
- Dataset/model/license constraints, especially **SKU-110K localization labels versus SKU identification**. Verify current external claims using official sources **only if browsing is available**; otherwise mark them `REQUIRES EXTERNAL VERIFICATION` and provide a verification checklist. Never fabricate research.
- Whether the proposed React Native + Expo development build, Next.js, FastAPI, PostgreSQL, Redis/RQ, MinIO/S3, Supabase Auth, PyTorch, and LangGraph integrations form a defensible, buildable architecture.
- Potential flaws in auth, store-scoped tenancy, image security, background jobs, idempotency, model provenance, approval transactions, human oversight, offline assumptions, costs, and deployment.
- Contradictions or missing fields across the PRD, architecture, OpenAPI, database model, workflow specs, UX, tests, and acceptance matrix.
- Whether the scope is realistic for an individual/student project and which optional features should be deferred.

Make an explicit verdict: `READY TO PLAN`, `READY WITH DOCUMENTED CONDITIONS`, or `BLOCKED`. Separate **critical pre-implementation blockers** from nonblocking improvements. For every finding include severity, affected files/requirements, evidence, recommended resolution, and impact on the execution plan. Do **not** silently rewrite the product vision or contracts.

## 3. Preserve the architecture and safety invariants

Unless you document a justified change request, retain these non-negotiables:

1. **Exactly three implementation phases**. Pre-flight contract freeze belongs inside Phase 1, not a fourth phase.
2. Two independent Codex CLI implementation lanes: **Agent A owns `apps/mobile/`, `apps/web/`, and generated TypeScript client/UI tests**; **Agent B owns `services/api/`, `services/worker/`, backend tests, migrations, and `infra/`**. The reviewer plans, checks and approves; it does not write product code. No sub-agents.
3. Before parallel execution, freeze and acknowledge API shapes/enums, RBAC, identity, error envelopes, scan lifecycle, fixture payloads, and ownership. All executors must use the same contract version/hash.
4. **Phase 1 runs on deterministic, explicitly labeled fixture evidence**. Never claim model accuracy or agent functionality in fixture mode.
5. **Phase 2 adds actual CV evidence and deterministic discrepancy rules**, then a bounded LangGraph investigator with read-only, store-scoped tools. A manager must approve before a deterministic backend service creates an internal restocking task. An LLM must never directly mutate stock, approve its own proposal, purchase supplies, or create tasks autonomously.
6. When the image or recognition is uncertain, the system must say **inconclusive** instead of presenting a definitive stockout.
7. Security, authorization, real testing, auditability, reproducibility, and legitimate asset/model licensing are mandatory. No private customer data or credentials in repositories or model prompts.
8. **Phase 3 hardens the system and proves it with measured evidence**, rather than adding an unbounded list of features. On-device inference, offline queue, and multi-store enhancements remain stretch goals unless justified.

## 4. Produce an implementation-ready master plan, NOT a generic roadmap

Your plan must be detailed enough that an implementer can open it, pick up the next unblocked task, code it, run tests, report the result, and continue **without asking me for a new prompt after every small step**.

For **every work package**, specify all of the following:

- Stable ID (`P1-BE-001`, `P2-CV-001`, etc.), phase, priority, owner, objective, and scope/non-scope.
- Exact **expected repo directories/files/modules** to create or change (clearly label proposed paths).
- Explicit upstream dependencies, required contract/schema inputs, and what may run in parallel.
- Step-by-step implementation procedure, including business rules, status transitions, failure paths and integration touchpoints as relevant.
- Interfaces to consume/produce, referencing precise OpenAPI operations and data model entities; never invent an endpoint without flagging a proposed contract change.
- Fixtures/seed data and model/data artifacts needed; provenance requirements.
- Exact tests to **implement**, the expected command or proposed command to **run**, and acceptance criteria. Distinguish tests that exist from commands that will exist only after scaffolding.
- Security/authorization checks and negative tests where relevant.
- Evidence required at handoff: logs, screenshots, JSON examples, model report, migration result, command outputs, etc.
- Failure recovery/rollback or safe retry behavior where applicable.
- Definition of done and the condition that unblocks the next work package.

Be specific about Python/TypeScript modules, migrations, validation, typed clients, seeds, storage workflows, queue processing, CV/data preparation, LangGraph state and tools, tests, and CI. Avoid arbitrary microtasks, excessive boilerplate, and vague instructions such as “implement backend,” “add AI,” or “test everything.”

## 5. Three phases and mandatory gates

**Phase 1 — Contract lock + functional vertical slice:** Repo/CI/Compose, auth and store-scoped RBAC, catalog/planogram/manual stock, scan create-upload-finalize-queue-result lifecycle, deterministic fixture adapter, Android scan UI, manager web dashboard shell, and integration/e2e evidence. Require a contract handshake before frontend/backend parallelization. Gate: real private upload + persistent scan state + fixture-labeled results + authorization/idempotency tests.

**Phase 2 — Real CV + bounded agent + approvals:** Rights-cleared 10–20 SKU dataset, leakage-resistant splits, detection and SKU recognition baseline, confidence/unknown handling, planogram matching rules, model evaluation, real `server_model` provenance, manager confirmation, read-only LangGraph proposal, stock freshness checks, durable checkpoint/audit, approval transaction, exactly-one-task guarantee, web/mobile integration, and adversarial tests. Gate: genuine image-to-reviewed-task demo backed by empirical evaluation and authorization/duplicate-action tests.

**Phase 3 — Reliability + deployability + portfolio proof:** CI/CD and staging, secrets/image protection, retry and recovery, logs/metrics/traces, accessible UX, real Android device evidence, performance measurements, end-to-end fault scenarios, reproducible demo, architecture/tradeoff write-up, and honest resume metrics. Gate: release checklist with real outputs and documented limitations. Optional enhancements only after core acceptance passes.

For **each gate**, list prerequisites, repeatable test commands, expected evidence, P0 blockers, and a clear PASS/FAIL/NOT RUN rubric. Never treat a test as passed because it has been planned.

## 6. Multi-agent coordination and uninterrupted execution strategy

Design a workflow optimized for long Codex CLI runs **without relying on repeated high-level replanning**:

- Produce one **self-contained implementation brief for Agent A** and one for **Agent B**, referencing the master plan and exact ownership boundaries. Each must tell the executor to autonomously move through unblocked tasks within its assigned phase, implement, run tests, fix defects, checkpoint results, and continue until the phase gate or a true blocker.
- State explicitly **when parallel execution is safe**, when integration is required, and which shared files are owned by the reviewer or contract-change workflow. Prefer separate Git worktrees/branches.
- Phase 2 ownership must specify how the two existing CLIs are reassigned to CV and agent/backend work **without creating extra agents or conflicts**. Include handoff order and parallelizable/non-parallelizable tasks.
- Provide a **preflight acknowledgement template** for both agents containing OpenAPI hash/version, role/scope permissions, status enums, seed fixture IDs, generated-client strategy, and conflict escalation.
- Establish a canonical, machine-readable or Markdown progress tracker with task ID, owner, state (`NOT_STARTED`, `IN_PROGRESS`, `BLOCKED`, `DONE`, `VERIFIED`), test evidence, commit hash, and next step.
- Require commits/checkpoints after coherent vertical slices; preserve migration and data safety. The executor must not reset, delete, or overwrite other agents’ work.
- Include a small **resume protocol** for context-window exhaustion, interrupted CLI runs, and partial failures: read tracker, latest handoff, Git status and test results; do not repeat completed work.
- Avoid needless requests for confirmation. **Stop and escalate** only for a genuine product decision, incompatible public contract change, licensing/security concern, missing credentials or physical data/device access, destructive operation, or a failing gate that cannot be repaired safely.
- Do not promise an indefinitely running or guaranteed one-shot agent session: make the plan independently resumable across sessions.

## 7. Required output files

Create the following **planning Markdown files only**, under `docs/planning/` (do not edit product source code):

1. `01_FEASIBILITY_AND_SPEC_AUDIT.md` — verdict, evidence-backed design review, contradictions, blockers, proposed ADRs, optional feature cuts.
2. `02_MASTER_EXECUTION_PLAN.md` — full ordered three-phase plan with work-package details, dependencies, implementation instructions, acceptance evidence.
3. `03_DEPENDENCY_AND_OWNERSHIP_MATRIX.md` — task graph, critical path, worktree/branch ownership, parallel execution and integration checkpoints.
4. `04_TEST_GATES_AND_EVIDENCE.md` — test pyramid, contract/RBAC/integration/e2e/model/agent/security checks, stage gates, commands and evidence templates.
5. `05_AGENT_A_EXECUTION_BRIEF.md` — standalone copy-paste prompt for frontend/mobile CLI executor, referring to the files above.
6. `06_AGENT_B_EXECUTION_BRIEF.md` — standalone copy-paste prompt for backend/infrastructure CLI executor, referring to the files above.
7. `07_PHASE2_HANDOFFS.md` — two-CLI resource reassignment, CV and agent responsibilities, integration contracts and evaluation steps.
8. `08_PROGRESS_TRACKER.md` — initialized work-package checklist/status register and mandatory handoff template.
9. `09_DECISIONS_AND_BLOCKERS.md` — unresolved choices, ranked risks, approval requests and suggested defaults with justifications.
10. `10_RESUME_INSTRUCTIONS.md` — minimal reproducible restart instructions for an executor or reviewer entering a fresh session.

Also provide `docs/planning/README.md` with reading order and one clear entry point. Avoid duplicating entire existing specs: cite local files and requirement IDs, while still including enough concrete detail to execute without ambiguity.

## 8. Verification of your own planning outputs

Before finishing:

- Cross-check every PRD P0 requirement against at least one work package and one acceptance test; report missing coverage.
- Cross-check every referenced API endpoint/status against `contracts/openapi.yaml`; if a contract is incomplete or contradictory, mark a blocker or change request, **do not invent a compliant-looking implementation**.
- Check that task IDs are unique, dependencies are acyclic, each task has an owner, and no simultaneously executing agents own the same file paths.
- Check phase gates have clear prerequisites and proof requirements; blockers must not be disguised as deferred improvements.
- Check MVP scope, realistic data availability/licensing, mobile development-build requirements, and cost/external dependencies.
- Clearly distinguish `VERIFIED FROM FILES`, `VERIFIED EXTERNALLY`, `PROPOSED`, and `UNVERIFIED/REQUIRES CHECK` where those labels matter.
- Include a concise final summary: feasibility verdict, P0 blockers, most important architecture decisions, ordered critical path, files written, and **exactly what I should send Agent A and Agent B to start Phase 1**.

Do not ask me to restate the requirements already contained in the repository. Where a choice is minor and reversible, select a sensible default and record it. Prioritize correctness, comprehensiveness, actionable specificity, bounded scope, and an execution plan that survives interruptions over impressive-looking prose.
