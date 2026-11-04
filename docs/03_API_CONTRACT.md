# 03 — REST API Contract

**Normative wire schema:** [`../contracts/openapi.yaml`](../contracts/openapi.yaml). This Markdown adds behavior and policy rules. If documents disagree, pause implementation and reconcile them under reviewer approval.

## Versioning / conventions

- Prefix `/v1`; JSON `snake_case`; UUIDs; UTC ISO-8601 timestamps; pagination `limit` and `cursor` for lists once needed.
- Identity bearer access token is externally issued and backend-verified against Supabase project JWKS, issuer and audience.
- All store endpoints require active membership; backend resolves tenant from store, not client JSON.
- Errors use `{"error":{"code":"FORBIDDEN","message":"...","request_id":"...","details":{}}}`. Never include internal exception or model prompt.
- Error codes: `UNAUTHENTICATED` 401, `FORBIDDEN` 403, `NOT_FOUND` 404, `CONFLICT` 409, `VALIDATION_FAILED` 422, `RATE_LIMITED` 429, `INTERNAL_ERROR` 500, `SERVICE_UNAVAILABLE` 503.
- `Idempotency-Key` (max 128 printable ASCII chars) required for scan creation, scan finalize, agent-run creation and proposal decisions; result retained for 24 hours within store/user/method/route scope. Same key with different canonical body returns `409`.
- `If-Match` numeric version encoded as quoted ETag required on anomaly decisions, proposal decisions and task status changes. Conflicts return 409 including current version (when authorized).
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
| PATCH | `/stores/{store_id}/tasks/{task_id}` | assignee or manager/admin | allowed status transition |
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

- Agent run may return `result_kind=NEEDS_STOCK_CHECK|DUPLICATE_TASK|INSUFFICIENT_EVIDENCE` with a `summary` and evidence refs but **no proposal**, if a safe task cannot be suggested.
- Scan has `status`, `quality_status` (`OK`, `LOW_QUALITY`, `INCONCLUSIVE`), `inference_source` (`fixture`, `server_model`), `model_version`, `planogram_version_id`, `anomaly_count`, timestamps, and `error` (null on success).
- Detections include normalized box coords `[x1,y1,x2,y2]` on original image orientation, `sku_id|null`, `sku_confidence|null`, `is_unknown`, `source`, `model_version`.
- A detected bounding box alone is not an anomaly; comparing with relevant planogram determines candidate anomaly.

## Decision semantics

- Anomaly decision accepts `{ "action": "CONFIRM"|"DISMISS"|"RESOLVE", "reason": "..." }` plus `If-Match`.
- Approval decision accepts `{ "action": "APPROVE"|"REJECT", "reason": "...", "assignee_user_id": "uuid|null" }`, requiring version header. Backend checks proposed quantity >=1, reasonable limit and latest inventory freshness; stale inventory returns conflict/approval blocked until refreshed or explicit manager override policy (post-v1).
- For `APPROVE`, API returns proposal state `EXECUTED`, `task_id` and version. `REJECT` returns `REJECTED`, no task. Retries return same response for same idempotency key.
- Task `PATCH` only supports `IN_PROGRESS`, `DONE`, `CANCELLED`; client cannot edit task SKU quantity.

## Status code / guardrails

- `POST scans`: 201. `upload-complete`: 202 if queued, 200 replay. `POST agent-runs`: 202. `POST decision`: 200.
- `GET scan`: 200 for authorized user, 404 for nonexistent or intentionally concealed cross-store resource; status and failure visible to authorized user.
- Input limit: 8 MiB JPEG, normalizable orientation, max pixel count from server config. Explicit rejection on too large/bad signature; no arbitrary URL ingestion.
- `GET metrics` must avoid counting same idempotent upload multiple times.

## Contract evolution

Any route/field change requires OpenAPI update, backend response validators, regenerated TypeScript client, contract tests, and reviewer sign-off before either CLI implementation agent merges.
