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
The local object-storage choice is still open in the [decision register](../docs/planning/09_DECISIONS_AND_BLOCKERS.md).
