import os
from concurrent.futures import ThreadPoolExecutor
from hashlib import sha256
from io import BytesIO
from urllib.error import HTTPError
from urllib.request import Request, urlopen
from uuid import UUID, uuid4

import pytest
from conftest import ROOT
from fastapi import Header
from fastapi.testclient import TestClient
from PIL import Image
from redis import Redis
from redis.exceptions import RedisError
from rq import Queue, SimpleWorker
from rq.serializers import JSONSerializer
from rq.timeouts import TimerDeathPenalty
from shelfpilot_api.config import Settings, get_settings
from shelfpilot_api.database import build_engine
from shelfpilot_api.identity import verified_subject
from shelfpilot_api.main import create_app
from shelfpilot_api.storage import Storage, scan_prefix
from shelfpilot_worker.analysis import claim, evaluate, publish
from shelfpilot_worker.relay import dispatch, recover
from sqlalchemy import Engine, text

pytestmark = pytest.mark.integration


class QueueWorker(SimpleWorker):
    death_penalty_class = TimerDeathPenalty


def test_private_scans_through_real_queue(
    seeded: None,
    migration_engine: Engine,
    ids: dict[str, UUID],
    subjects: dict[str, UUID],
    monkeypatch: pytest.MonkeyPatch,
) -> None:
    monkeypatch.setenv("DATABASE_URL", os.environ["PHASE1_TEST_API_DB"])
    app = create_app()

    def test_subject(authorization: str = Header()) -> UUID:
        return subjects[authorization]

    app.dependency_overrides[verified_subject] = test_subject
    client = TestClient(app)
    base = f"/v1/stores/{ids['DEMO_STORE']}"
    settings = get_settings()
    worker_url = os.environ["PHASE1_TEST_WORKER_DB"]
    worker = build_engine(Settings(database_url=worker_url))
    monkeypatch.setenv("DATABASE_URL", worker_url)
    get_settings.cache_clear()
    storage = Storage(settings)
    fixture_dir = ROOT / "contracts/fixtures"
    full = (fixture_dir / "fixture_good_full_shelf.jpg").read_bytes()
    crop = (fixture_dir / "fixture_cropped.jpg").read_bytes()
    generated = BytesIO()
    Image.new("RGB", (120, 240), "orange").save(generated, format="JPEG")

    def upload(data: bytes, create_key: str) -> tuple[str, dict[str, str]]:
        digest = sha256(data).hexdigest()
        headers = {"Authorization": "ASSOCIATE", "Idempotency-Key": create_key}
        body = {
            "shelf_id": str(ids["SHELF_A1"]),
            "image": {
                "sha256": digest,
                "size_bytes": len(data),
                "content_type": "image/jpeg",
            },
        }
        created = client.post(f"{base}/scans", headers=headers, json=body)
        assert created.status_code == 201, created.json().get("error")
        initial = created.json()
        assert client.post(f"{base}/scans", headers=headers, json=body).json() == initial
        changed = body | {"image": body["image"] | {"size_bytes": len(data) + 1}}
        assert client.post(f"{base}/scans", headers=headers, json=changed).status_code == 409
        scan_url = f"{base}/scans/{initial['scan_id']}"
        assert client.get(scan_url, headers={"Authorization": "OTHER_ASSOCIATE"}).status_code == 404
        assert client.get(scan_url + "/image-access", headers=headers).status_code == 409
        renewed = client.post(scan_url + "/upload-intent", headers=headers)
        assert renewed.status_code == 200
        intent = renewed.json()
        with urlopen(
            Request(
                intent["url"],
                method="PUT",
                data=data,
                headers=intent["required_headers"],
            ),
            timeout=6,
        ) as uploaded:
            assert uploaded.status == 200
        return scan_url, {"sha256": digest}

    try:
        with Redis.from_url(os.environ["PHASE1_TEST_REDIS"]) as redis:
            queue = Queue("scans", connection=redis, serializer=JSONSerializer)
            test_worker = QueueWorker([queue], connection=redis, serializer=JSONSerializer)
            scan_urls: list[str] = []
            for index, data in enumerate((full, crop, generated.getvalue())):
                scan_url, complete = upload(data, f"create-{index}")
                scan_urls.append(scan_url)
                scan_id = UUID(scan_url.rsplit("/", 1)[1])
                if index == 2:
                    replacement = uuid4()
                    with migration_engine.begin() as db:
                        db.execute(
                            text("""
                            INSERT INTO planogram_versions (id,shelf_id,version_number,effective_at)
                            VALUES (:id,:shelf,2,now())
                        """),
                            {"id": replacement, "shelf": ids["SHELF_A1"]},
                        )
                        db.execute(
                            text("""
                            UPDATE shelves SET current_planogram_version_id=:id WHERE id=:shelf
                        """),
                            {"id": replacement, "shelf": ids["SHELF_A1"]},
                        )

                def finalize(key: str):
                    return client.post(
                        scan_url + "/upload-complete",
                        json=complete,
                        headers={
                            "Authorization": "ASSOCIATE",
                            "Idempotency-Key": key,
                        },
                    )

                with ThreadPoolExecutor(max_workers=3) as pool:
                    first, replay, competing = list(
                        pool.map(
                            finalize,
                            [f"complete-{index}", f"complete-{index}", f"competing-{index}"],
                        )
                    )
                if competing.status_code == 202:
                    assert first.status_code == replay.status_code == 409
                    first = competing
                    replay = finalize(f"competing-{index}")
                assert first.status_code == replay.status_code == 202, first.json().get("error")
                assert first.json() == replay.json()
                prefix = scan_prefix(ids["DEMO_TENANT"], ids["DEMO_STORE"], scan_id)
                storage.write(prefix + "/incoming.jpg", crop)
                manager = {"Authorization": "MANAGER"}
                image = client.get(scan_url + "/image-access", headers=manager).json()
                with urlopen(image["url"], timeout=6) as photo:
                    assert Image.open(photo).format == "JPEG"
                with pytest.raises(HTTPError) as private:
                    urlopen(image["url"].split("?")[0], timeout=6)
                assert private.value.code in {401, 403, 404}
                if index == 0:
                    with monkeypatch.context() as outage:

                        def unavailable(*args, **kwargs):
                            raise RedisError("simulated Redis outage")

                        outage.setattr(queue, "enqueue", unavailable)
                        with pytest.raises(RedisError), worker.begin() as db:
                            dispatch(db, queue)
                    with worker.begin() as db:
                        old = claim(db, scan_id)
                    assert old is not None
                    stale_result = evaluate(get_settings(), old)
                    with migration_engine.begin() as db:
                        db.execute(
                            text("UPDATE scans SET lease_until=now() WHERE id=:id"), {"id": scan_id}
                        )
                    with worker.begin() as db:
                        recover(db)
                    with worker.begin() as db:
                        replacement_claim = claim(db, scan_id)
                        assert replacement_claim is not None
                        assert replacement_claim["attempt_count"] == old["attempt_count"] + 1
                        assert not publish(db, scan_id, old["attempt_count"], stale_result)
                    with migration_engine.begin() as db:
                        db.execute(
                            text("UPDATE scans SET lease_until=now() WHERE id=:id"), {"id": scan_id}
                        )
                    with worker.begin() as db:
                        recover(db)
                        dispatch(db, queue)
                else:
                    with worker.begin() as db:
                        dispatch(db, queue)
                queue.enqueue("shelfpilot_worker.analysis.process_scan", str(scan_id))
                assert test_worker.work(burst=True, logging_level="WARNING")
                result = client.get(scan_url, headers=manager).json()
                assert result["status"] == "ANALYZED", result
                assert result["planogram_version_id"] == str(ids["PLANOGRAM_V1"])
                assert (
                    result["inference_source"] == "fixture"
                    and result["model_version"] == "fixture-1"
                )
                reasons = result["evidence_metadata"]["quality_reason_codes"]
                assert reasons == [[], ["INCOMPLETE_COVERAGE"], ["UNSUPPORTED_FIXTURE"]][index]
                detections = client.get(scan_url + "/detections", headers=manager).json()["items"]
                assert len(detections) == [5, 4, 0][index]
                anomalies = client.get(
                    f"{base}/anomalies?scan_id={scan_id}", headers=manager
                ).json()
                assert len(anomalies["items"]) == (index == 0)
                if index == 0:
                    candidate = anomalies["items"][0]
                    assert candidate["status"] == "OPEN"
                    assert (candidate["observed_facings"], candidate["expected_facings"]) == (2, 4)
                print(
                    f"scan_id={scan_id} quality={result['quality_status']} "
                    f"detections={len(detections)} anomalies={len(anomalies['items'])}"
                )
            page = client.get(f"{base}/scans?limit=1", headers=manager).json()
            assert len(page["items"]) == 1 and page["next_cursor"]
            next_page = client.get(
                f"{base}/scans",
                params={
                    "limit": 1,
                    "cursor": page["next_cursor"],
                },
                headers=manager,
            ).json()
            assert next_page["items"][0]["id"] != page["items"][0]["id"]
            assert (
                client.get(
                    f"{base}/scans",
                    params={"cursor": page["next_cursor"]},
                    headers={"Authorization": "ASSOCIATE"},
                ).status_code
                == 422
            )
            summary = client.get(f"{base}/metrics/summary", headers=manager).json()
            assert (summary["scans_today"], summary["open_anomalies"]) == (3, 1)
            with migration_engine.connect() as db:
                assert db.scalar(text("SELECT count(*) FROM outbox_events")) == 3
                assert db.scalar(text("SELECT count(*) FROM scans")) == 3
                assert db.scalar(text("SELECT sum(on_hand) FROM inventory_snapshots")) == 192
    finally:
        app.state.engine.dispose()
        worker.dispose()
