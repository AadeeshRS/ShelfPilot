import logging
from typing import Annotated
from uuid import UUID, uuid4

from fastapi import APIRouter, Depends, Query, Request, Response
from pydantic import AwareDatetime
from sqlalchemy import Connection, RowMapping, bindparam, text
from sqlalchemy.dialects.postgresql import JSONB

from shelfpilot_api.config import Settings
from shelfpilot_api.domain import planogram
from shelfpilot_api.errors import ApiError, RequestId
from shelfpilot_api.idempotency import IdempotencyKey, Replay
from shelfpilot_api.identity import DB, Scope, StoreScope
from shelfpilot_api.pagination import Cursor, Limit, Page, page_results, seek
from shelfpilot_api.scan_models import (
    CreatedScan,
    CreateScan,
    ImageAccess,
    Scan,
    ScanStatus,
    UploadComplete,
    UploadIntent,
)
from shelfpilot_api.storage import Storage, digest_matches, oriented_jpeg, scan_prefix

router = APIRouter(prefix="/v1/stores/{store_id}")
logger = logging.getLogger("uvicorn.error").getChild(__name__)


def settings_for(request: Request) -> Settings:
    return request.app.state.settings  # type: ignore[no-any-return]


RequestSettings = Annotated[Settings, Depends(settings_for)]


def owned_scan(db: Connection, scope: Scope, scan_id: UUID, lock: bool = False) -> RowMapping:
    row = (
        db.execute(
            text(
                """
        SELECT * FROM scans WHERE store_id=:store AND id=:scan
        AND (:wide OR actor_user_id=:actor)
    """
                + (" FOR UPDATE" if lock else "")
            ),
            {
                "store": scope.store_id,
                "scan": scan_id,
                "wide": scope.role != "ASSOCIATE",
                "actor": scope.user_id,
            },
        )
        .mappings()
        .one_or_none()
    )
    if row is None:
        raise ApiError(404)
    return row


@router.post("/scans", operation_id="createScan", status_code=201)
def create_scan(
    payload: CreateScan,
    scope: StoreScope,
    db: DB,
    key: IdempotencyKey,
    settings: RequestSettings,
    request_id: RequestId,
    response: Response,
) -> CreatedScan:
    response.headers["Cache-Control"] = "no-store"
    replay = Replay(db, scope, "/scans", key, payload)
    cached = replay.lookup(CreatedScan, 201)
    if cached:
        return cached
    snapshot = planogram(db, scope.store_id, payload.shelf_id)
    if payload.image.size_bytes > settings.image_max_bytes:
        raise ApiError(422, reason_code="IMAGE_TOO_LARGE")
    scan = uuid4()
    intent = Storage(settings).upload_intent(
        scan_prefix(scope.tenant_id, scope.store_id, scan),
        payload.image.sha256,
        payload.image.size_bytes,
    )
    db.execute(
        text("""
        INSERT INTO scans
        (id,store_id,shelf_id,actor_user_id,planogram_version_id,planogram_snapshot,sha256,size_bytes)
        VALUES (:scan,:store,:shelf,:actor,:planogram,:snapshot,:digest,:size)
    """).bindparams(bindparam("snapshot", type_=JSONB)),
        {
            "scan": scan,
            "store": scope.store_id,
            "shelf": payload.shelf_id,
            "actor": scope.user_id,
            "planogram": snapshot.id,
            "snapshot": snapshot.model_dump(mode="json"),
            "digest": payload.image.sha256,
            "size": payload.image.size_bytes,
        },
    )
    result = CreatedScan(scan_id=scan, upload=intent)
    replay.remember(result, 201)
    db.commit()
    logger.info("scan_created scan_id=%s request_id=%s", scan, request_id)
    return result


@router.post("/scans/{scan_id}/upload-intent", operation_id="renewScanUploadIntent")
def renew_upload(
    scan_id: UUID,
    scope: StoreScope,
    db: DB,
    settings: RequestSettings,
    response: Response,
) -> UploadIntent:
    row = owned_scan(db, scope, scan_id)
    if row["status"] != "CREATED":
        raise ApiError(409, reason_code="UPLOAD_ALREADY_FINALIZED")
    response.headers["Cache-Control"] = "no-store"
    return Storage(settings).upload_intent(
        scan_prefix(scope.tenant_id, scope.store_id, scan_id),
        row["sha256"],
        row["size_bytes"],
    )


