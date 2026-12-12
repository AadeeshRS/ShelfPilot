# Infrastructure

The local Compose stack runs PostgreSQL with a named data volume and a
loopback-only port. From the repository root:

~~~powershell
.\scripts\setup-db.ps1
.\scripts\check-db.ps1
~~~

If Windows or another process blocks port 5433, add
`SHELFPILOT_POSTGRES_PORT=15433` to the ignored `.env.postgres` and update only the
port in the `DATABASE_URL` in `.env.database` to match. Then rerun setup. Keep
both password values and the existing data volume.

To stop PostgreSQL and retain its data, run
`docker compose --env-file .env.postgres -f infra/compose.yaml stop postgres`.

## Phase 1 bootstrap

After database setup, start the API, Redis, RQ worker, and the approved
Linux amd64 Garage service from the repository root. Use Docker Compose
2.24.4 or newer.

~~~powershell
uv run --frozen --package shelfpilot-api --extra dev python scripts/bootstrap-runtime.py
~~~

The script generates the ignored `.env.runtime` on first use and provisions a
private `shelfpilot-scans` bucket with a read/write application key. Keep the
credential file with the development volumes. The API and S3 ports bind to
loopback, defaulting to 8000 and 3900. Set `SHELFPILOT_API_PORT` or
`SHELFPILOT_S3_PORT` to change these ports. Redis has no published port. Garage
RPC stays on container loopback and its HTTP administration interface is disabled.

`GET /healthz` returns an empty 200 while the API is alive. `GET /readyz` checks
the restricted PostgreSQL connection and authenticated Redis ping under a
five-second deadline. If either fails, it returns the contracted 503 error.

Run the isolated startup and private-storage checks with:

~~~powershell
uv run --frozen --package shelfpilot-api --extra dev python scripts/bootstrap-runtime.py --test
~~~

This creates a randomly named Compose project with its own credentials,
volumes, and loopback ports. It verifies a worker job, readiness across
dependency outages, private signed access and checksum enforcement, expiry,
sealed bytes, and log redaction. It removes its own containers and volumes
on exit.

Only the approved Garage build is supported locally and in ephemeral CI.
See the [storage disposition](../docs/15_ADR.md#d04-amendment-for-review-2026-12-12).
