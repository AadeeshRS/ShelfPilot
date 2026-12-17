# ShelfPilot execution planning entry point

Gate A and I1 passed on frozen OpenAPI v1.1.0. The [I1 release](08_PROGRESS_TRACKER.md#i1-acceptance-and-release--2026-12-14-utc) starts P1-BE-002. Use the [identity executor prompt](../executor-prompts/P1-BE-002-identity-and-store-membership.md) and [solo implementation plan](11_REMAINING_IMPLEMENTATION_PLAN.md).

## Read and execute

1. Decisions/blockers: 09; feasibility and evidence: 01.
2. Ordered work packages: [02_MASTER_EXECUTION_PLAN.md](02_MASTER_EXECUTION_PLAN.md).
3. Ownership, graph and handshake: [03_DEPENDENCY_AND_OWNERSHIP_MATRIX.md](03_DEPENDENCY_AND_OWNERSHIP_MATRIX.md).
4. Tests, requirement coverage and gates: [04_TEST_GATES_AND_EVIDENCE.md](04_TEST_GATES_AND_EVIDENCE.md).
5. Agent A: [05_AGENT_A_EXECUTION_BRIEF.md](05_AGENT_A_EXECUTION_BRIEF.md). Agent B: [06_AGENT_B_EXECUTION_BRIEF.md](06_AGENT_B_EXECUTION_BRIEF.md).
6. Phase 2 reassignment: [07_PHASE2_HANDOFFS.md](07_PHASE2_HANDOFFS.md).
7. Canonical state and handoffs: [08_PROGRESS_TRACKER.md](08_PROGRESS_TRACKER.md).
8. Restart after interruption: [10_RESUME_INSTRUCTIONS.md](10_RESUME_INSTRUCTIONS.md).

There are three implementation phases and 23 work packages. The owner is currently the sole implementer. The lane briefs describe the original two-CLI allocation. Reviewer work covers specification, testing and review.

## Evidence labels and precedence

- **VERIFIED FROM FILES:** observed in the current specification or read-only local check.
- **VERIFIED EXTERNALLY:** supported by linked official sources checked on the review date; this does not establish rights to a particular asset.
- **PROPOSED:** paths, tasks, commands, seed IDs, defaults and change requests that executors must materialize after approval.
- **UNVERIFIED/REQUIRES CHECK:** runtime compatibility, credentials, device, rights, costs and all application results.

AGENTS.md and the master planning prompt set the work boundaries. contracts/openapi.yaml alone defines public wire shapes. Existing docs remain unchanged. Planning proposals never override it automatically. Approved changes must update the normative contract, affected specs, generated client and tests together before dependent work resumes.

## Original planning baseline, 2026-11-04

OpenAPI 3.1.0; info.version 1.0.0; SHA-256:

~~~text
1bfe3067cc62b8b1d8f08181088f0702e3a720c3582468030a85f457d6d48196
~~~

All 21 required source documents (README, AGENTS, docs/00 through docs/18), the repository master prompt and OpenAPI were read completely. No required source is absent. The original MANIFEST.json's 22 listed file hashes match; this planning addition does not update that historical manifest.

No application, migrations, model artifacts, runtime tests or Git repository existed at review. Python on this host reports 3.13.11, whereas the build target is 3.12. Git, Node and Docker executables were found; daemon health, Android SDK, Python 3.12, package-manager installation, Supabase access, GPU and device access were not verified.

Static review parsed 22 paths, 23 unique operations, 35 schemas and 184 resolvable local references. JSON Schema structural checks passed; three intended-null examples fail enum validation. This is not a complete OpenAPI conformance validator run and is not an application test.

## Historical two-CLI launch instructions

Send Agent A exactly:

> Act as ShelfPilot CLI Agent A. Read and follow docs/planning/05_AGENT_A_EXECUTION_BRIEF.md completely. CURRENT_PHASE=1. Start with read-only preflight and the acknowledgement template. Gate A is currently blocked: do not implement until the reviewer releases the approved freeze and bootstrap handoff. Then continue through your unblocked Phase 1 packages, testing and checkpointing throughout. No sub-agents.

Send Agent B exactly:

> Act as ShelfPilot CLI Agent B. Read and follow docs/planning/06_AGENT_B_EXECUTION_BRIEF.md completely. CURRENT_PHASE=1. Start with read-only preflight and the acknowledgement template. Gate A is currently blocked: do not implement until the reviewer releases the approved freeze. After release, complete the serial bootstrap, then continue through your unblocked Phase 1 packages, testing and checkpointing throughout. No sub-agents.

Refer to the [current release record](08_PROGRESS_TRACKER.md#gate-a-release-record--2026-12-12-utc) for active ownership and the next authorized work.
