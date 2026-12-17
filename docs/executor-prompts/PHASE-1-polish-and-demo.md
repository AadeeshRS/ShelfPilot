# Executor prompt — Finish and demo the local ShelfPilot workflow

> Act as the sole ShelfPilot implementer in `D:\Code playground\ShelfPilot`. Start from the working Phase 1 fixture app at `d5e0d62` or a newer compatible revision. Finish the Android and manager web demo as one slice. Refine the existing UI with the direction below, rerun the complete journey locally, and hand back the revised build and demonstration. Checkpoint passing work and continue through the demo. Use no sub-agents.

## Start from the current implementation

- Read [AGENTS.md](../../AGENTS.md), [README](../../README.md), [charter](../00_PROJECT_CHARTER.md), [delivery plan](../10_DELIVERY_PLAN.md), [PRODUCT.md](../../PRODUCT.md), [DESIGN.md](../../DESIGN.md), [UX flows](../07_UX_FLOWS.md), the [Gate B handoff](../handoffs/agent-b/P1-RV-002-Gate-B-2026-12-14.md), and [local walkthrough](../18_LOCAL_DEVELOPMENT.md#phase-1-fixture-walkthrough). Inspect existing changes before editing.
- Reuse the existing screens, styles, typed client, and data and overlay helpers. Preserve roles, API routes, fixture bytes, sealed uploads, task transitions and saved metrics while changing the presentation. Update `DESIGN.md` to reflect the decisions the code actually ships. [Web page](../../apps/web/app/page.tsx) · [Web styles](../../apps/web/app/style.css) · [Android screens](../../apps/mobile/App.tsx) · [Shared client](../../contracts/client/index.ts)
- Keep this milestone local. Use the existing loopback test issuer, local PostgreSQL, Redis/RQ and private Garage. A hosted Supabase project is optional for a separate identity check. Keep generated credentials in the ignored demo directory. Real recognition, agent investigation, and manager-created tasks belong to Phase 2. Deployment belongs to Phase 3.

## Refine the interface around shelf work

Use the existing petrol identity and bring in the warmth of the project-owned shelf images. Take cues from printed shelf labels and a manager's daily work sheet. Use a warm off-white canvas, dark petrol ink, a single active selection color, compact rules, and tabular numerals. Preserve distinguishable warning, failure, completion and fixture states with readable labels. Reserve the strongest visual emphasis for the one action or finding that matters on each screen. Use the existing system fonts with a deliberate hierarchy. Use the current shelf imagery and the existing wordmark as the visual material.

| Surface | What to change | How to check it |
|---|---|---|
| Manager overview and navigation | Keep the store name visible. Tighten the rail and make the active view easy to spot. Flatten the metric blocks into one quiet operating strip. Make recent scan rows the main content, with shelf, meaningful status, timestamp and an obvious way to open evidence. Use spacing and dividers to group content. | At desktop and narrow web widths, the user can find the selected store, latest scan and task state without scanning four equally prominent panels. Metrics come from the live API. |
| Manager scan evidence | Give the oriented shelf image the largest area. Put slot, finding and observed-versus-expected count at the top of the detail pane. Move `Show boxes` and the fixture caption to the image header or caption. Keep the numbered overlay tied to the existing text list. Use “Coverage complete” or equivalent for quality `OK` so a complete photo can still show a missing-facing candidate. For an inconclusive scan, lead with the reason and next step. | The full image clearly reads “2 visible / 4 expected” for Slot A. The crop reads as needing a retake. It never implies that the unobserved shelf passed inspection. Boxes remain aligned at every width. |
| Manager tasks and sign-in | Keep assignment in the existing task row and show assignment errors close to the field. Give the store header and sign-in form the same wordmark and warm materials as the dashboard. Make selected, saving and completed states clear. | The manager can assign seeded work with keyboard alone. The completed task stays completed after reloading. |
| Android capture and evidence | Make camera capture the primary action. Keep exact-file upload available as a secondary demo action. Give the captured or selected shelf photo priority in preview and results. Use compact back and refresh controls, and use a native-feeling labeled Scan/History/Tasks bar. Put the result status, slot and counts near the image. Keep fixture provenance in the first view of the result. | Permission denial gives a recovery action. Preview and retry work with 48 dp targets and system insets. Larger Android text keeps status and actions legible. The photo and boxes use the stored oriented aspect ratio. |
| Android tasks and feedback | Put shelf code, item, facing count and status in one readable row. Give only Start or Complete the primary button in its current state. Use a short, clear completion acknowledgement. | The task remains usable at narrow width and during an API error. The completion state matches the web dashboard. |

Treat loading, empty, failed and expired-image states as part of these same screens. Keep web focus visible and place tab order with the reading order. Preserve Android Back and screen-reader descriptions. Keep motion limited to upload progress, state changes and task completion, and respect reduced-motion settings. Avoid equal-weight cards, repeated pill buttons, promotional copy and decorative dashboards. Start with the screenshots in the handoff and re-capture after the changes at 1366 × 900, near 390 px on web, and on an Android development build with regular and larger text.

## Close the demo evidence

1. Run the [documented local walkthrough](../18_LOCAL_DEVELOPMENT.md#phase-1-fixture-walkthrough) in a Docker-enabled session. Reuse `scripts/check-phase1.py --demo`, the generated local accounts and the existing Android build path. Use a fresh disposable seed so the task starts open. Confirm the original local data volumes are separate from the disposable demo.
2. Use the installed custom Android development build for each path. On Market Street shelf A1, import the exact full JPEG and show five detections and the single Slot A finding of two visible versus four expected. Import the exact crop and show `INCOMPLETE_COVERAGE` with zero anomalies. Capture a new photo with the Android camera, ideally a lit emulator scene for the recording, and show `UNSUPPORTED_FIXTURE`. Keep this result honest even if the capture is sharp.
3. Open the full result as the manager on web, toggle the boxes, and review the planogram and findings. Assign the seeded A2 task to the associate. On Android, start and complete it. Reload the web dashboard and confirm the task completed and stock snapshots retained their previous totals.
4. Exercise camera permission denial and one interrupted-upload retry on the installed build. Show how the user recovers and check that the retry yields a single logical scan. Keep the existing review evidence for authorization and storage checks and rerun the affected cases on the adjusted build.
5. Rerun Python and JS checks, the fixture validator, generator drift, the disposable integration suite, production web build, and existing Playwright scenarios. Use the exact commands in the handoff. Keep checks tied to the final revision and record separately whether GitHub-hosted CI and a hosted Supabase smoke ran.

## Record the walkthrough

| Time | Show |
|---|---|
| 0:00–0:20 | Open ShelfPilot on Android, pick Market Street and shelf A1, and submit the full fixture. |
| 0:20–0:45 | Open the same completed scan on web. Point to the image, two visible versus four expected, and the fixture label. |
| 0:45–1:05 | Show the cropped result and why it needs a retake. Show the fresh camera path with its own unsupported-fixture state. |
| 1:05–1:30 | Assign the seeded task in the manager view, complete it as the associate, and refresh the web dashboard. |

Deliver one short screen recording, desktop and Android before/after screenshots, plus a dated local handoff with exact launch and test commands, actual results, revision, and any missing evidence. Frame the recording as the Phase 1 fixture demo. Use seeded data and keep credentials and signed URLs outside the recording. Return the updated build and evidence for Gate B acceptance. Continue to Phase 2 after the reviewer releases it.
