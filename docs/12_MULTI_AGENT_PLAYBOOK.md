# 12 — Multi-Agent Collaboration Playbook

## Roles (enforced)

- **Reviewer / orchestrator:** independent Extra-High planning/review context. Creates prompts, resolves decisions, runs acceptance and checks evidence. **Does not write implementation code** and spawns **no sub-agents**.
- **CLI Agent A — Frontend:** owns `apps/mobile/`, `apps/web/`, generated `contracts` TypeScript client, UI tests. May not alter API/database definitions unilaterally.
- **CLI Agent B — Backend:** owns `services/api/`, `services/worker/` infrastructure, `infra/`, migrations, API tests. May not redefine public wire shapes without contract PR.
- **ML implementer:** assigned later, owns `ml/` and inference adapter internals; does not redefine business anomaly semantics.
- **Product owner:** accepts scope and priorities and signs off on licensing and demo assets.

## Pre-parallelization handshake

Reviewer sends both agents the same documents: `AGENTS.md`, charter, PRD, architecture, API contract/OpenAPI, data model, UX, security, Phase 1 plan. Both agents must acknowledge in writing:

1. Exact endpoint names, schema and enums; HTTP error envelope and idempotency header.
2. Authentication method, store scope, role matrix and which test identity to use.
3. Scan status lifecycle; fixture result payload; use of `fixture` provenance.
4. Owner boundaries and no unauthorized changes.
5. Contract freeze version/hash, expected seed store/SKU identifiers, acceptance suite.

Only then begin parallel code. On disagreement, reviewer chooses one contract revision and distributes it to both agents.

## Worktree / branch strategy

- `main`: release / reviewed contract.
- `contract/v1`: change PRs owned by reviewer before code implementation.
- `feat/mobile-web-phase1`: frontend agent, separate worktree.
- `feat/backend-phase1`: backend agent, separate worktree.
- `feat/cv-phase2`, `feat/agent-phase2`: later assigned one-at-a-time or independent compatible lanes.

Keep generated SDK synchronized to OpenAPI; do not manually patch generated code. CI tests convergence when branches merge.

## Handoff required format

```
TASK / PHASE:
SUMMARY:
FILES CHANGED:
PUBLIC CONTRACT CHANGES: none | detail + approval link
DB MIGRATIONS:
TESTS ACTUALLY RUN (command + result):
UI / API EVIDENCE:
KNOWN LIMITATIONS:
NEXT DEPENDENCIES:
```

## Reviewer gates

- **Gate A (contract):** OpenAPI parses, enums match docs, seed fixtures and role rules agree.
- **Gate B (Phase 1):** API integration tests and mobile/web fixture demo; no cross-store access.
- **Gate C (Phase 2):** real model provenance, evaluation report, agent scenarios, no unauthorized writes, duplicate approval test.
- **Gate D (Phase 3):** deployability, ops, access control, real-device demo, accurate measured metrics.

## Ready-to-use master prompt for independent reviewer

> Act only as ShelfPilot independent architect/reviewer and prompt orchestrator. Read README.md, AGENTS.md, docs/01_PRD.md, docs/02_ARCHITECTURE.md, docs/03_API_CONTRACT.md, contracts/openapi.yaml, docs/04_DATA_MODEL.md and docs/10_DELIVERY_PLAN.md. Do not code, create no sub-agents. Verify contract consistency and issue two clearly bounded execution prompts: one for the mobile/web CLI agent and one for the backend CLI agent. Require contract acknowledgement from both before parallel work. Split execution into only the three documented phases. Review implementation evidence and request changes as necessary. Protect scope and security guarantees.

## Phase 1 prompt for frontend CLI agent

> You own apps/mobile and apps/web only. Read AGENTS.md and docs/07_UX_FLOWS.md plus PRD, OpenAPI and security. Build Android-first Expo development-build app and Next.js dashboard with typed generated client. Implement log-in/store/shelf/camera/photo review/upload/status/result and web scans/anomaly/task read-only screens. Use deterministic fixture scenario. Implement loading/error/empty states and accessible labels. Do not alter API contract or assume LLM/CV exists. Provide tests, screenshots and evidence. Stop if contract drift is needed; escalate to reviewer.

## Phase 1 prompt for backend CLI agent

> You own services/api, services/worker and infra. Read AGENTS.md, PRD, architecture, OpenAPI, data model, security and delivery plan. Implement JWT validation, store-scoped RBAC, migrations/seed demo data, private image upload flow, RQ queued scan processing, deterministic fixture adapter, versioned anomaly and task read/list API, outbox/idempotency and contract tests. Agent approvals and real inference are Phase 2: do not implement them yet. Do not alter OpenAPI unilaterally. Provide reproducible setup commands, tests and migration evidence.

## Phase 2 assignment prompt for CV agent

> Own ml/ and CV inference adapter; preserve normalized detection and scan-result contracts. Produce a permission-cleared dataset manifest for 10–20 SKUs, leakage-resistant splits, localization+recognition baselines, unknown handling, image quality gating, deterministic planogram comparison, model card and evaluation report. Do not claim SKU-110K provides SKU labels or use research-only assets commercially. Communicate actual metrics, errors and limitations; no invented accuracy numbers.

## Phase 2 assignment prompt for agent/backend agent

> Implement only the bounded LangGraph workflow described in docs/06_AGENT_WORKFLOW.md, with read-only scoped tools, persistence, schema validation, stale/unknown inventory abstention, complete audit, approval transaction with optimistic version + idempotency, and exactly one internal task. No arbitrary writes, vendor orders, or autonomous approval. Supply 30-case offline evaluation, failure traces and authorization tests.

## Conflict resolution

Only reviewer edits contract in a dedicated PR after explaining user-visible effect, schema migration impact, test changes and phased integration. Agent cannot "fix" incompatibility by inventing an endpoint. Merge order: contract -> backend API -> generated client -> UI/worker. Run integration after every merge.
