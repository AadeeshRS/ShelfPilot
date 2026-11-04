# Canonical progress tracker and handoff protocol

Initialized 2026-11-04 by the independent planner. **No application implementation or application tests have run.** This is the canonical reviewer-maintained state register. CLI A/B write their own append-only lane handoffs, not this file concurrently; reviewer consolidates at integration checkpoints. Same-lane DONE handoff with passing required tests permits provisional current-phase continuation while canonical state catches up. Cross-lane interfaces/phase gates require VERIFIED and explicit release.

## Freeze and release status

- CURRENT_PHASE: 1. Latest user instruction authorizes mechanical repository/setup work and a manual coding exercise; the user types application behavior. This does not approve public contract/business changes or release parallel execution.
- Baseline OpenAPI info.version: 1.0.0; SHA-256: 1bfe3067cc62b8b1d8f08181088f0702e3a720c3582468030a85f457d6d48196.
- Approved replacement version/hash/commit: PENDING. Initial baseline is not a valid freeze for coding.
- Gate A: BLOCKED (D01-D04; CR01-CR06). D10 Git initialization default executed. Gate B/C/D: NOT RUN.
- Git baseline: 1025d4d3ce0a4152a8b744a7ae70636b1ab71970. Setup checkpoint: eb5f1f97d118fd9042c828c76721dc7e5992af7a. Branch main; origin https://github.com/AadeeshRS/ShelfPilot.git. Separate worktrees unused in the single-user manual workflow. Fixture manifests/images/hashes remain NOT CREATED.
- Agent A acknowledgement / TS root custody: not active in the current manual workflow; frontend directories are reserved only.
- Agent B scope: user-authorized setup assistance only, with product code left for the user. ML lease: INACTIVE.
- Setup proof: Python 3.12.5, uv 0.12.5, locked dependency install, Ruff lint/format, mypy, package imports, TOML/YAML and PowerShell parsing passed. Application tests remain NOT RUN; main.py/test_health.py are placeholders. No app server, DB, queue, storage, model or provider started. Original static specification checks: see 01/04.

## State semantics

NOT_STARTED = no implementation; IN_PROGRESS = owned active work; BLOCKED = named prerequisite/input prevents a required step; DONE = executor reports completed scope with actual required test evidence; VERIFIED = independent reviewer accepted behavior/evidence. DONE is not a released phase gate. FAIL/PASS/NOT RUN describe test/gate results, not task states. Reopen a previously VERIFIED task as IN_PROGRESS/BLOCKED when new defects invalidate proof, preserving prior evidence/history.

## Work-package status register

Dependencies are canonical in 03 and mirrored here. Every row must eventually include an actual commit and evidence, not a planned output. Hyphens mean no commit/evidence exists, not a pass.

