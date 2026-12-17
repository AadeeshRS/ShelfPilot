"""Start the local stack or verify a disposable copy through Docker Compose."""

import argparse
import base64
import hashlib
import json
import os
import secrets
import subprocess
import time
from collections.abc import Callable
from pathlib import Path
from tempfile import TemporaryDirectory
from urllib.error import HTTPError, URLError
from urllib.request import Request, urlopen
from uuid import UUID

import boto3
from botocore.config import Config
from botocore.exceptions import ClientError

ROOT = Path(__file__).resolve().parents[1]
BUCKET = "shelfpilot-scans"
RUNTIME_KEYS = (
    "SHELFPILOT_REDIS_PASSWORD",
    "GARAGE_RPC_SECRET",
    "SHELFPILOT_S3_ACCESS_KEY",
    "SHELFPILOT_S3_SECRET_KEY",
)
Compose = Callable[..., subprocess.CompletedProcess[str]]


def write_credentials(path: Path, *, test: bool) -> None:
    keys = RUNTIME_KEYS + (("POSTGRES_PASSWORD", "SHELFPILOT_APP_PASSWORD") if test else ())
    descriptor = os.open(path, os.O_WRONLY | os.O_CREAT | os.O_EXCL, 0o600)
    with os.fdopen(descriptor, "w", encoding="utf-8") as stream:
        for key in keys:
            value = (
                f"GK{secrets.token_hex(16)}"
                if key == "SHELFPILOT_S3_ACCESS_KEY"
                else secrets.token_hex(32)
            )
            stream.write(f"{key}={value}\n")


def compose_command(project: str, env_file: Path, *, test: bool) -> Compose:
    command = ["docker", "compose", "--project-name", project]
    if not test:
        command.extend(("--env-file", str(ROOT / ".env.postgres")))
    command.extend(("--env-file", str(env_file), "-f", str(ROOT / "infra/compose.yaml")))
    if test:
        command.extend(("-f", str(ROOT / "infra/compose.test.yaml")))
    # Keep credentials scoped to the selected env files instead of inherited shell values.
    managed = {
        *RUNTIME_KEYS,
        "POSTGRES_PASSWORD",
        "SHELFPILOT_APP_PASSWORD",
        "SHELFPILOT_DEMO_GARAGE_HOST",
    }
    environment = {key: value for key, value in os.environ.items() if key not in managed}

    def run(*args: str, quiet: bool = False, allow_failure: bool = False):
        result = subprocess.run(
            [*command, *args],
            cwd=ROOT,
            env=environment,
            text=True,
            capture_output=quiet,
            check=False,
        )
        if result.returncode and not allow_failure:
            raise RuntimeError(f"Compose {args[0]} failed (exit {result.returncode}).")
        return result

    return run


def endpoint(compose: Compose, service: str, port: str, *, host: str = "127.0.0.1") -> str:
    address = compose("port", service, port, quiet=True).stdout.strip()
    if not address.startswith(f"{host}:") or not address.rsplit(":", 1)[-1].isdigit():
        raise RuntimeError(f"{service} must have one published port on {host}.")
    return f"http://{address}"


def http(url: str, method: str = "GET", body: bytes | None = None, headers=None):
    try:
        with urlopen(Request(url, data=body, headers=headers or {}, method=method), timeout=7) as r:
            return r.status, r.read()
    except HTTPError as error:
        with error:
            return error.code, error.read()
    except (URLError, TimeoutError):
        raise RuntimeError("Bootstrap HTTP request could not reach its endpoint.") from None


