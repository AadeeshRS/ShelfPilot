#!/usr/bin/env bash
set -eu

: "${SHELFPILOT_APP_PASSWORD:?Application password is required}"

psql --set=ON_ERROR_STOP=1 \
    --username "$POSTGRES_USER" \
    --dbname "$POSTGRES_DB" \
    --set=app_password="$SHELFPILOT_APP_PASSWORD" <<'SQL'
CREATE ROLE shelfpilot_app
    LOGIN NOSUPERUSER NOCREATEDB NOCREATEROLE
    PASSWORD :'app_password';
REVOKE CREATE ON SCHEMA public FROM PUBLIC;
GRANT CONNECT ON DATABASE shelfpilot TO shelfpilot_app;
GRANT USAGE ON SCHEMA public TO shelfpilot_app;
SQL
