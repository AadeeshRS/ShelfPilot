\set ON_ERROR_STOP on
\getenv migration_password SHELFPILOT_MIGRATION_PASSWORD
\getenv worker_password SHELFPILOT_WORKER_PASSWORD

SELECT format('CREATE ROLE shelfpilot_migration LOGIN PASSWORD %L', :'migration_password')
WHERE NOT EXISTS (SELECT FROM pg_roles WHERE rolname = 'shelfpilot_migration') \gexec
SELECT format('CREATE ROLE shelfpilot_worker LOGIN PASSWORD %L', :'worker_password')
WHERE NOT EXISTS (SELECT FROM pg_roles WHERE rolname = 'shelfpilot_worker') \gexec
GRANT CONNECT ON DATABASE shelfpilot TO shelfpilot_migration, shelfpilot_worker;
GRANT USAGE, CREATE ON SCHEMA public TO shelfpilot_migration;
GRANT USAGE ON SCHEMA public TO shelfpilot_worker;
