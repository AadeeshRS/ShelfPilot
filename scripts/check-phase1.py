"""Run Phase 1 integration tests with fresh, disposable Compose volumes."""

import json
import os
import secrets
import subprocess
import sys
import time
from importlib import import_module
from ipaddress import IPv4Address
from pathlib import Path
from tempfile import TemporaryDirectory
from uuid import uuid4

from dotenv import dotenv_values

bootstrap = import_module("bootstrap-runtime")
ROOT = bootstrap.ROOT


def port(compose, service: str, internal: str) -> str:
    return bootstrap.endpoint(compose, service, internal).rsplit(":", 1)[1]


def walkthrough(environment: dict[str, str], compose, *, lan_ip: str | None) -> None:
    runtime = ROOT / ".phase1-local"
    runtime.mkdir(exist_ok=True)
    accounts_path = runtime / "accounts.json"
    mapping_path = runtime / "subjects.json"
    accounts = {
        role: {
            "email": f"{role.lower()}@shelfpilot.invalid",
            "password": secrets.token_hex(12),
            "subject": str(uuid4()),
        }
        for role in ("ASSOCIATE", "MANAGER", "OTHER_ASSOCIATE", "INACTIVE_MEMBER")
    }
    accounts_path.write_text(json.dumps(accounts, indent=2), encoding="utf-8")
    mapping_path.write_text(
        json.dumps({role: account["subject"] for role, account in accounts.items()}),
        encoding="utf-8",
    )
    subprocess.run(
        [sys.executable, "-m", "shelfpilot_api.seed", "--subjects", str(mapping_path)],
        env=environment,
        check=True,
        cwd=ROOT,
    )
    compose("up", "-d", "--build", "worker")
    public_api = environment | {
        "DATABASE_URL": environment["PHASE1_TEST_API_DB"],
        "REDIS_URL": environment["PHASE1_TEST_REDIS"],
        "SUPABASE_URL": "http://127.0.0.1:8001",
        "S3_PUBLIC_ENDPOINT": environment["S3_ENDPOINT"],
        "PHASE1_TEST_ACCOUNTS": str(accounts_path),
    }
    processes = []
    try:
        for target, port_number in (
            ("phase1_issuer:create_issuer", "8001"),
            ("shelfpilot_api.main:create_app", "8000"),
        ):
            log = runtime / f"service-{port_number}.log"
            with log.open("w", encoding="utf-8") as stream:
                processes.append(
                    subprocess.Popen(
                        [
                            sys.executable,
                            "-m",
                            "uvicorn",
                            target,
                            "--factory",
                            "--app-dir",
                            "scripts",
                            "--host",
                            "0.0.0.0" if lan_ip else "127.0.0.1",
                            "--port",
                            port_number,
                            "--no-access-log",
                        ],
                        env=public_api,
                        cwd=ROOT,
                        stdout=stream,
                        stderr=subprocess.STDOUT,
                    )
                )
        print("Disposable Phase 1 walkthrough on API 8000, test issuer 8001.", flush=True)
        print("Test accounts are in .phase1-local/accounts.json (private).", flush=True)
        print(
            f"Object store {'LAN' if lan_ip else 'loopback'} port: "
            f"{environment['S3_ENDPOINT'].rsplit(':', 1)[1]}",
            flush=True,
        )
        if lan_ip:
            print(f"Phone API: http://{lan_ip}:8000 | Sign-in: http://{lan_ip}:8001", flush=True)
        while not (runtime / "stop").exists() and all(p.poll() is None for p in processes):
            time.sleep(1)
        if any(p.poll() is not None for p in processes):
            raise RuntimeError("A walkthrough service exited. Check its local service log.")
    finally:
        for process in processes:
            if process.poll() is None:
                process.terminate()
            process.wait(timeout=10)
        (runtime / "stop").unlink(missing_ok=True)
        accounts_path.unlink(missing_ok=True)
        mapping_path.unlink(missing_ok=True)


def main() -> None:
    demo = sys.argv[1:] == ["--demo"]
    lan_ip = os.environ.get("SHELFPILOT_DEMO_LAN_IP") if demo else None
    if lan_ip:
        address = IPv4Address(lan_ip)
        if not address.is_private or address.is_loopback or address.is_unspecified:
            raise ValueError("SHELFPILOT_DEMO_LAN_IP must be the PC's private Wi-Fi IPv4 address.")
    garage_host = lan_ip or "127.0.0.1"
    with TemporaryDirectory(prefix="shelfpilot-phase1-") as directory:
        private_env = Path(directory) / ".env"
        bootstrap.write_credentials(private_env, test=True)
        credentials = dotenv_values(private_env)
        new_roles = {
            "SHELFPILOT_MIGRATION_PASSWORD": secrets.token_hex(32),
            "SHELFPILOT_WORKER_PASSWORD": secrets.token_hex(32),
        }
        with private_env.open("a", encoding="utf-8") as stream:
            stream.write(f"SHELFPILOT_DEMO_GARAGE_HOST={garage_host}\n")
            stream.write(
                "WORKER_COMPOSE_DATABASE_URL=postgresql+psycopg://shelfpilot_worker:"
                + new_roles["SHELFPILOT_WORKER_PASSWORD"]
                + "@postgres:5432/shelfpilot\n"
            )
        compose = bootstrap.compose_command(
            f"shelfpilot-phase1-{uuid4().hex[:10]}",
            private_env,
            test=True,
        )
        try:
            compose("up", "-d", "--wait", "--wait-timeout", "90", "postgres", "redis", "garage")
            storage, storage_url = bootstrap.provision_bucket(
                compose, credentials, host=garage_host
            )
            storage.close()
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
                "SHELFPILOT_SKIP_DOTENV": "1",
                "MIGRATION_DATABASE_URL": "postgresql+psycopg://shelfpilot_migration:"
                + new_roles["SHELFPILOT_MIGRATION_PASSWORD"]
                + suffix,
                "PHASE1_TEST_API_DB": "postgresql+psycopg://shelfpilot_app:"
                + str(credentials["SHELFPILOT_APP_PASSWORD"])
                + suffix,
                "PHASE1_TEST_WORKER_DB": "postgresql+psycopg://shelfpilot_worker:"
                + new_roles["SHELFPILOT_WORKER_PASSWORD"]
                + suffix,
                "PHASE1_TEST_REDIS": f"redis://:{credentials['SHELFPILOT_REDIS_PASSWORD']}"
                f"@127.0.0.1:{port(compose, 'redis', '6379')}/0",
                "S3_ENDPOINT": storage_url,
                "S3_ACCESS_KEY": str(credentials["SHELFPILOT_S3_ACCESS_KEY"]),
                "S3_SECRET_KEY": str(credentials["SHELFPILOT_S3_SECRET_KEY"]),
                "FIXTURE_MANIFEST_PATH": str(ROOT / "contracts/fixtures/seed_manifest.json"),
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
            if demo:
                walkthrough(environment, compose, lan_ip=lan_ip)
                return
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
