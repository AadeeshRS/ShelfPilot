# 15 — Architecture Decision Records

Decisions are **proposed/accepted for initial build** on 2026-11-04; changes require explicit reviewer approval and an ADR entry with context, alternatives, decision, consequences and migration notes.

## ADR-001: Android-first React Native + Expo development build

**Choice:** React Native TypeScript, Expo dev build, Android first.  
**Why:** leverages React experience, tests new mobile platform, supports native camera/inference modules.  
**Tradeoff:** native integrations must be verified; Expo Go cannot run arbitrary custom native dependencies.  
**Rejected now:** native Android Java/Kotlin-only application (not the new skill goal), iOS-first.

## ADR-002: FastAPI modular monolith + dedicated workers

**Choice:** One FastAPI app with domain modules; Redis/RQ workers for slow jobs.  
**Why:** simpler reliable vertical slices, Python ML interoperability.  
**Tradeoff:** separate inference/agent workloads may later need horizontal scaling.  
**Deferred:** Kubernetes, complex multi-service decomposition.

## ADR-003: PostgreSQL + private object storage

**Choice:** Postgres app data, MinIO local / S3 cloud scan images.  
**Why:** transactions for approvals, private images, portability.  
**Deferred:** vector DB service; pgvector only if retrieval experiments demonstrate value.

### D04 amendment for review, 2026-12-12

The owner and reviewer approved Garage v2.6.0 for isolated local development and ephemeral CI on 2026-12-12 UTC. AWS S3 remains the staging and cloud store. Garage is AGPLv3 and its maintainers publish a single-node image and startup guide. Keep the local service unmodified and use synthetic data. The image is pinned to `dxflrs/garage@sha256:4b5a318fc9fe2fbec5d3af590eeafe05d83492e6411266fa0b9e215c20264013`. This disposition covers the tested Linux amd64 manifest `sha256:353a3f29291482faa51ef34de76508e0df448d37842eeeef5f0b69a5f9274eb3`. [Maintainer image and license](https://hub.docker.com/r/dxflrs/garage) · [Single-node setup](https://garagehq.deuxfleurs.fr/documentation/quick-start/)

A disposable loopback run using the verified amd64 layers and boto3 1.40.0 passed presigned PUT/GET, anonymous GET/list denial, GET expiry, HEAD size and SHA-256, and rejection of mismatched bytes with HTTP 400. A server-side copy kept the original sealed bytes after the incoming object was replaced. The test container was stopped and removed. No repository Compose service was added.

Garage uses its own bucket permissions and lacks S3 object versioning. Use distinct incoming and sealed keys, authorize every URL in the API, and verify the sealed bytes before queueing. Expose only loopback S3 for local work and keep RPC and administration private. Only the Linux amd64 image was tested. Least-privilege app credentials and the Android/worker flow remain for bootstrap. [Garage S3 compatibility](https://garagehq.deuxfleurs.fr/documentation/reference-manual/s3-compatibility/) · [AWS presigned URL behavior](https://docs.aws.amazon.com/AmazonS3/latest/userguide/using-presigned-url.html)

**Dependency review evidence.** Grype 0.121.3 with the 2026-12-12 06:22:59 UTC database reported zero matches on the candidate image. Docker Scout's SBOM contained only the container entry, so the image scan gave no dependency-level assurance. The reviewer confirmed that the separate Grype scan of the upstream v2.6.0 `Cargo.lock` reports one high, one medium and four low matches involving Rustls and WebPKI. The high match concerns availability during certificate revocation checking. Applicability to the running binary is unresolved. [Upstream lockfile](https://git.deuxfleurs.fr/Deuxfleurs/garage/raw/tag/v2.6.0/Cargo.lock) · [WebPKI availability advisory](https://github.com/advisories/GHSA-82j2-j2ch-gfr8) · [Rustls logging advisory](https://github.com/advisories/GHSA-c8m5-c952-6cm4)

**Reviewer disposition.** Accept the residual dependency uncertainty for the pinned single-node development/CI service based on the disposable compatibility evidence and restricted use. Keep the local S3 port loopback-only, keep RPC and administration inside the service network, and use a private bucket, disposable credentials and synthetic fixtures on the ephemeral CI job network. This exception applies to the pinned build and that exposure boundary. Review any digest, platform, or exposure change before use. The Docker Engine was inaccessible in the reviewer session. Require the ShelfPilot Compose configuration to demonstrate least-privilege access, private upload, checksum, expiry and sealed-byte isolation during bootstrap. [Gate A release](planning/08_PROGRESS_TRACKER.md#gate-a-release-record--2026-12-12-utc)

For the reviewed build, start an isolated instance with the official single-node configuration and the image digest above. The local executor probe can be repeated in this checkout with `.\.venv\Scripts\python.exe .venv/garage-compat-smoke.py`. Bootstrap should repeat the checks using the service and credentials selected for ShelfPilot.

## ADR-004: Supabase Auth with server-owned tenancy

**Choice:** Supabase Auth configured with asymmetric JWT signing keys (ES256/RS256) verified against JWKS; PostgreSQL store membership is separate.  
**Why:** avoid implementing password reset, MFA and credential storage from scratch.  
**Tradeoff:** external dev account or local Supabase stack; test auth must not leak to production.

## ADR-005: Server inference first; edge inference later

**Choice:** fast usable API/UI with server model, then evaluate ONNX on actual Android hardware.  
**Why:** decouples uncertain ML compatibility from app implementation; avoids misleading performance claims.  
**Tradeoff:** Phase 2 requires network; on-device becomes research extension, not initial promise.

## ADR-006: Deterministic business rules + bounded GenAI

**Choice:** CV observations and rule engine create anomalies; GenAI reads evidence and drafts proposal; backend approves and writes task.  
**Why:** safe, reproducible, testable agent demonstration.  
**Tradeoff:** less "fully autonomous" demo; substantially more credible and auditable.

## ADR-007: Frozen planogram version and visible facings

**Choice:** photo interpretation uses the planogram assigned at scan creation; output measures visible facings only.  
**Why:** an image cannot establish total backroom inventory and historical scans must remain reproducible.  
**Tradeoff:** unknown or occluded shelves often yield inconclusive results.

## ADR-008: Deterministic fixture mode before models

**Choice:** Phase 1 model adapter returns fixed evidence for known fixture hashes with explicit `fixture` provenance.  
**Why:** parallel team integration and UX can be validated without model readiness.  
**Tradeoff:** no AI performance claim until Phase 2 model replaces fixture.

## ADR-009: Restrictive stock task semantics

**Choice:** proposed task quantity denotes *visible facings to replenish* and is bounded by gap and latest known stock.  
**Why:** prevents automatic procurement and false inventory changes.  
**Tradeoff:** stale stock forces user verification even when shelf clearly looks empty.

## Decision request template

```
ADR-ID:
Context / user impact:
Options considered:
Decision requested:
API/schema/role impact:
Tests and rollback plan:
Reviewer outcome / date:
```
