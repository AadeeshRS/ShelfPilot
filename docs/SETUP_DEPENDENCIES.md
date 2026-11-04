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
