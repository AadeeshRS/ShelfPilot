# Minimal reproducible restart

Use this for fresh executor/reviewer sessions, context exhaustion, interrupted runs and partial failures. Do not restart the project or repeat completed work.

## Read and identify the state

1. Confirm role A/B/REVIEWER, explicit CURRENT_PHASE, absolute repository/worktree path and path lease. Read AGENTS.md, README.md, docs/00, docs/10, this planning README, 08 tracker, 09 decisions and role brief (05/06). Read the next task in 02 and its domain spec. For Phase 2 read 07.
2. Inspect status without changing files. Existing planning baseline has no Git repository, so record that condition rather than treating a failed git command as permission to initialize.

~~~powershell
Get-Location
git status --short --branch
git log -5 --oneline
git diff --stat
git diff --cached --stat
Get-FileHash -LiteralPath contracts/openapi.yaml -Algorithm SHA256
Get-ChildItem -LiteralPath docs/handoffs -Recurse -File -ErrorAction SilentlyContinue
~~~

3. Read current canonical 08 plus your own latest docs/handoffs/agent-a/** or agent-b/**. Canonical tracker is reviewer-maintained; an unmerged local DONE handoff can permit same-lane continuation with passing tests, but cannot release a cross-lane interface or phase gate.
4. Compare actual OpenAPI version/hash with approved freeze record, not just initial planning hash. Check both acknowledgements, actual fixture manifest/image hashes, current integration commit, migration head, model/data/gallery/prompt versions and unresolved decisions. Any unexplained drift blocks affected work.
5. Inspect pending changes and previous test output. Preserve unknown/other-owner changes. Never reset/clean/drop/delete/rebase another agent's work or overwrite a shared lockfile. Do not print .env/token/signed URL contents.

## Pick the next action

- Same-lane predecessor DONE with actual passing required checks and unchanged interface: next eligible task in current phase may proceed; reviewer still verifies at checkpoint/gate.
- Cross-lane dependency/interface or phase gate not VERIFIED: prepare only safe fixture-based tests/docs that do not depend on disputed behavior; record IN_PROGRESS and wait for integration release before claiming completion.
- Genuine external blocker: record exact D/CR/task ID, missing input and who can supply it; continue independent current-phase work. Do not invent rights, stock freshness, credentials, physical-device evidence or model outputs.
- Latest failed test: reproduce focused failure first in isolated environment, fix only owned code, then rerun affected tests/contract checks. An unrelated full suite is not the first recovery action.
- A WIP commit/partial file is not DONE. Inspect diff, resume from reported step and tests. If output artifacts are missing, rerun the needed test; do not infer success from a commit message.
- Gate reached: submit signed evidence request, mark own work DONE and stop future-phase implementation until explicit release. Gate failure reopens affected task/descendants; do not erase failure history.

## Restore environment safely

Use the exact tested docs/18 commands and planning/04 aliases after scaffolding. Check versions and daemon/device availability, start only the approved environment, and verify test DB/object/queue namespaces before tests. Never overwrite an existing .env.test; create private configuration from template only if absent. Test key/auth fixtures are isolated from public/staging startup.

If containers/test sessions survived interruption, inspect their state/logs and current DB/lease/outbox records. Do not launch duplicate workers or restart whole stack reflexively. Use approved bounded reconciler for stale leases/unpublished events. FAILED scans need explicit new scan; retry finalize/approval with original semantic key after auth check. No volume deletion or manual task SQL.

For ML, verify A's lease, frozen split/rights/registry hashes and safe artifact load before training/evaluation. For deployed changes, inspect migration/backups/current image digest and use documented compatible rollback/fix-forward; ask only if destructive recovery is required.

## Record the resumed checkpoint

~~~text
Resumed role/phase/task/UTC:
Worktree/branch/HEAD/dirty owned changes:
Canonical tracker revision + latest local handoff:
Approved contract/hash + fixture/model/data/prompt versions:
Current step and actual last passing/failing command:
Missing evidence/true blocker:
Next concrete action and tests:
Shared-path custody/ML lease/integration dependency:
~~~

Do not ask for a new broad prompt when the task is already assigned. Give concise progress updates, implement/test/checkpoint continuously within scope, and leave a new mandatory 08 handoff before the next interruption. This protocol supports multiple sessions; it does not promise an indefinitely running one-shot agent.

## Reviewer restart

Read both latest lane handoffs and integration diff. Reconcile task IDs/tests/commits into canonical 08, check CR/decision approvals and exclusive custody, review source/authorization/migration/evidence, reproduce relevant existing checks and mark VERIFIED only with proof. Reviewer writes plans/specifications/reports, not product code, and launches no sub-agents. Publish exact next integration/gate release so the same two CLIs resume without a fresh feature-by-feature plan.
