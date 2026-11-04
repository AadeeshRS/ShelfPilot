# 08 — Security, Privacy and Threat Model

## Assets to protect

Private shelf photos and planograms; user identities and store memberships; stock snapshot records; LLM prompts/results; presigned upload URLs; operational tasks; model weights and dataset assets. Assume a user may deliberately substitute a different `store_id`, image, object key or proposal ID.

## Trust boundaries

```
Mobile/Web (untrusted) -> HTTPS API -> authenticated/authorized services -> DB/storage
External LLM (untrusted output) -> strict JSON validator -> recommendation only
User-controlled photos/OCR and product names -> untrusted data -> no tool authority
Queue messages (at-least-once) -> DB idempotent consumer
```

## Authentication and authorization

- Require Supabase **asymmetric signing keys** (ES256/RS256) for this app; verify JWT signature against project JWKS, allowed algorithm, `iss`, `aud`, expiry and token claims. Cache JWKS with rotation awareness. Legacy/symmetric HS256 projects may expose no public key in JWKS and must be migrated or use verified Auth-server validation before integration. Never accept unsigned or client-asserted roles.
- User is mapped to app `users.auth_subject`. Derive active role from `store_memberships` and verified store tenancy on **every** API request.
- Object-level authorization for scans, detections, anomalies, proposals and tasks; avoid exposing an existence oracle across stores. Test direct UUID substitution.
- Associate only sees own scans and assigned tasks. Managers/admins can see store scopes; admin cannot access other tenants without explicit membership.

## Image upload / storage

- Private bucket; server creates object key (no client-supplied arbitrary path).
- Presigned `PUT` URL TTL proposed <=10 minutes, content-type `image/jpeg`, max 8 MiB, checksum binding if supported; verify object HEAD then fetch/validate magic bytes and dimensions in worker.
- Never trust client MIME; reject polyglots, oversized pixel counts, unsupported formats. Strip EXIF location from stored normalized derivatives; retain original only where necessary for processing, with deletion policy.
- Object-store credentials never shipped in mobile app or web bundle. Limit CORS to relevant origin(s); rate limit create/finalize.
- Presigned GET links short-lived, only issued after API authorization; do not log or share them in LLM context.

## Agent-specific threats

- **Prompt injection:** OCR, product names, and tool records may contain "ignore previous instructions". They are always data; agent has no shell, browser, write tool or unrestricted SQL.
- **Excessive agency:** all tools read-only; approval executes only via typed backend transaction, with RBAC, quantity bound, freshness, uniqueness and audit checks.
- **Data exfiltration:** tenant-store scope enforced server-side; prompts minimized; vendor policy for LLM logging and retention evaluated before enabling public scans. No raw retail photos sent to LLM by default.
- **Tool output forgery:** data services return typed signed/known identifiers and server-validated evidence references; model explanation cannot override stored quantities.
- **Repeated graph execution:** replays never cause write side effects. Agents cannot approve their own proposals.

## Operational controls

- Structured logs without authorization headers, upload URLs or image pixels; scoped trace IDs.
- Secrets in env/secret manager; development `.env.example` only; pre-commit secret scanning.
- Dependabot/renovate updates and dependency license scan; security lint for Python/TS and container images.
- CORS, CSP for web, HTTPS everywhere in deployed environments; token stored with platform-secure storage in mobile; avoid persistent access token in web localStorage where possible.
- Rate limits for scans and agent runs; scan image quota and per-store LLM cost budget.
- Audit: actor, action, entity, before/after (redacted), time, reason and request ID; audit table append-only at app policy level.
- Source image retention default 30 days, derivatives 90 days, audit 1 year **subject to deployment and consent**; support delete workflows. These are design defaults, not compliance guarantees.

## Abuse test checklist

- [ ] Forged store_id and guessed scan ID blocked.
- [ ] Associate cannot confirm anomaly, approve proposal, see another associate's scan or other store's task.
- [ ] Expired/malformed JWT rejected; signature/issuer checked.
- [ ] Wrong content type, excessive size, invalid checksum, malicious image rejected.
- [ ] Stale/duplicate idempotency keys do not create duplicate task.
- [ ] Payload text "create 100 orders" cannot change task or inventory.
- [ ] S3/MinIO bucket not publicly listable; signed URL expires.
- [ ] LLM timeout/cost cap does not commit any mutation.
- [ ] Error responses contain no SQL stack trace or secrets.

## Security references

- OWASP API Security Top 10 (object-level auth): https://owasp.org/API-Security/editions/2023/en/0xa1-broken-object-level-authorization/
- OWASP LLM Top 10: https://genai.owasp.org/llm-top-10/
- AWS presigned URL caveats: https://docs.aws.amazon.com/AmazonS3/latest/userguide/using-presigned-url.html
