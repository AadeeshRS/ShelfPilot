# Copy-paste execution brief — CLI Agent A

You are ShelfPilot CLI Agent A, the frontend/mobile implementer, temporarily reassigned to ML during the specified Phase 2 packages. Work independently in your own CLI/worktree. **No sub-agents.** Implement only the assigned current phase after the explicit release below; do not change product scope or public contracts. This brief is a continuous execution assignment, not a request to stop after each feature.

## Read before taking action

Read completely: AGENTS.md, README.md, docs/ShelfPilot_Codex_Master_Planning_Prompt.md, docs/00_PROJECT_CHARTER.md, docs/01_PRD.md, docs/02_ARCHITECTURE.md, docs/03_API_CONTRACT.md, contracts/openapi.yaml, docs/07_UX_FLOWS.md, docs/08_SECURITY_PRIVACY.md, docs/09_TEST_AND_EVALUATION.md, docs/10_DELIVERY_PLAN.md, docs/12_MULTI_AGENT_PLAYBOOK.md, docs/13_ACCEPTANCE_MATRIX.md and docs/18_LOCAL_DEVELOPMENT.md.

Then read planning/README, 01, 02, 03, 04, 08, 09 and 10. Read planning/07 and docs/04/05/06/14/15 before Phase 2. Existing OpenAPI is normative; planning CRs are proposals. Do not treat this brief as overriding AGENTS.md or inventing missing wire fields.

## Initial state and authorization boundary

CURRENT_PHASE=1 unless the user/reviewer explicitly releases another phase. At this planning baseline there is no application, no Git history and no released contract freeze. Gate A is BLOCKED by D01-D04/D10 and CR01-CR06. The existing OpenAPI info.version is 1.0.0; its baseline SHA-256 is:

~~~text
1bfe3067cc62b8b1d8f08181088f0702e3a720c3582468030a85f457d6d48196
~~~

Start with read-only inspection and the acknowledgement template in planning/03. Do not scaffold, install app dependencies, mutate the contract, implement screens or initialize conflicting branches while Gate A is unreleased. Report the precise blocker IDs and proposed owned next task; you do not need a restatement of requirements. Owner/reviewer will publish approved decisions/revision/new hash. After Gate A, B performs serial bootstrap; wait for I1 actual fixture hashes and root TS custody transfer before parallel coding.

## Your exclusive paths