| Task ID | Owner | State | Dependencies | Test/evidence | Commit hash | Next step |
|---|---|---|---|---|---|---|
| P1-RV-001 | REVIEWER | BLOCKED | - | NOT RUN; no application artifacts | - | Resolve D01-D04 and CR01-CR06; full validator + acknowledgements before parallel work |
| P1-BE-001 | B | IN_PROGRESS | P1-RV-001 | Setup-only checks passed; docs/handoffs/agent-b/setup-baseline.md; app tests NOT RUN | eb5f1f97d118fd9042c828c76721dc7e5992af7a | User types START_HERE exercises; full contract/Compose/auth/storage/CI acceptance remains pending |
| P1-FE-001 | A | NOT_STARTED | P1-BE-001 | NOT RUN; no application artifacts | - | After dependencies/release, follow exact package in 02 and tests in 04 |
| P1-BE-002 | B | NOT_STARTED | P1-BE-001 | NOT RUN; no application artifacts | - | After dependencies/release, follow exact package in 02 and tests in 04 |
| P1-BE-003 | B | NOT_STARTED | P1-BE-002 | NOT RUN; no application artifacts | - | After dependencies/release, follow exact package in 02 and tests in 04 |
| P1-BE-004 | B | NOT_STARTED | P1-BE-003 | NOT RUN; no application artifacts | - | After dependencies/release, follow exact package in 02 and tests in 04 |
| P1-BE-005 | B | NOT_STARTED | P1-BE-004 | NOT RUN; no application artifacts | - | After dependencies/release, follow exact package in 02 and tests in 04 |
| P1-FE-002 | A | NOT_STARTED | P1-FE-001, P1-BE-005 | NOT RUN; no application artifacts | - | After dependencies/release, follow exact package in 02 and tests in 04 |
| P1-FE-003 | A | NOT_STARTED | P1-FE-001, P1-BE-005 | NOT RUN; no application artifacts | - | After dependencies/release, follow exact package in 02 and tests in 04 |
| P1-RV-002 | REVIEWER | NOT_STARTED | P1-FE-002, P1-FE-003, P1-BE-005 | NOT RUN; no application artifacts | - | After dependencies/release, follow exact package in 02 and tests in 04 |
| P2-CV-001 | A | NOT_STARTED | P1-RV-002 | NOT RUN; no application artifacts | - | After dependencies/release, follow exact package in 02 and tests in 04 |
| P2-CV-002 | A | NOT_STARTED | P2-CV-001 | NOT RUN; no application artifacts | - | After dependencies/release, follow exact package in 02 and tests in 04 |
| P2-BE-001 | B | NOT_STARTED | P1-RV-002 | NOT RUN; no application artifacts | - | After dependencies/release, follow exact package in 02 and tests in 04 |
| P2-BE-002 | B | NOT_STARTED | P2-BE-001 | NOT RUN; no application artifacts | - | After dependencies/release, follow exact package in 02 and tests in 04 |
| P2-BE-003 | B | NOT_STARTED | P2-BE-002 | NOT RUN; no application artifacts | - | After dependencies/release, follow exact package in 02 and tests in 04 |
| P2-BE-004 | B | NOT_STARTED | P2-CV-002, P2-BE-001, P2-BE-003 | NOT RUN; no application artifacts | - | After dependencies/release, follow exact package in 02 and tests in 04 |
| P2-FE-001 | A | NOT_STARTED | P2-CV-002, P2-BE-003, P2-BE-004 | NOT RUN; no application artifacts | - | After dependencies/release, follow exact package in 02 and tests in 04 |
| P2-RV-001 | REVIEWER | NOT_STARTED | P2-BE-004, P2-FE-001 | NOT RUN; no application artifacts | - | After dependencies/release, follow exact package in 02 and tests in 04 |
| P3-BE-001 | B | NOT_STARTED | P2-RV-001 | NOT RUN; no application artifacts | - | After dependencies/release, follow exact package in 02 and tests in 04 |
| P3-BE-002 | B | NOT_STARTED | P3-BE-001 | NOT RUN; no application artifacts | - | After dependencies/release, follow exact package in 02 and tests in 04 |
| P3-FE-001 | A | NOT_STARTED | P2-RV-001, P3-BE-002 | NOT RUN; no application artifacts | - | After dependencies/release, follow exact package in 02 and tests in 04 |
| P3-RV-001 | REVIEWER | NOT_STARTED | P3-BE-002, P3-FE-001 | NOT RUN; no application artifacts | - | After dependencies/release, follow exact package in 02 and tests in 04 |
| P3-RV-002 | REVIEWER | NOT_STARTED | P3-RV-001 | NOT RUN; no application artifacts | - | After dependencies/release, follow exact package in 02 and tests in 04 |

## Integration, acknowledgement and decision log

