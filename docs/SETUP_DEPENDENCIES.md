# Setup dependency choices

Checked against official package metadata on 2026-11-04. These are direct pins;
uv.lock records the resolved transitive runtime/development versions and hashes.
Setuptools is also pinned in the PEP 517 build requirements.

| Dependency | Version | License | Purpose and impact |
|---|---|---|---|
| Python | 3.12 (installed 3.12 interpreter selected by uv) | PSF | Project target; isolated environment, no system interpreter replacement |
| uv | 0.12.5 | MIT OR Apache-2.0 | Existing installed tool, pinned for tested lock/install behavior; development only |
| FastAPI | 0.162.0 | MIT | API framework; brings Starlette/Pydantic transitively |
| Uvicorn | 0.54.0 | BSD-3-Clause | Local ASGI server; no server started by setup |
| HTTPX | 0.28.1 | BSD-3-Clause | In-process HTTP test transport; development only |
| Pytest | 9.2.0 | MIT | Test runner; development only |
| Ruff | 0.17.3 | MIT | Lint/format checks; development only |
| Mypy | 2.4.1 | MIT | Strict type checks; development only |
| Setuptools | 84.2.1 | MIT | Editable package build backend |
| actions/checkout | 7.0.1, immutable SHA in workflow | MIT | Official GitHub source checkout; CI only |
| actions/setup-python | 7.1.0, immutable SHA in workflow | MIT | Official GitHub Python installation; CI only |

Sources: https://pypi.org/ (per-package JSON metadata),
https://github.com/actions/checkout,
https://github.com/actions/setup-python,
https://docs.astral.sh/uv/concepts/projects/workspaces/.

The projects publish current releases; pinned metadata is not a vulnerability
audit or blanket approval of future upgrades. Re-resolve deliberately and rerun
checks when upgrading. No ML, database, storage, external LLM, mobile or web
dependencies are installed in this initial scaffold.

## Configuration lesson (2026-11-05)

Added pydantic-settings 2.16.2 (MIT; supports Python >=3.11) for typed environment/dotenv loading, and promoted the already locked Pydantic 2.14.2 (MIT) to an explicit direct dependency because config.py will import Field. Settings adds python-dotenv transitively, recorded in uv.lock. No cloud/provider extras installed. Sources: https://pypi.org/project/pydantic-settings/2.16.2/ and https://docs.pydantic.dev/latest/concepts/pydantic_settings/. Existing health behavior is unchanged. New application/config/test behavior is left for the user to type.

## PostgreSQL lesson and test-client warning (2026-11-05)

- Replaced httpx 0.28.1 with httpx2 2.16.0 (BSD-3-Clause), development only, because installed Starlette 1.10.0 explicitly prefers it. Existing 16 tests passed without deprecation warnings after the change. No warning filter added.
- SQLAlchemy 2.1.8 (MIT), direct runtime dependency: typed synchronous engine and safe SQL execution; lazy connection/no global connection at import.
- Psycopg 3.3.8 with binary extra (LGPL-3.0-only; binary distribution also bundles component licenses): PostgreSQL driver for local development. Record bundle notices before later container/distribution packaging; no cloud/provider extras installed.
- PostgreSQL official 18.6-alpine image, digest sha256:10a5c69a83035ab5239f5620d708520e8b28f5aa1f2b20143e6024532edadfb5. PostgreSQL 18 is supported; selected the official smaller Alpine variant after the Debian image download failed with EOF. Same PostgreSQL version, no pre-existing database container/data to migrate.
- Official registry metadata, package metadata and SQLAlchemy/PostgreSQL documentation checked. No application table migration or public API contract change.

Sources: https://pypi.org/project/httpx2/2.16.0/, https://pypi.org/project/SQLAlchemy/2.1.8/, https://pypi.org/project/psycopg/3.3.8/, https://www.postgresql.org/support/versioning/, https://hub.docker.com/_/postgres. Installed starlette/testclient.py was also inspected directly to verify its HTTPX2 preference.

## Contract review tooling (2026-12-12)

- Redocly CLI 2.88.0 (MIT) validates OpenAPI 3.1. openapi-typescript 7.10.1 (MIT) generates wire types, and TypeScript 5.9.3 (Apache-2.0) checks their usage. These are pinned development commands and add no application runtime dependencies. [Redocly CLI](https://www.npmjs.com/package/@redocly/cli) · [openapi-typescript releases](https://github.com/openapi-ts/openapi-typescript/releases)
- jsonschema 4.26.0 (MIT) and PyYAML 6.0.3 (MIT) validate positive and negative contract examples in an isolated uv script environment. Neither package is required to run the API. [jsonschema](https://pypi.org/project/jsonschema/4.26.0/) · [PyYAML](https://pypi.org/project/PyYAML/6.0.3/)
