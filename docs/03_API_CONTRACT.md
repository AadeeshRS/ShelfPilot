# 03 — REST API Contract

**Normative wire schema:** [`../contracts/openapi.yaml`](../contracts/openapi.yaml). This Markdown adds behavior and policy rules. If documents disagree, pause implementation and reconcile them under reviewer approval.

## Versioning / conventions

- Prefix `/v1`; JSON `snake_case`; UUIDs; UTC ISO-8601 timestamps. Scans, anomalies, proposals and tasks have bounded pagination.
- Identity bearer access token is externally issued and backend-verified against Supabase project JWKS, issuer and audience.
- All store endpoints require active membership; backend resolves tenant from store, not client JSON.
- Errors use `{"error":{"code":"FORBIDDEN","message":"...","request_id":"...","details":{}}}`. Never include internal exception or model prompt.
- Error codes: `UNAUTHENTICATED` 401, `FORBIDDEN` 403, `NOT_FOUND` 404, `CONFLICT` 409, `VALIDATION_FAILED` 422, `RATE_LIMITED` 429, `INTERNAL_ERROR` 500, `SERVICE_UNAVAILABLE` 503.
- `Idempotency-Key` (1–128 printable ASCII characters) is required for scan creation, scan finalization, agent-run creation and proposal decisions. Scope by store/user/method/route for 24 hours, with the canonical body and applicable `If-Match` in the semantic request hash. Recheck authorization before looking up replay. Exact successful requests replay the original status and body before checking the current version. A changed hash returns `409`. Failed or rolled-back operations never enter the success cache. Business uniqueness survives key expiry.
- `If-Match` is a quoted positive numeric version, required on anomaly decisions, proposal decisions and task changes. `current_version` is allowed only on authorized version conflicts. Other safe details are `retryable`, `retry_after_seconds` and `reason_code`.
- Neither upload URLs nor image URLs are durable identifiers; return short-lived signed URLs or derivative GET routes only after access checking.

## Public endpoint catalog

| Method | Path suffix after `/v1` | Role | Behavior |
|---|---|---|---|
| GET | `/me` | authenticated | profile and per-store memberships |
| GET | `/stores` | authenticated | only accessible stores |
| GET | `/stores/{store_id}/shelves` | any member | active shelves |
| GET | `/stores/{store_id}/shelves/{shelf_id}/planogram` | any member | current planogram slots |
| GET | `/stores/{store_id}/catalog` | any member | active catalog (demo subset) |
| POST | `/stores/{store_id}/scans` | member | create scan + presigned upload intent |
| POST | `/stores/{store_id}/scans/{scan_id}/upload-intent` | scan owner or manager/admin | renew short-lived upload intent while scan is CREATED |
| POST | `/stores/{store_id}/scans/{scan_id}/upload-complete` | scan owner or manager/admin | HEAD/verify and queue |
| GET | `/stores/{store_id}/scans` | associate own; manager/admin store-wide | scan history/list |
| GET | `/stores/{store_id}/scans/{scan_id}` | scan owner or manager/admin | status and results summary |
| GET | `/stores/{store_id}/scans/{scan_id}/image-access` | scan owner or manager/admin | short-lived authorized signed image GET |
| GET | `/stores/{store_id}/scans/{scan_id}/detections` | scan owner or manager/admin | box evidence |
| GET | `/stores/{store_id}/anomalies` | manager/admin; associate own-scan only | list/filter anomalies |
| POST | `/stores/{store_id}/anomalies/{anomaly_id}/decision` | manager/admin | `CONFIRM`, `DISMISS`, `RESOLVE` |
| POST | `/stores/{store_id}/agent-runs` | manager/admin | investigate confirmed anomaly |
| GET | `/stores/{store_id}/agent-runs/{run_id}` | manager/admin | run status / provenance |
| GET | `/stores/{store_id}/proposals` | manager/admin | pending/all proposals |
| POST | `/stores/{store_id}/proposals/{proposal_id}/decision` | manager/admin | approve/reject; approval creates task |
| GET | `/stores/{store_id}/tasks` | any member | associate sees assigned only |
| PATCH | `/stores/{store_id}/tasks/{task_id}` | assignee or manager/admin | progress or manager/admin assignment |
| GET | `/stores/{store_id}/metrics/summary` | manager/admin | aggregate metrics; no inferred sales |
| GET | `/healthz` and `/readyz` | platform | liveness and readiness |