| Checkpoint | Required proof | Current state |
|---|---|---|
| I0 / Gate A | Decision approvals; corrected OpenAPI/hash; seed/example design; both acknowledgements | BLOCKED |
| I1 bootstrap | Pinned tools/runtime/CI; actual fixture hashes; root TS custody; reviewed bootstrap commit | NOT RUN |
| I2 reads | Protected store/catalog/task endpoints and A live identity proof | NOT RUN |
| I3 / Gate B | Private sealed PUT/outbox/fixture worker/native + web/task integrated evidence | NOT RUN |
| I4 Phase 2 lease | Gate B; rights/targets; internal model protocol hash; A ML/B worker custody | NOT RUN |
| I5 model join | Data/model/license/eval bundle; B clean worker smoke; A returns to clients | NOT RUN |
| I6 / Gate C | Actual provider/model/manager decision, no duplicate/stock mutation and measured eval | NOT RUN |
| I7 / Gate D | Staging/recovery/security/device/accessibility/performance/claims accepted | NOT RUN |

Record each future release: UTC time, reviewer/owner, task IDs, exact contract/commit/hash, accepted test output, remaining limits and authorized next tasks/phase. A missing decision is never accepted by timeout. Canonical decisions are in 09.

## Mandatory implementation handoff

Proposed paths: docs/handoffs/agent-a/TASK_ID-UTC.md and agent-b equivalent. Each handoff is immutable/append-only; corrections reference the prior record. Link actual evidence under owned evidence paths or approved private artifact store. Avoid secret URLs/tokens/photo bytes.

~~~text
TASK ID / CURRENT_PHASE / OWNER:
STATE: IN_PROGRESS | BLOCKED | DONE
UTC date; worktree/branch; parent/base and checkpoint commit:
SUMMARY: behavior delivered and why
FILES CHANGED: exact paths, including shared custody approval
ASSUMPTIONS / DECISIONS: IDs; reversible defaults; unresolved blockers
PUBLIC CONTRACT: none | approved CR + version/hash + regenerated client hash
SCHEMA / MIGRATIONS: revision, constraints/grants, seed changes; commands/results
INTERFACES / FIXTURES: versions/IDs/hash; model/gallery/split/prompt provenance
TESTS ACTUALLY RUN:
  command; cwd/environment/tool versions; exit; observed counts/results
TESTS NOT RUN / FAILURES: exact reason and impact; never silently omitted
SECURITY / AUTHORIZATION: roles, UUID substitutions, storage/grants/negative checks
EVIDENCE: logs/JSON/XML/screens/recording/model report; actual artifact references
LIMITATIONS / KNOWN ISSUES / TRUE BLOCKERS:
FAILURE RECOVERY / ROLLBACK / SAFE RETRY:
EXACT REPRODUCTION COMMANDS:
NEXT TASK / DEPENDENCIES / SHARED PATH OR ML LEASE:
REVIEWER: accepted/rejected, UTC, VERIFIED state and release scope
~~~

## Checkpoint and continuation rules

Commit after a coherent passing vertical slice. If interrupted, preserve owned WIP with task/failed-test/next-step evidence; never reset/delete another lane's files. Same-owner task continuation needs actual tests, stable interfaces and current-phase authorization, not a new broad prompt. Cross-lane reviewer checkpoints are I1/I2/I3/I4/I5/I6/I7, with fixes assigned to the owning CLI. A context-window restart reads this register AND the latest own-lane handoff per 10; it does not replay completed implementation.

## Planning-only completion record

The 11 planning Markdown deliverables are documentation artifacts, not task implementation. Original source specs/OpenAPI remain unchanged. Static plan-verification results belong in 04; application gates above remain blocked/not run regardless of plan completeness.


## Manual setup handoff (2026-11-04)

The latest user explicitly requested repository initialization, necessary folders and setup files, while retaining manual authorship of application code. That request supersedes the earlier planning-only/mechanical-setup restriction for this narrow setup task. See ../../START_HERE.md and ../handoffs/agent-b/setup-baseline.md. The full P1-BE-001 package and all phase gates remain incomplete; setup checks are not application acceptance.