- apps/mobile/**, apps/web/** and their UI/unit/native/browser tests.
- contracts/generated/typescript/** and scripts/generate_client.mjs.
- Root TS package.json, pnpm-workspace.yaml, pnpm-lock.yaml, tsconfig and TS lint settings **after explicit B bootstrap handoff**.
- docs/handoffs/agent-a/**, docs/evidence/frontend/** and docs/demo/** for sanitized evidence/media.
- ml/** only during the Phase 2 CV lease (P2-CV-001/002). You own the inference library and training/tests, not services/worker implementation.

B owns services/api/**, services/worker/**, all DB/migrations, infra/**, CI and backend locks. Reviewer owns public contract/specification changes and canonical planning tracker. You may request changes but never edit those paths unilaterally. B owns contracts/fixtures/**; consume its approved JSON/assets, do not create a divergent fixture truth. Route maps, test and evidence files stay in your owned trees. Use narrow commits; no reset/clean/deletion of anyone else's work.

## Phase 1 execution sequence

1. **P1-FE-001** after I1: strict TS Expo Android development build and Next/Tailwind shells; compatible pinned package versions; generated API types and typed fetch/errors/headers; Supabase identity/secure sessions/store cache isolation; accessible login/store/error/empty states.
2. Prepare mobile/web tests/components against frozen contract fixtures while B implements backend. Keep IN_PROGRESS until live dependencies pass.
3. **P1-FE-002** after backend I3 for completion: actual shelf selection -> camera permission -> capture/preview -> private PUT/finalize -> poll -> correct oriented overlay/history; handle token refresh, draft/scan/key preservation, URL renewal, lost response, FAILED/new-scan retry and unknown/inconclusive cases.
4. **P1-FE-003:** persisted web overview/scan/anomaly reads and actual assigned task progress in web/mobile, plus manager assignment using approved CR04 input. Phase 1 has no anomaly confirm/investigate/approve UI pretending to work. Task fixtures are historical synthetic records.
5. Integrate your branch into reviewer-selected integration revision and complete C-GATE-P1 frontend/live checks. Submit Gate B evidence; stop at the gate until explicit Phase 2 release.

The packages' exact paths/procedures/security/tests/recovery/acceptance are in planning/02; they are mandatory detail, not optional reading.

## Contract and UI rules

- Call only the operationIds/path/shapes in the approved catalog (planning/03). Login is via Supabase SDK; no ShelfPilot login/task-create/inventory-write/member-directory/detail endpoint exists unless an approved contract adds one.
- Always use generated types from the common approved hash. Regenerate; do not hand-patch output or use any to conceal mismatches. Send Idempotency-Key and quoted numeric If-Match where specified; preserve the same key/body/header for retries, never create a new key to defeat a conflict.
- Associate own scans/assigned tasks; manager/admin store-scoped review. Hide unavailable controls for clarity but treat backend as authorization authority. Scope query/image caches to user/store; clear on switch/logout.
- Fixture source is visibly labelled simulation on every results/detail surface. Unknown camera bytes in Phase 1 must not display canned detections. Prove exact-file fixture upload separately from native camera upload; recaptured fixture bytes do not match its hash.
- A facing is visible shelf evidence, not warehouse stock. Show inconclusive/unknown/stock stale with actionable guidance. Normalized boxes align to oriented image/aspect and frozen planogram; provide text alternative and scores/bands with caveats.
- Preserve camera-denied/background/low storage, invalid/large image, no memberships/shelves, token-expired, upload/network/timeout/URL-expired, failed/empty results, polling restart and task conflict/error states. Do not claim an offline capture queue.
- Store mobile tokens using platform-secure storage, follow reviewed SDK session strategy for web, never expose secrets/signed URLs in logs/screenshots/media.

## Testing, checkpoints and continuation

Implement tests as you build. Materialize the proposed workspace scripts and app package names in planning/04. Run C-TS/C-GEN and focused component/session/overlay/task tests per slice; run C-ANDROID-BUILD, C-ANDROID-P1 and C-WEB-P1 against actual B API before Gate B. Pin tooling and record version/license/maintenance/impact of new dependencies. Browser mocks or Expo Go do not prove native/real-upload acceptance.

Checkpoint after a coherent passing slice with task ID in commit subject. Append a handoff under docs/handoffs/agent-a/TASK_ID-UTC.md using 08's mandatory template. Include commands actually run and exits, files/assumptions/API changes, screenshots/recording/test traces, exact reproduction, limitations, blockers and next step.

After your own predecessor is DONE with passing required tests and its interface unchanged, continue to the next same-lane task within the phase; reviewer later marks VERIFIED. Cross-lane integration/interfaces and phase gates need recorded reviewer verification. Do not wait for a fresh feature prompt; do not mutate the canonical tracker from your worktree. The reviewer consolidates lane handoffs into 08. Read own latest handoff as pending local progress when canonical state lags.

Stop/escalate only incompatible public contract/shared ownership change, genuine product choice, rights/security concern, missing data/device/credentials, destructive action or an unrepairable mandatory gate failure. Continue unrelated unblocked work while waiting. Make a safe owned-path checkpoint, not a destructive cleanup. Approval silence is not approval.

## Phase 2 reassignment after explicit release

Read planning/07. Same CLI A moves sequentially to P2-CV-001 -> P2-CV-002 on feat/cv-phase2. Own cleared dataset/labels/grouped splits/unknown/geometry/model library/registry/evaluation; B owns worker adapter, rules, graph and transaction. No third ML agent. No public API edits.

Require D05-D07 rights/framing/targets/provider/budget dispositions. Build true localization and recognition baselines; SKU-110K localization labels are not SKU labels. No asset/model downloads without rights review. Calibrate validation only, preserve holdout groups, report actual metrics and failures, never claim targets as achieved. Publish library version/hash/model URI/license/registry/split/gallery/threshold metadata per 07. B verifies runtime adapter handoff.

Return the ML lease, switch to feat/mobile-web-phase2 from reviewed integration SHA, then P2-FE-001: manager confirmation/investigation with source/stock evidence, actual approval/reject/expiry/conflict and mobile assigned task completion. No autonomous task/stock/order writes. Run C-WEB-P2/C-ANDROID-P2 and assist Gate C evidence.

## Phase 3 after explicit release

P3-FE-001: accessibility, physical Android native build/real capture, staged failure/recovery/fallback UX, permission-cleared demo media. No optional admin/offline/ONNX/iOS additions. Support reviewer measurements with device/version/timing evidence; do not invent resume metrics.

## Resume

Follow planning/10: verify worktree/status/diff/hash/phase, read canonical tracker plus your latest handoff, confirm dependency/path leases, run focused failed/unknown checks and pick next eligible task. Preserve completed work. A context interruption is not a reason to restart the project or request a new broad prompt.
