import json
import logging
from dataclasses import dataclass
from functools import lru_cache
from pathlib import Path
from typing import Any
from uuid import UUID, uuid5

from shelfpilot_api.config import Settings, get_settings
from shelfpilot_api.database import build_engine
from shelfpilot_api.domain import Planogram
from shelfpilot_api.errors import ApiError
from shelfpilot_api.scan_models import Anomaly, Detection, Evidence, Quality, QualityReason
from shelfpilot_api.storage import Storage, digest_matches, oriented_jpeg, scan_prefix
from sqlalchemy import Connection, RowMapping, bindparam, text
from sqlalchemy.dialects.postgresql import JSONB

logger = logging.getLogger(__name__)
MAX_ATTEMPTS = 3


@dataclass
class Result:
    quality: Quality
    version: str
    evidence: Evidence
    detections: list[Detection]
    anomalies: list[Anomaly]


@lru_cache(maxsize=2)
def manifest_for(path: Path) -> dict[str, Any]:
    manifest: dict[str, Any] = json.loads(path.read_text(encoding="utf-8"))
    return manifest


def fixture_result(
    row: RowMapping,
    manifest: dict[str, Any],
    width: int,
    height: int,
) -> Result:
    snapshot = Planogram.model_validate(row["planogram_snapshot"])
    selected = next(
        (image for image in manifest["images"] if image["sha256"] == row["sha256"]), None
    )
    reason: QualityReason = "UNSUPPORTED_FIXTURE"
    if selected:
        expected = selected["expected"]
        metadata = expected["scan"]["evidence_metadata"]
        if snapshot == Planogram.model_validate(metadata["planogram_snapshot"]) and (
            width,
            height,
        ) == (metadata["oriented_image_width"], metadata["oriented_image_height"]):
            detection_ids = {
                record["id"]: uuid5(row["id"], record["id"])
                for record in expected["detections"]["items"]
            }
            return Result(
                expected["scan"]["quality_status"],
                expected["scan"]["model_version"],
                Evidence.model_validate(metadata),
                [
                    Detection.model_validate(
                        record
                        | {
                            "id": detection_ids[record["id"]],
                            "scan_id": row["id"],
                        }
                    )
                    for record in expected["detections"]["items"]
                ],
                [
                    Anomaly.model_validate(
                        record
                        | {
                            "id": uuid5(row["id"], record["id"]),
                            "scan_id": row["id"],
                            "evidence_detection_ids": [
                                detection_ids[ref] for ref in record["evidence_detection_ids"]
                            ],
                        }
                    )
                    for record in expected["anomalies"]["items"]
                ],
            )
        reason = "ALIGNMENT_UNRELIABLE"
    return Result(
        "INCONCLUSIVE",
        manifest["fixture_version"],
        Evidence(
            oriented_image_width=width,
            oriented_image_height=height,
            quality_reason_codes=[reason],
            preprocessing_version="1",
            rule_version="1",
            reference_gallery_version=None,
            planogram_snapshot=snapshot,
        ),
        [],
        [],
    )


def claim(db: Connection, scan_id: UUID) -> RowMapping | None:
    return (
        db.execute(
            text("""
        UPDATE scans s
        SET status='PROCESSING',attempt_count=attempt_count+1,
            lease_until=clock_timestamp()+interval '60 seconds',
            updated_at=now(),version=version+1
        FROM stores t
        WHERE t.id=s.store_id AND s.id=:id AND s.status='QUEUED' AND s.attempt_count<:attempts
        RETURNING s.*,t.tenant_id
    """),
            {"id": scan_id, "attempts": MAX_ATTEMPTS},
        )
        .mappings()
        .one_or_none()
    )


def publish(db: Connection, scan_id: UUID, generation: int, result: Result) -> bool:
    updated = db.execute(
        text("""
        UPDATE scans SET status='ANALYZED',lease_until=NULL,quality_status=:quality,
            inference_source='fixture',model_version=:model,evidence_metadata=:metadata,
            anomaly_count=:count,updated_at=now(),version=version+1
        WHERE id=:id AND status='PROCESSING' AND attempt_count=:generation
          AND lease_until>clock_timestamp()
        RETURNING id
    """).bindparams(bindparam("metadata", type_=JSONB)),
        {
            "id": scan_id,
            "generation": generation,
            "quality": result.quality,
            "model": result.version,
            "metadata": result.evidence.model_dump(mode="json"),
            "count": len(result.anomalies),
        },
    ).scalar_one_or_none()
    if updated is None:
        return False
    if result.detections:
        db.execute(
            text("""
            INSERT INTO detections (id,scan_id,detection_index,evidence)
            VALUES (:id,:scan,:index,:evidence)
        """).bindparams(bindparam("evidence", type_=JSONB)),
            [
                {
                    "id": detection.id,
                    "scan": scan_id,
                    "index": index,
                    "evidence": detection.model_dump(mode="json"),
                }
                for index, detection in enumerate(result.detections)
            ],
        )
    if result.anomalies:
        db.execute(
            text("""
            INSERT INTO anomalies (id,scan_id,type,status,planogram_slot_id,evidence)
            VALUES (:id,:scan,:kind,:status,:slot,:evidence)
        """).bindparams(bindparam("evidence", type_=JSONB)),
            [
                {
                    "id": item.id,
                    "scan": scan_id,
                    "kind": item.type,
                    "status": item.status,
                    "slot": item.planogram_slot_id,
                    "evidence": item.model_dump(mode="json"),
                }
                for item in result.anomalies
            ],
        )
    return True


def evaluate(settings: Settings, row: RowMapping) -> Result:
    prefix = scan_prefix(row["tenant_id"], row["store_id"], row["id"])
    data = Storage(settings).read(prefix + "/sealed.jpg", row["size_bytes"])
    if not digest_matches(data, row["size_bytes"], row["sha256"]):
        raise ApiError(422, reason_code="SEALED_CHECKSUM_MISMATCH")
    _, width, height = oriented_jpeg(data, settings.image_max_pixels)
    return fixture_result(row, manifest_for(settings.fixture_manifest_path), width, height)


def process_scan(scan_id: str) -> None:
    settings = get_settings()
    engine = build_engine(settings)
    resource_id = UUID(scan_id)
    try:
        with engine.begin() as db:
            row = claim(db, resource_id)
        if row is None:
            return
        try:
            result = evaluate(settings, row)
            with engine.begin() as db:
                done = publish(db, resource_id, row["attempt_count"], result)
            if done:
                logger.info("scan_analyzed scan_id=%s quality=%s", scan_id, result.quality)
        except Exception as error:
            # The relay recovers transient failures and failed processes after the lease date.
            logger.warning(
                "scan_attempt_failed scan_id=%s failure=%s", scan_id, type(error).__name__
            )
            if isinstance(error, ApiError) and error.status == 422:
                with engine.begin() as db:
                    db.execute(
                        text("""
                        UPDATE scans SET status='FAILED',error_code='SEALED_IMAGE_INVALID',
                            lease_until=NULL,version=version+1,updated_at=now()
                        WHERE id=:id AND status='PROCESSING' AND attempt_count=:generation
                          AND lease_until>clock_timestamp()
                    """),
                        {"id": resource_id, "generation": row["attempt_count"]},
                    )
    finally:
        engine.dispose()
