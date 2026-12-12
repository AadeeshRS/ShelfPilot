# Contract fixtures

`validate.py` exercises synthetic positive and negative examples against the
OpenAPI 3.1 schemas. The stable example UUIDs identify the scan (1), store (2),
shelf (3), user (4), slot (5), SKU (6), planogram (7), run (8), anomaly (9),
proposal (10), inventory snapshot (11) and task (12). The numbers are UUID
suffixes. These IDs serve the contract examples. Data bootstrap will add
the demo seed and original fixture image hashes using the separate
[proposed seed IDs](../../docs/planning/02_MASTER_EXECUTION_PLAN.md#proposed-canonical-seedfixture-inputs).
The planned historical task is a seeded work item with a null proposal ID.
It can demonstrate assignment and progress before the approval flow exists.

## Phase 1 fixture design for review

| Input | Proposed image and expected result |
|---|---|
| `fixture_good_full_shelf.jpg` | Draw an original 640 × 480 shelf with two visible slots, the entire shelf frame and invented package labels. Put two visible facings of `PRODUCT_01` in `SLOT_A` where the planogram expects four. Fill the neighboring slot to its expected count. The labeled fixture result has one candidate missing-facing alert with a gap of two. |
| `fixture_cropped.jpg` | Crop the first drawing so part of `SLOT_A` and the adjacent frame edge are outside the image. Record any visible detection coordinates in the cropped frame. Report `INCONCLUSIVE` with `INCOMPLETE_COVERAGE` and no missing-facing alert for the cropped slot. |
| Fresh Android capture | A valid JPEG with an unrecognized hash completes upload and returns `INCONCLUSIVE` with `UNSUPPORTED_FIXTURE` and empty detections and anomalies. |

Bootstrap will record each JPEG's exact SHA-256 and oriented dimensions, the
planogram and fixture versions, and validated response examples. Use the
original fixture bytes for the positive path and an actual camera image for
the unsupported-input path. All Phase 1 scan results use fixture provenance.

~~~powershell
npx --yes @redocly/cli@2.88.0 lint contracts/openapi.yaml --extends minimal
uv run --no-project contracts/fixtures/validate.py
~~~

`types.ts` verifies client-side types as documented in the
[generation guide](../generated/typescript/README.md).
