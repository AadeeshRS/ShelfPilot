"""Run Phase 1 integration tests with fresh, disposable Compose volumes."""

import os
import secrets
import subprocess
import sys
from importlib import import_module
from pathlib import Path
from tempfile import TemporaryDirectory
from uuid import uuid4

from dotenv import dotenv_values

bootstrap = import_module("bootstrap-runtime")
ROOT = bootstrap.ROOT


def port(compose, service: str, internal: str) -> str:
    return bootstrap.endpoint(compose, service, internal).rsplit(":", 1)[1]


def main() -> None:
    with TemporaryDirectory(prefix="shelfpilot-phase1-") as directory:
        private_env = Path(directory) / ".env"
        bootstrap.write_credentials(private_env, test=True)
        credentials = dotenv_values(private_env)
        new_roles = {
            "SHELFPILOT_MIGRATION_PASSWORD": secrets.token_hex(32),
            "SHELFPILOT_WORKER_PASSWORD": secrets.token_hex(32),
        }
        compose = bootstrap.compose_command(
            f"shelfpilot-phase1-{uuid4().hex[:10]}",
            private_env,
            test=True,
        )
        try:
            compose("up", "-d", "--wait", "--wait-timeout", "90", "postgres", "redis", "garage")
            role_sql = (ROOT / "infra/postgres/provision-roles.sql").read_bytes()
            provision = compose("ps", "-q", "postgres", quiet=True).stdout.strip()
            command = ["docker", "exec", "-i"]
            for key in new_roles:
                command.extend(("-e", key))
            subprocess.run(
                [*command, provision, "psql", "-X", "-U", "postgres", "-d", "shelfpilot"],
                env=os.environ | new_roles,
                input=role_sql,
                check=True,
                cwd=ROOT,
            )
            suffix = f"@127.0.0.1:{port(compose, 'postgres', '5432')}/shelfpilot"
            environment = os.environ | {
                "APP_ENV": "test",
                "MIGRATION_DATABASE_URL": "postgresql+psycopg://shelfpilot_migration:"
                + new_roles["SHELFPILOT_MIGRATION_PASSWORD"]
                + suffix,
                "PHASE1_TEST_API_DB": "postgresql+psycopg://shelfpilot_app:"
                + str(credentials["SHELFPILOT_APP_PASSWORD"])
                + suffix,
                "PHASE1_TEST_WORKER_DB": "postgresql+psycopg://shelfpilot_worker:"
                + new_roles["SHELFPILOT_WORKER_PASSWORD"]
                + suffix,
            }
            subprocess.run(
                [
                    sys.executable,
                    "-m",
                    "alembic",
                    "-c",
                    "services/api/alembic.ini",
                    "upgrade",
                    "head",
                ],
                env=environment,
                check=True,
                cwd=ROOT,
            )
            subprocess.run(
                [
                    sys.executable,
                    "-m",
                    "pytest",
                    "-c",
                    "services/api/pyproject.toml",
                    "-o",
                    "addopts=-ra",
                    "-m",
                    "integration",
                    "services/api/tests/integration/phase1",
                    *sys.argv[1:],
                ],
                env=environment,
                check=True,
                cwd=ROOT,
            )
        finally:
            compose("down", "-v", "--remove-orphans")


if __name__ == "__main__":
    main()
