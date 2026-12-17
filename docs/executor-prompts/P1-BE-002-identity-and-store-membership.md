# Executor prompt — P1-BE-002 identity and store membership

> In `D:\Code playground\ShelfPilot`, act as the sole implementer for Phase 1 package `P1-BE-002`. A signed-in associate or manager can open the app, retrieve their app profile, and see only stores where they have an active membership. Deliver the first Alembic migration, verified Supabase identity, the scoped store queries, tests, and a reproducible handoff.

## 1. Start from the reviewed bootstrap

- Read [repo instructions](../../AGENTS.md), [README](../../README.md), [charter](../00_PROJECT_CHARTER.md), [delivery plan](../10_DELIVERY_PLAN.md), the [I1 release](../planning/08_PROGRESS_TRACKER.md#i1-acceptance-and-release--2026-12-14-utc), the [identity package](../planning/02_MASTER_EXECUTION_PLAN.md#p1-be-002--verified-identity-and-object-authorization), the [data model](../04_DATA_MODEL.md), the [security spec](../08_SECURITY_PRIVACY.md) and the [wire contract](../../contracts/openapi.yaml).
- Inspect HEAD, the index and the worktree. The accepted bootstrap revision is `680bdb38a954ec4420f6d8f3369ba97008858879`. Preserve local reviewer documents and prior user changes.
- Keep the reviewed OpenAPI v1.1.0 SHA-256 `d2e64d5386448fb098c406602ad4d149a80c4232c5f0ec3f489e00100a92b255` and generated TypeScript SHA-256 `3a528c065dcca72ab043561c41ba1e6c905d43859e0b5851408dc413d2511c3c`. Raise a concrete contract conflict before changing the wire shape. Run this as one serial package with no sub-agents.

## 2. Add the database foundation

1. Introduce Alembic and the first revision in `services/api/migrations/`. Model only tenants, stores, users, and memberships from the data model. Enforce UUID keys, foreign keys, unique auth subject, unique tenant/store code and one membership per store/user pair. Constrain roles to `ASSOCIATE`, `MANAGER`, and `ADMIN`. Represent membership activity and store/tenant status so inactive entities can be filtered.
2. Reuse the SQLAlchemy engine approach and give requests a well-scoped session. Apply migrations with an explicitly configured migration role. Keep the normal API role restricted and grant it only the access used by the identity routes. A fresh bootstrap and an existing development volume must both have a documented setup path. PostgreSQL image initialization scripts run on first initialization, so grant changes need an explicit migration or provisioning step for existing volumes.
3. Use the stable identity IDs in [`seed_manifest.json`](../../contracts/fixtures/seed_manifest.json). Add a repeatable identity seed for a permitted development environment or disposable test DB. Resolve external subjects by explicit configuration and keep the app user UUID distinct from the Supabase subject. Re-running the seed with the same mapping should preserve rows and memberships. Reject conflicting mappings safely.

## 3. Verify identity and return only permitted stores

1. Build the bearer verifier using a maintained JWT library. Accept the specified asymmetric algorithms `ES256` and `RS256`. Check signature, configured issuer, audience, expiration and valid subject. Select the key using the configured project's JWKS and the token's key ID. Use bounded request timeouts and a bounded cache with rotation handling. Keep key discovery tied to the configured provider. Use request-scoped DB membership for local roles so a valid token cannot carry a revoked grant forward.
2. Implement only `getCurrentUser` at `GET /v1/me` and `listStores` at `GET /v1/stores`. Bind the verified subject to the local user, query direct active memberships and active stores/tenants, and use the frozen response models. `/v1/me` returns `user_id`, `display_name` and active membership entries with store ID, name and role. `/v1/stores` returns an `items` list of stores with ID, name, code and timezone. A known app user with no active memberships receives empty lists. A valid identity with no app user mapping receives typed `403 FORBIDDEN`. Use typed `401 UNAUTHENTICATED` for unusable credentials and typed `503 SERVICE_UNAVAILABLE` for dependencies that prevent verification or reads. Add the backend store-scope check needed by later routes and test it directly with two tenants and a second store in the same tenant.
3. Use the common `ErrorEnvelope` with a request ID and safe details. Ensure responses and logs omit raw tokens, private JWKS diagnostics, passwords and DB connection strings. Preserve the existing public health/readiness behavior. Use deterministic test signers only through test dependency substitution.

## 4. Keep the change focused

Use `services/api/src/shelfpilot_api/` for settings, identity/auth, persistence and route wiring. Use `services/api/tests/unit/` and `services/api/tests/integration/` for JWT and DB-backed membership tests. Update `services/api/pyproject.toml` and `uv.lock` if adding Alembic or JWT tooling, and record the version, license and purpose. Add private config placeholders and a short setup section in [local development](../18_LOCAL_DEVELOPMENT.md). Keep this slice to identity. Catalog, shelves, scans, task routes and client scaffolding have separate assignments.

**Owner input for live proof.** Use a development Supabase project with an active asymmetric signing key and demo identities for distinct store roles. Use the project URL and publishable key where needed to obtain a test login session. FastAPI uses the public JWKS and verified token subject. Credentials and tokens stay in the owner's local environment. If the development project or a real token is unavailable, complete automated coverage and record the live login check as pending.

## 5. Verify and hand back

| Area | Required proof |
|---|---|
| Migration and seed | On a disposable PostgreSQL database, migrate from empty to head and seed twice. Confirm constraints, row counts and grants. Verify the API role can read identity rows and cannot alter schema or memberships. |
| JWT verification | Valid signed test token, missing or malformed credentials, expired token, wrong issuer/audience/algorithm, invalid signature and unknown key ID. Verify a new valid key after JWKS refresh and fail-closed handling when verification is unavailable. |
| Store authorization | Two endpoints return only active permitted stores. Cover an inactive membership, a separate store in the same tenant, a foreign tenant, fake role claims, membership removal during a valid token's lifetime, and distinct roles for the same user across two allowed stores. Include a valid unmapped subject and a mapped user with zero memberships. |
| Contract and operations | Check success and error bodies against the frozen schemas. Confirm unchanged hashes, empty public liveness, and no changes to the existing readiness response. Record a sanitized live dev-token smoke for both routes when available. |

Run from the repo root after the new tests exist:

~~~powershell
.\scripts\check.ps1
.\scripts\check-db.ps1
uv run --frozen --package shelfpilot-api --extra dev python -m pytest -c services/api/pyproject.toml -o addopts=-ra -m integration services/api/tests/integration
uv lock --check
uv run --no-project contracts/fixtures/validate.py
Get-FileHash -Algorithm SHA256 -LiteralPath contracts/openapi.yaml,contracts/generated/typescript/schema.d.ts
git diff --check -- services/api
~~~

Set isolated DB configuration before running the new integration tests. Record the exact Alembic and seed commands and which role ran each one. Use the [bootstrap handoff](../handoffs/agent-b/P1-BE-001-I1-2026-12-14.md#reproduction-and-results) for the pinned OpenAPI/TypeScript and Windows environment commands. Run isolated Docker smoke if image build, runtime configuration, grants or Compose behavior changed.

Submit a dated `docs/handoffs/agent-b/P1-BE-002-YYYY-MM-DD.md` with the exact implementation revision, files, dependencies, migration and grants, seed results, both contract hashes, commands, test counts and any unrun checks. Keep sample responses synthetic or redacted. Return the package for review before continuing to domain data.