def provision_bucket(compose: Compose, credentials: dict[str, str], *, host: str = "127.0.0.1"):
    access_key = credentials["SHELFPILOT_S3_ACCESS_KEY"]
    secret_key = credentials["SHELFPILOT_S3_SECRET_KEY"]

    def garage(*args: str, allow_failure: bool = False):
        return compose(
            "exec", "-T", "garage", "/garage", *args, quiet=True, allow_failure=allow_failure
        )

    if garage("bucket", "info", BUCKET, allow_failure=True).returncode:
        garage("bucket", "create", BUCKET)
    if garage("key", "info", access_key, allow_failure=True).returncode:
        garage("key", "import", "--yes", "-n", "shelfpilot-app", access_key, secret_key)
    garage("bucket", "allow", "--read", "--write", BUCKET, "--key", access_key)

    url = endpoint(compose, "garage", "3900", host=host)
    storage = boto3.client(
        "s3",
        endpoint_url=url,
        region_name="garage",
        aws_access_key_id=access_key,
        aws_secret_access_key=secret_key,
        config=Config(
            signature_version="s3v4",
            s3={"addressing_style": "path"},
            connect_timeout=2,
            read_timeout=3,
            retries={"total_max_attempts": 1},
        ),
    )
    storage.head_bucket(Bucket=BUCKET)
    return storage, url


def check_storage(storage, url: str) -> None:
    # Test this only against the freshly generated project and empty bucket.
    try:
        storage.delete_bucket(Bucket=BUCKET)
    except ClientError as error:
        assert error.response["ResponseMetadata"]["HTTPStatusCode"] == 403
    else:
        raise AssertionError("Application storage credentials can delete the bucket.")

    fixtures = ROOT / "contracts/fixtures"
    original = (fixtures / "fixture_good_full_shelf.jpg").read_bytes()
    replacement = (fixtures / "fixture_cropped.jpg").read_bytes()
    incoming = {"Bucket": BUCKET, "Key": "incoming/bootstrap.jpg"}
    sealed = {"Bucket": BUCKET, "Key": "sealed/bootstrap.jpg"}

    def upload_request(body: bytes):
        checksum = base64.b64encode(hashlib.sha256(body).digest()).decode()
        params = incoming | {"ContentType": "image/jpeg", "ChecksumSHA256": checksum}
        signed = storage.generate_presigned_url("put_object", Params=params, ExpiresIn=30)
        return signed, {"Content-Type": "image/jpeg", "x-amz-checksum-sha256": checksum}

    signed_put, headers = upload_request(original)
    assert http(signed_put, "PUT", original, headers)[0] == 200
    head = storage.head_object(**incoming, ChecksumMode="ENABLED")
    assert head["ContentLength"] == len(original)
    assert head["ChecksumSHA256"] == headers["x-amz-checksum-sha256"]
    signed_get = storage.generate_presigned_url("get_object", Params=incoming, ExpiresIn=30)
    assert http(signed_get) == (200, original)
    assert http(f"{url}/{BUCKET}/{incoming['Key']}")[0] in {401, 403, 404}
    assert http(f"{url}/{BUCKET}?list-type=2")[0] in {401, 403, 404}
    assert http(signed_put, "PUT", replacement, headers)[0] == 400
    assert http(signed_get) == (200, original)
    storage.copy_object(**sealed, CopySource=incoming)
    renewed_put, renewed_headers = upload_request(replacement)
    assert http(renewed_put, "PUT", replacement, renewed_headers)[0] == 200
    for target, body in ((incoming, replacement), (sealed, original)):
        signed_get = storage.generate_presigned_url("get_object", Params=target, ExpiresIn=30)
        assert http(signed_get) == (200, body)
    expired_get = storage.generate_presigned_url("get_object", Params=sealed, ExpiresIn=3)
    assert http(expired_get) == (200, original)
    time.sleep(4)
    assert http(expired_get)[0] in {400, 401, 403}
    print(
        "Storage passed: bucket-owner denial, private PUT/GET and list denial, checksum, "
        "expiry and sealed-byte isolation."
    )


