"""Exercise the disposable walkthrough API when preparing client evidence."""

import argparse
import json
import time
from hashlib import sha256
from io import BytesIO
from pathlib import Path
from urllib.error import HTTPError
from urllib.request import Request, urlopen
from uuid import uuid4

from PIL import Image

ROOT = Path(__file__).resolve().parents[1]
API = "http://127.0.0.1:8000"
ISSUER = "http://127.0.0.1:8001/auth/v1"
STORE = "/v1/stores/20000000-0000-4000-8000-000000000001"
SHELF = "40000000-0000-4000-8000-000000000001"


def send(url, method="GET", body=None, headers=None):
    if isinstance(body, dict):
        body = json.dumps(body).encode()
        headers = (headers or {}) | {"Content-Type": "application/json"}
    try:
        with urlopen(
            Request(url, method=method, data=body, headers=headers or {}), timeout=12
        ) as r:
            payload = r.read()
            return (
                json.loads(payload) if r.headers.get_content_type() == "application/json" else None
            )
    except HTTPError as error:
        raise RuntimeError(f"HTTP {error.code} during {method}.") from None


def bearer(role):
    accounts = json.loads((ROOT / ".phase1-local/accounts.json").read_text(encoding="utf-8"))
    account = accounts[role]
    result = send(
        ISSUER + "/token?grant_type=password",
        "POST",
        {
            "email": account["email"],
            "password": account["password"],
        },
    )
    return {"Authorization": "Bearer " + result["access_token"]}


def upload(data, auth):
    key = auth | {"Idempotency-Key": str(uuid4())}
    checksum = sha256(data).hexdigest()
    intent = send(
        API + STORE + "/scans",
        "POST",
        {
            "shelf_id": SHELF,
            "image": {
                "content_type": "image/jpeg",
                "size_bytes": len(data),
                "sha256": checksum,
            },
        },
        key,
    )
    send(intent["upload"]["url"], "PUT", data, intent["upload"]["required_headers"])
    url = API + STORE + "/scans/" + intent["scan_id"]
    send(url + "/upload-complete", "POST", {"sha256": checksum}, key)
    for _ in range(50):
        scan = send(url, headers=auth)
        if scan["status"] in {"ANALYZED", "FAILED"}:
            assert scan["status"] == "ANALYZED", scan["error_code"]
            return scan
        time.sleep(0.5)
    raise RuntimeError("Timed out waiting for scan analysis.")


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("action", choices=["upload", "finish-task", "summary", "scans"])
    action = parser.parse_args().action
    associate = bearer("ASSOCIATE")
    if action == "upload":
        fixture = ROOT / "contracts/fixtures"
        generated = BytesIO()
        Image.new("RGB", (120, 240), "#3d796c").save(generated, format="JPEG")
        inputs = [
            ((fixture / "fixture_good_full_shelf.jpg").read_bytes(), [], 1),
            ((fixture / "fixture_cropped.jpg").read_bytes(), ["INCOMPLETE_COVERAGE"], 0),
            (generated.getvalue(), ["UNSUPPORTED_FIXTURE"], 0),
        ]
        for data, expected_reason, expected_count in inputs:
            scan = upload(data, associate)
            reasons = scan["evidence_metadata"]["quality_reason_codes"]
            assert reasons == expected_reason and scan["anomaly_count"] == expected_count
            print(
                json.dumps(
                    {
                        field: scan[field]
                        for field in (
                            "id",
                            "status",
                            "quality_status",
                            "anomaly_count",
                            "inference_source",
                        )
                    }
                    | {"reasons": reasons}
                )
            )
    elif action == "finish-task":
        tasks = send(API + STORE + "/tasks", headers=associate)["items"]
        (task,) = tasks
        for state in ("IN_PROGRESS", "DONE"):
            headers = associate | {"If-Match": f'"{task["version"]}"'}
            task = send(API + STORE + "/tasks/" + task["id"], "PATCH", {"status": state}, headers)
        assert task["status"] == "DONE"
        print(
            json.dumps(
                {"task_id": task["id"], "status": task["status"], "version": task["version"]}
            )
        )
    elif action == "scans":
        manager = bearer("MANAGER")
        scans = send(API + STORE + "/scans", headers=manager)["items"]
        for scan in scans:
            source = API + STORE + "/scans/" + scan["id"]
            detection_total = len(send(source + "/detections", headers=manager)["items"])
            print(
                json.dumps(
                    {
                        field: scan[field]
                        for field in (
                            "id",
                            "status",
                            "quality_status",
                            "anomaly_count",
                            "inference_source",
                            "model_version",
                        )
                    }
                    | {
                        "detections": detection_total,
                        "reasons": (scan["evidence_metadata"] or {}).get(
                            "quality_reason_codes", []
                        ),
                    }
                )
            )
    else:
        print(json.dumps(send(API + STORE + "/metrics/summary", headers=bearer("MANAGER"))))


if __name__ == "__main__":
    main()
