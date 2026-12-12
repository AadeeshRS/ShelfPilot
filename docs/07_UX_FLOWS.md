# 07 — UX / Interaction Specification

## Product UX principles

Mobile is for fast, focused shelf capture and task execution; web is for evidence review and approvals. Distinguish predictions from verified facts. Every non-obvious state should explain what the user can do next.

## Mobile navigation map

```
Login
  -> Store selection
  -> Home (assigned tasks + Scan Shelf)
     -> Shelves list / searchable code
        -> Shelf detail + active planogram summary
           -> Camera permission -> framing guide -> Capture
              -> Photo review (retake / upload)
                 -> Upload status -> Processing status
                    -> Results: boxes / matched SKUs / issues
                       -> Issue detail with evidence and caveats
     -> My tasks -> Task detail -> Start / Complete
     -> My scans -> Scan detail (retry if failed)
     -> Settings / Sign out
```

### Mobile screens and acceptance hints

| Screen | Main content | Required edge states |
|---|---|---|
| Login / store | identity flow, accessible store list, current role | invalid token, zero memberships, offline |
| Home | primary scan CTA, assigned tasks, recent scans | empty tasks / no shelves |
| Shelf selection | shelf code, zone, last scanned time | no shelf, stale config, wrong store |
| Camera | explicit permission, shelf alignment guide, capture | denied camera, app background, low storage |
| Review photo | preview, shelf code, retake/submit, privacy note | too large, invalid image |
| Upload | bytes/uploading, cancellable retry, no duplicate scans | network loss, expired presigned URL |
| Processing | `QUEUED`, `PROCESSING`, retry guidance on `FAILED` | lost polling and app restart |
| Results | annotated photo, detected counts, unknown items, confidence bands | incomplete coverage, unsupported fixture input, no detections, fixture watermark |
| My tasks | assigned task cards, state transitions | unauthorized/obsolete assignment |

### Image evidence overlay contract

Draw normalized model rectangles over the **correct orientation** and image aspect ratio; include SKU candidate and confidence band. Allow overlay toggle and accessible text list. Never show a red "missing product" mark on a cropped-out or unobserved slot. User can zoom without changing coordinates.

## Web navigation map

```
Sign in -> Store selector
        -> Overview (metrics + recent scans)
        -> Scans (list/filter -> image/evidence detail)
        -> Anomalies (OPEN -> confirm/dismiss/resolve)
        -> Investigations (runs, tool evidence, errors)
        -> Approval queue (proposal -> approve/reject)
        -> Tasks (table/board, assignment/progress)
        -> Admin (Phase 3: catalog, shelves, planograms, inventory)
```

## Web component behavior

- Sidebar with current store; metric cards show *actual source* and last updated time.
- Scan detail shows the oriented image derivative, bounding boxes, recognition confidence or unknown status, rule evidence and frozen planogram geometry.
- Anomaly confirmation modal requires explicit confirmation, optional reason; `DISMISS` requires a reason. `RESOLVE` requires reason and verification acknowledgment.
- Agent run card shows `QUEUED/RUNNING/COMPLETED/FAILED`, evidence IDs, short explanation, stale-data caveats and prompt/model versions in details.
- Approval panel shows proposed **visible facings**, not purchase units; manager sees available stock, age/source, existing tasks, evidence and transaction result. Require deliberate click; disabled when not eligible.
- The Phase 1 tasks board shows shelf, SKU, target facings, assignee, created time and status. Managers can assign an open demo task by entering an active seeded member UUID. While an assignment is saving, disable duplicate submission. On a version conflict, reload the current task and retain the entered UUID for review. Completing a task leaves inventory quantity unchanged. Source anomaly, category and audit history require a scoped response contract before they appear on the board.

## Design states, in plain language

- `INCONCLUSIVE`: "The photo doesn't show enough of this shelf. Retake from farther back." (not "Shelf empty")
- `UNSUPPORTED_FIXTURE`: "Photo uploaded. This demo only analyzes the provided sample images." Offer the sample-image path when it is available.
- `UNKNOWN SKU`: "Product detected but not recognized. Review manually." (not "Wrong product")
- `STALE INVENTORY`: "Last inventory record is over 24 hours old; check stock before proposing a restock task."
- `PENDING_APPROVAL`: "Suggested task only. No staff task has been created yet."
- `EXECUTED`: "Internal task created. Stock levels were not changed."
- `FIXTURE`: "Demo simulation: results generated from a test fixture, not a trained model."

## Visual direction

Professional warehouse/retail UI: neutral canvas, high contrast, photo-first result screen, warm warning accent for uncertainty, green only for confirmed completion. No manufactured operational metrics. Accessibility: touch areas 44x44 dp equivalent, screen-reader labels for overlays, all statuses include labels not just colors, keyboard focus and ARIA on web.

## Design deliverables for frontend agent

A screen inventory and route map; components with empty/loading/error states; API type usage; two realistic fixtures (clear missing facing + inconclusive scan); screenshots of desktop 1366px and Android emulator; smoke screen capture path for demo.
