# Gate A contract candidate

The owner approved CR01–CR06 on 2026-12-12 UTC. The candidate is OpenAPI 3.1.0 with API version 1.1.0 in the local worktree based on `84976be09f02c2857548381bad29786fca66dcc5`. Gate A remains blocked on the D04 disposition, independent reviewer sign-off and acknowledgement of the frozen revision.

## Deliverables

- [OpenAPI](../../../contracts/openapi.yaml) preserves 22 paths and 23 operation IDs. It specifies lifecycle nulls, safe errors and idempotent replay, oriented evidence and bounded roster-free task assignment, paginated lists, store-day metrics, and deterministic approval behavior.
- [Generated TypeScript](../../../contracts/generated/typescript/schema.d.ts) includes the new field and operation types. [Contract fixtures](../../../contracts/fixtures/README.md) contain stable synthetic example IDs, request and response validation, and strict client-type checks.
- [API behavior](../../03_API_CONTRACT.md), [product permissions](../../01_PRD.md), [persistence design](../../04_DATA_MODEL.md), [agent workflow](../../06_AGENT_WORKFLOW.md) and [evidence UI requirements](../../07_UX_FLOWS.md) match the candidate. These are contract and design changes. No database migration, generated transport, runtime route or interface was added in this checkpoint.
- [Garage D04 evaluation](../../15_ADR.md#d04-amendment-for-review-2026-12-12) records the exact local-storage candidate and the disposable runtime results.

## Reproduction

Run the pinned commands in the [contract fixtures](../../../contracts/fixtures/README.md) and [TypeScript generation guide](../../../contracts/generated/typescript/README.md) from the repository root. Results on Node 24.22.3 and Python 3.12.5:

- Redocly CLI 2.88.0 validated OpenAPI 3.1 with zero warnings.
- The pinned JSON Schema validator passed 31 synthetic schema cases and four operation/header assertions.
- openapi-typescript 7.10.1 regenerated the types byte for byte. TypeScript 5.9.3 passed the strict compile check, including rejection of a note-only task patch.
- A baseline comparison found the same paths, HTTP methods and operation IDs. No auth implementation, transaction concurrency, storage integration with ShelfPilot, or app workflow was exercised by those schema checks.

| Artifact | SHA-256 |
|---|---|
| `contracts/openapi.yaml` | `d2e64d5386448fb098c406602ad4d149a80c4232c5f0ec3f489e00100a92b255` |
| `contracts/generated/typescript/schema.d.ts` | `3a528c065dcca72ab043561c41ba1e6c905d43859e0b5851408dc413d2511c3c` |

## Follow-up evidence, 2026-12-12

The owner approved the pinned Garage build for development and ephemeral CI. The OpenAPI and generated type hashes above are unchanged. The expanded example suite passed 36 cases and four operation/header checks. New cases cover complete and cropped fixture inputs and recognized and unknown products. The backend still passes 27 default tests and one real PostgreSQL integration test. The fixture and UX notes identify the camera fallback and the Phase 1 task fields supported by the contract.

For an independent review, use this handoff and the [decision register](../../planning/09_DECISIONS_AND_BLOCKERS.md). Check the permissions and state transitions, the [fixture design](../../../contracts/fixtures/README.md#phase-1-fixture-design-for-review), and the [storage disposition and dependency scan](../../15_ADR.md#d04-amendment-for-review-2026-12-12). The Grype scan outputs are in the local ignored `.venv/garage-grype` directory as `garage-scan.json` and `garage-source-scan.json`. Record the reviewer, decision, exact approved commit and contract hash, and required executor acknowledgements in the [progress tracker](../../planning/08_PROGRESS_TRACKER.md). The explicit release is for serial bootstrap within Phase 1.