## Example: scan creation

Request:

```http
POST /v1/stores/{store_id}/scans
Authorization: Bearer <access-token>
Idempotency-Key: b2c-2026-11-04-001
Content-Type: application/json

{"shelf_id":"11111111-1111-4111-8111-111111111111","image":{"content_type":"image/jpeg","size_bytes":1492000,"sha256":"<64 hex chars>"}}
```

Response (201; synthetic illustrative data):

```json
{
  "scan_id":"22222222-2222-4222-8222-222222222222",
  "status":"CREATED",
  "upload":{"method":"PUT","url":"https://private-upload.example/temporary", "required_headers":{"Content-Type":"image/jpeg"},"expires_at":"2026-11-04T12:00:00Z"},
  "version":1
}
```

Do not ship `private-upload.example` as real configuration. Server controls object key under `tenant/{tenant_id}/store/{store_id}/scans/{scan_id}/source.jpg`.

## Scan processing result

- Pending and failed scans return explicit null for result fields. `FAILED` has an `error_code`. `ANALYZED` has quality, inference source, model version and evidence metadata. An unsupported fixture input reports `INCONCLUSIVE`, `fixture` and `UNSUPPORTED_FIXTURE`, with empty detections and anomalies.
- Scan evidence freezes the planogram and its slot polygons. Boxes use normalized `[x1,y1,x2,y2]` on the oriented derivative. Detections expose a calibrated display band, and unknown recognition maps to `UNKNOWN`. Unseen zones cannot receive missing-facing overlays.
- An agent run has an explicit null result until completed. A completed abstention carries its result kind, summary and scoped refs, along with a null proposal ID. The public run gives execution source, timing and bounded summaries of allowlisted tool calls. Full traces and raw object keys stay private.

## Decision semantics

- `CONFIRM` accepts an empty reason. `DISMISS` and `RESOLVE` require a nonblank reason. Resolution also requires `verification_acknowledged: true`.
- Only verified, confirmed `MISSING_FACINGS` can yield a proposal. One active run or pending proposal may exist per anomaly. Approval rechecks the latest nonfuture stock, freshness, evidence, planogram, assignment and optimistic version. Stock must support the full verified gap. Proposals expire after 30 minutes. See the [agent policy](06_AGENT_WORKFLOW.md) for the safe conflict and re-investigation rules.
- `APPROVE` returns `EXECUTED` and the single task ID. `REJECT` returns `REJECTED` and a null task ID.
- Task `PATCH` accepts a transition, an assignment change, or both, with an optional note. Managers and admins can assign an `OPEN` task to an active store member or unassign it with null. Associates can progress only their own tasks. The Phase 1 demo uses a seeded member UUID for assignment and a null proposal ID for seeded work.

## Lists and metrics

- List endpoints for scans, anomalies, proposals and tasks accept status filters, `limit` (default 50, max 100) and an opaque scoped `cursor`. Scans accept inclusive `created_after` and exclusive `created_before` UTC bounds. Anomalies also accept type and scan ID. Lists sort by descending creation time and ID and return a null `next_cursor` at the end.
- Metrics report all task states, persisted pending approvals, and the timezone and UTC bounds of the store-local scan day. Scan counts and failures use the full store-local day with an inclusive start and exclusive end. A replay cannot inflate counts.

## Status code / guardrails

- `POST scans`: 201. `upload-complete`: 202 for acceptance and exact replay. `POST agent-runs`: 202. `POST decision`: 200. `/readyz`: empty 200 while ready, typed 503 while unavailable.
- `GET scan`: 200 for authorized user, 404 for nonexistent or intentionally concealed cross-store resource; status and failure visible to authorized user.
- Input limit: 8 MiB JPEG, normalizable orientation, max pixel count from server config. Explicit rejection on too large/bad signature; no arbitrary URL ingestion.

## Contract evolution

Any route/field change requires OpenAPI update, backend response validators, regenerated TypeScript client, contract tests, and reviewer sign-off before either CLI implementation agent merges.
