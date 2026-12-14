from typing import Annotated
from uuid import UUID

from fastapi import APIRouter, Query
from sqlalchemy import text

from shelfpilot_api.identity import DB, StoreScope
from shelfpilot_api.pagination import Cursor, Limit, Page, page_results, seek
from shelfpilot_api.scan_models import Anomaly, AnomalyStatus, AnomalyType, Detection, DetectionList
from shelfpilot_api.scans import owned_scan

router = APIRouter(prefix="/v1/stores/{store_id}")


@router.get("/scans/{scan_id}/detections", operation_id="listScanDetections")
def list_detections(scan_id: UUID, scope: StoreScope, db: DB) -> DetectionList:
    owned_scan(db, scope, scan_id)
    rows = db.scalars(
        text("""
        SELECT evidence FROM detections WHERE scan_id=:scan ORDER BY detection_index
    """),
        {"scan": scan_id},
    )
    return DetectionList(items=[Detection.model_validate(row) for row in rows])


@router.get("/anomalies", operation_id="listAnomalies")
def list_anomalies(
    scope: StoreScope,
    db: DB,
    limit: Limit = 50,
    cursor: Cursor = None,
    scan_id: Annotated[UUID | None, Query()] = None,
    status: Annotated[AnomalyStatus | None, Query()] = None,
    kind: Annotated[AnomalyType | None, Query(alias="type")] = None,
) -> Page[Anomaly]:
    fingerprint = ("anomalies", scope.store_id, scope.user_id, scope.role, scan_id, status, kind)
    rows = db.execute(
        text("""
        SELECT a.id,a.created_at,a.evidence ->> 'scan_id' AS scan_id,a.type,a.status,
            a.planogram_slot_id,a.evidence ->> 'expected_facings' AS expected_facings,
            a.evidence ->> 'observed_facings' AS observed_facings,
            a.evidence ->> 'confidence_band' AS confidence_band,
            a.evidence -> 'evidence_detection_ids' AS evidence_detection_ids,
            a.evidence ->> 'version' AS version
        FROM anomalies a JOIN scans s ON s.id=a.scan_id
        WHERE s.store_id=:store AND (:wide OR s.actor_user_id=:actor)
          AND (CAST(:scan AS uuid) IS NULL OR a.scan_id=:scan)
          AND (CAST(:state AS text) IS NULL OR a.status=:state)
          AND (CAST(:kind AS text) IS NULL OR a.type=:kind)
          AND (CAST(:before AS timestamptz) IS NULL OR (a.created_at,a.id) < (:before,:before_id))
        ORDER BY a.created_at DESC,a.id DESC LIMIT :limit
    """),
        {
            "store": scope.store_id,
            "actor": scope.user_id,
            "wide": scope.role != "ASSOCIATE",
            "scan": scan_id,
            "state": status,
            "kind": kind,
            "limit": limit + 1,
        }
        | seek(cursor, fingerprint),
    ).mappings()
    return page_results(rows, Anomaly, limit, fingerprint)