def check_runtime(compose: Compose) -> None:
    api = endpoint(compose, "api", "8000")
    assert http(f"{api}/healthz") == (200, b"")
    assert http(f"{api}/readyz") == (200, b"")
    compose(
        "exec",
        "-T",
        "worker",
        "python",
        "-c",
        """
import os
from redis import Redis
from rq import Queue
from rq.serializers import JSONSerializer
with Redis.from_url(os.environ["REDIS_URL"]) as connection:
    queue = Queue("scans", connection=connection, serializer=JSONSerializer)
    job = queue.enqueue("operator.add", 19, 23, result_ttl=15)
    result = job.latest_result(timeout=12)
    assert result is not None and result.return_value == 42
print("RQ worker executed a JSON-serialized smoke job.")
""",
    )
    compose(
        "exec",
        "-T",
        "api",
        "python",
        "-c",
        """
from shelfpilot_api.config import get_settings
from shelfpilot_api.database import build_engine
from sqlalchemy import text
with build_engine(get_settings()).connect() as connection:
    assert connection.scalar(text("SELECT current_user")) == "shelfpilot_app"
    public_schema = text("SELECT has_schema_privilege(current_user, 'public', 'CREATE')")
    assert connection.scalar(public_schema) is False
print("API is connected as the restricted PostgreSQL application role.")
""",
    )

    for service in ("redis", "postgres"):
        compose("stop", service)
        status, data = http(f"{api}/readyz")
        error = json.loads(data)["error"]
        assert status == 503 and error["code"] == "SERVICE_UNAVAILABLE"
        assert UUID(error["request_id"]) and error["details"]["retryable"] is True
        assert http(f"{api}/healthz") == (200, b"")
        compose("up", "-d", "--wait", "--wait-timeout", "45", service)
        assert http(f"{api}/readyz") == (200, b"")
    print("Readiness passed: empty 200, typed 503 during each dependency outage, and recovery.")


def start(compose: Compose, env_file: Path, *, test: bool) -> None:
    credentials = dict(
        line.split("=", 1) for line in env_file.read_text(encoding="utf-8").splitlines() if line
    )
    compose("config", "--quiet")
    compose("up", "-d", "--wait", "--wait-timeout", "90", "postgres", "redis", "garage")
    storage, storage_url = provision_bucket(compose, credentials)
    try:
        compose("up", "-d", "--build", "--wait", "--wait-timeout", "90", "api", "worker")
        if test:
            check_storage(storage, storage_url)
            check_runtime(compose)
            logs = compose("logs", "--no-color", quiet=True)
            log_text = logs.stdout + logs.stderr
            assert all(secret not in log_text for secret in credentials.values())
            assert "X-Amz-Signature=" not in log_text
            print("Service logs did not contain runtime credentials or signed URLs.")
        else:
            print(f"API is ready at {endpoint(compose, 'api', '8000')}/readyz.")
    finally:
        storage.close()


def main() -> None:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--test", action="store_true", help="verify a fresh isolated test stack")
    if parser.parse_args().test:
        with TemporaryDirectory(prefix="shelfpilot-bootstrap-") as directory:
            env_file = Path(directory) / ".env"
            write_credentials(env_file, test=True)
            project = f"shelfpilot-test-{secrets.token_hex(6)}"
            compose = compose_command(project, env_file, test=True)
            try:
                start(compose, env_file, test=True)
            finally:
                compose("down", "--volumes", "--timeout", "8")
        return

    env_file = ROOT / ".env.runtime"
    if not (ROOT / ".env.postgres").is_file():
        raise RuntimeError("Run scripts/setup-db.ps1 to create the development database config.")
    if not env_file.is_file():
        volumes = subprocess.check_output(
            ["docker", "volume", "ls", "--format", "{{.Name}}"], text=True
        ).splitlines()
        if {"shelfpilot-local_garage_data", "shelfpilot-local_redis_data"}.intersection(volumes):
            raise RuntimeError("Restore the development credentials for the existing volumes.")
        write_credentials(env_file, test=False)
    start(compose_command("shelfpilot-local", env_file, test=False), env_file, test=False)


if __name__ == "__main__":
    main()
