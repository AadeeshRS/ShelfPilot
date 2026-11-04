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