@router.post("/scans/{scan_id}/upload-complete", operation_id="completeScanUpload", status_code=202)
def complete_upload(
    scan_id: UUID,
    payload: UploadComplete,
    scope: StoreScope,
    db: DB,
    key: IdempotencyKey,
    settings: RequestSettings,
    request_id: RequestId,
) -> Scan:
    row = owned_scan(db, scope, scan_id, lock=True)
    replay = Replay(db, scope, f"/scans/{scan_id}/upload-complete", key, payload)
    cached = replay.lookup(Scan, 202)
    if cached:
        return cached
    if row["status"] != "CREATED":
        raise ApiError(409, reason_code="UPLOAD_ALREADY_FINALIZED")
    if row["sha256"] != payload.sha256:
        raise ApiError(422, reason_code="CHECKSUM_MISMATCH")
    prefix = scan_prefix(scope.tenant_id, scope.store_id, scan_id)
    storage = Storage(settings)
    data = storage.read(prefix + "/incoming.jpg", row["size_bytes"], incoming=True)
    if not digest_matches(data, row["size_bytes"], row["sha256"]):
        raise ApiError(422, reason_code="CHECKSUM_MISMATCH")
    oriented, _, _ = oriented_jpeg(data, settings.image_max_pixels)
    storage.write(prefix + "/sealed.jpg", data)
    storage.write(prefix + "/oriented.jpg", oriented)
    result = Scan.model_validate(
        db.execute(
            text("""
        UPDATE scans SET status='QUEUED',version=version+1,updated_at=now()
        WHERE id=:scan RETURNING *
    """),
            {"scan": scan_id},
        )
        .mappings()
        .one()
    )
    db.execute(text("INSERT INTO outbox_events (scan_id) VALUES (:scan)"), {"scan": scan_id})
    replay.remember(result, 202)
    db.commit()
    logger.info("scan_queued scan_id=%s request_id=%s", scan_id, request_id)
    return result


@router.get("/scans/{scan_id}", operation_id="getScan")
def get_scan(scan_id: UUID, scope: StoreScope, db: DB) -> Scan:
    return Scan.model_validate(owned_scan(db, scope, scan_id))


@router.get("/scans/{scan_id}/image-access", operation_id="getScanImageAccess")
def image_access(
    scan_id: UUID,
    scope: StoreScope,
    db: DB,
    settings: RequestSettings,
    response: Response,
) -> ImageAccess:
    row = owned_scan(db, scope, scan_id)
    if row["status"] == "CREATED":
        raise ApiError(409, reason_code="IMAGE_NOT_READY")
    response.headers["Cache-Control"] = "no-store"
    return Storage(settings).image_access(scan_prefix(scope.tenant_id, scope.store_id, scan_id))


@router.get("/scans", operation_id="listScans")
def list_scans(
    scope: StoreScope,
    db: DB,
    limit: Limit = 50,
    cursor: Cursor = None,
    status: Annotated[ScanStatus | None, Query()] = None,
    created_after: Annotated[AwareDatetime | None, Query()] = None,
    created_before: Annotated[AwareDatetime | None, Query()] = None,
) -> Page[Scan]:
    if created_after and created_before and created_after >= created_before:
        raise ApiError(422)
    fingerprint = (
        "scans",
        scope.store_id,
        scope.user_id,
        scope.role,
        status,
        created_after,
        created_before,
    )
    rows = db.execute(
        text("""
        SELECT * FROM scans WHERE store_id=:store AND (:wide OR actor_user_id=:actor)
          AND (CAST(:state AS text) IS NULL OR status=:state)
          AND (CAST(:start_at AS timestamptz) IS NULL OR created_at >= :start_at)
          AND (CAST(:end_at AS timestamptz) IS NULL OR created_at < :end_at)
          AND (CAST(:before AS timestamptz) IS NULL OR (created_at,id) < (:before,:before_id))
        ORDER BY created_at DESC,id DESC LIMIT :limit
    """),
        {
            "store": scope.store_id,
            "actor": scope.user_id,
            "wide": scope.role != "ASSOCIATE",
            "state": status,
            "start_at": created_after,
            "end_at": created_before,
            "limit": limit + 1,
        }
        | seek(cursor, fingerprint),
    ).mappings()
    return page_results(rows, Scan, limit, fingerprint)
