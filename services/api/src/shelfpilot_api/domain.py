import json
from collections import Counter
from datetime import UTC, datetime, time, timedelta
from typing import Annotated, Literal
from uuid import UUID
from zoneinfo import ZoneInfo

from fastapi import APIRouter, Header, Query
from pydantic import BaseModel, ConfigDict, model_validator
from sqlalchemy import Connection, text

from shelfpilot_api.errors import ApiError, RequestId
from shelfpilot_api.identity import DB, StoreScope
from shelfpilot_api.pagination import Cursor, Limit, Page, page_results, seek

router = APIRouter(prefix="/v1/stores/{store_id}")
TaskStatus = Literal["OPEN", "IN_PROGRESS", "DONE", "CANCELLED"]


class Shelf(BaseModel):
    id: UUID
    store_id: UUID
    code: str
    zone: str
    current_planogram_version_id: UUID


class Product(BaseModel):
    id: UUID
    sku_code: str
    name: str
    active: bool
    barcode: str | None


class ShelfList(BaseModel):
    items: list[Shelf]


class ProductList(BaseModel):
    items: list[Product]


class Slot(BaseModel):
    id: UUID
    row_no: int
    col_no: int
    product_id: UUID
    expected_facings: int
    zone_polygon: list[tuple[float, float]]


class Planogram(BaseModel):
    id: UUID
    shelf_id: UUID
    version_number: int
    slots: list[Slot]


class Task(BaseModel):
    id: UUID
    store_id: UUID
    shelf_id: UUID
    proposal_id: UUID | None
    product_id: UUID
    quantity: int
    status: TaskStatus
    assignee_user_id: UUID | None
    version: int
    created_at: datetime
    updated_at: datetime


class TaskUpdate(BaseModel):
    model_config = ConfigDict(extra="forbid")
    status: Literal["IN_PROGRESS", "DONE", "CANCELLED"] | None = None
    assignee_user_id: UUID | None = None
    note: str | None = None

    @model_validator(mode="after")
    def validate_change(self) -> "TaskUpdate":
        fields = self.model_fields_set
        if ("status" in fields and self.status is None) or ("note" in fields and self.note is None):
            raise ValueError("Explicit null is only supported for assignee_user_id.")
        if not fields & {"status", "assignee_user_id"}:
            raise ValueError("Provide a status or assignment change.")
        return self


class Metrics(BaseModel):
    scans_today: int
    open_anomalies: int
    pending_approvals: int
    tasks_open: int
    tasks_in_progress: int
    scan_failures_today: int
    computed_at: datetime
    tasks_done: int
    tasks_cancelled: int
    window_start: datetime
    window_end: datetime
    timezone: str


@router.get("/shelves", operation_id="listShelves")
def list_shelves(scope: StoreScope, db: DB) -> ShelfList:
    rows = db.execute(
        text("""
        SELECT id,store_id,code,zone,current_planogram_version_id FROM shelves
        WHERE store_id=:store AND active AND current_planogram_version_id IS NOT NULL
        ORDER BY code
    """),
        {"store": scope.store_id},
    ).mappings()
    return ShelfList(items=[Shelf.model_validate(row) for row in rows])


def planogram(db: Connection, store_id: UUID, shelf_id: UUID) -> Planogram:
    row = (
        db.execute(
            text("""
        SELECT p.id,p.shelf_id,p.version_number FROM shelves s JOIN planogram_versions p
         ON p.shelf_id=s.id AND p.id=s.current_planogram_version_id
        WHERE s.store_id=:store AND s.id=:shelf AND s.active
    """),
            {"store": store_id, "shelf": shelf_id},
        )
        .mappings()
        .one_or_none()
    )
    if row is None:
        raise ApiError(404)
    slots = db.execute(
        text("""
        SELECT id,row_no,col_no,product_id,expected_facings,zone_polygon FROM planogram_slots
        WHERE planogram_version_id=:version ORDER BY row_no,col_no
    """),
        {"version": row["id"]},
    ).mappings()
    return Planogram.model_validate(dict(row) | {"slots": list(slots)})


@router.get("/shelves/{shelf_id}/planogram", operation_id="getCurrentPlanogram")
def get_planogram(shelf_id: UUID, scope: StoreScope, db: DB) -> Planogram:
    return planogram(db, scope.store_id, shelf_id)


@router.get("/catalog", operation_id="listCatalog")
def list_catalog(scope: StoreScope, db: DB) -> ProductList:
    rows = db.execute(
        text("""
        SELECT id,sku_code,name,active,barcode FROM products
        WHERE tenant_id=:tenant AND active ORDER BY sku_code
    """),
        {"tenant": scope.tenant_id},
    ).mappings()
    return ProductList(items=[Product.model_validate(row) for row in rows])


@router.get("/tasks", operation_id="listTasks")
def list_tasks(
    scope: StoreScope,
    db: DB,
    limit: Limit = 50,
    cursor: Cursor = None,
    status: Annotated[TaskStatus | None, Query()] = None,
) -> Page[Task]:
    fingerprint = ("tasks", scope.store_id, scope.user_id, scope.role, status)
    params = {
        "store": scope.store_id,
        "actor": scope.user_id,
        "all": scope.role != "ASSOCIATE",
        "state": status,
        "limit": limit + 1,
    } | seek(cursor, fingerprint)
    rows = db.execute(
        text("""
        SELECT * FROM tasks WHERE store_id=:store AND (:all OR assignee_user_id=:actor)
          AND (CAST(:state AS text) IS NULL OR status=:state)
          AND (CAST(:before AS timestamptz) IS NULL OR (created_at,id) < (:before,:before_id))
        ORDER BY created_at DESC,id DESC LIMIT :limit
    """),
        params,
    ).mappings()
    return page_results(rows, Task, limit, fingerprint)


@router.patch("/tasks/{task_id}", operation_id="updateTask")
def update_task(
    task_id: UUID,
    update: TaskUpdate,
    scope: StoreScope,
    db: DB,
    request_id: RequestId,
    if_match: Annotated[str, Header(alias="If-Match", pattern=r'^"[1-9][0-9]*"$')],
) -> Task:
    row = (
        db.execute(
            text("""
        SELECT * FROM tasks WHERE id=:id AND store_id=:store
        AND (:all OR assignee_user_id=:actor) FOR UPDATE
    """),
            {
                "id": task_id,
                "store": scope.store_id,
                "actor": scope.user_id,
                "all": scope.role != "ASSOCIATE",
            },
        )
        .mappings()
        .one_or_none()
    )
    if row is None:
        raise ApiError(404)
    current = Task.model_validate(row)
    assignment = "assignee_user_id" in update.model_fields_set
    if assignment or update.status == "CANCELLED":
        scope.require_manager()
    if if_match != f'"{current.version}"':
        raise ApiError(409, current_version=current.version)
    assignee = current.assignee_user_id
    if assignment:
        if current.status != "OPEN":
            raise ApiError(409, reason_code="TASK_NOT_OPEN")
        assignee = update.assignee_user_id
        if assignee is not None:
            permitted = db.scalar(
                text("""
                SELECT 1 FROM store_memberships WHERE store_id=:store AND user_id=:user AND active
            """),
                {"store": scope.store_id, "user": assignee},
            )
            if permitted is None:
                raise ApiError(422, reason_code="INVALID_ASSIGNEE")
    allowed = {"OPEN": {"IN_PROGRESS", "CANCELLED"}, "IN_PROGRESS": {"DONE", "CANCELLED"}}
    if update.status and (
        update.status not in allowed.get(current.status, set())
        or (update.status == "IN_PROGRESS" and assignee is None)
    ):
        raise ApiError(409, reason_code="INVALID_TASK_TRANSITION")
    changed = (
        db.execute(
            text("""
        UPDATE tasks SET status=:state,assignee_user_id=:assignee,version=version+1,
            updated_at=now(),completed_at=CASE WHEN :state='DONE' THEN now() END
        WHERE id=:id AND store_id=:store RETURNING *
    """),
            {
                "state": update.status or current.status,
                "assignee": assignee,
                "id": task_id,
                "store": scope.store_id,
            },
        )
        .mappings()
        .one()
    )
    task = Task.model_validate(changed)
    after = task.model_dump(mode="json")
    if update.note is not None:
        after["note"] = update.note
    db.execute(
        text("""
        INSERT INTO audit_events
        (store_id,actor_user_id,entity_type,entity_id,action,before_json,after_json,request_id)
        VALUES (:store,:actor,'task',:id,'update',CAST(:before AS jsonb),CAST(:after AS jsonb),:req)
    """),
        {
            "store": scope.store_id,
            "actor": scope.user_id,
            "id": task.id,
            "before": current.model_dump_json(),
            "after": json.dumps(after),
            "req": request_id,
        },
    )
    db.commit()
    return task


@router.get("/metrics/summary", operation_id="getMetricsSummary")
def metrics_summary(scope: StoreScope, db: DB) -> Metrics:
    scope.require_manager()
    now = datetime.now(UTC)
    zone = ZoneInfo(scope.timezone)
    day = now.astimezone(zone).date()
    start = datetime.combine(day, time.min, zone).astimezone(UTC)
    end = datetime.combine(day + timedelta(days=1), time.min, zone).astimezone(UTC)
    tasks: Counter[str] = Counter(
        {
            state: count
            for state, count in db.execute(
                text("""
            SELECT status,count(*) FROM tasks WHERE store_id=:store GROUP BY status
        """),
                {"store": scope.store_id},
            )
        }
    )
    scans = (
        db.execute(
            text("""
        SELECT count(*) AS total, count(*) FILTER (WHERE status='FAILED') AS failed
        FROM scans WHERE store_id=:store AND created_at>=:start AND created_at<:end
    """),
            {"store": scope.store_id, "start": start, "end": end},
        )
        .mappings()
        .one()
    )
    open_anomalies: int = (
        db.scalar(
            text("""
        SELECT count(*) FROM anomalies a JOIN scans s ON s.id=a.scan_id
        WHERE s.store_id=:store AND a.status='OPEN'
    """),
            {"store": scope.store_id},
        )
        or 0
    )
    return Metrics(
        scans_today=scans["total"],
        open_anomalies=open_anomalies,
        pending_approvals=0,
        scan_failures_today=scans["failed"],
        tasks_open=tasks["OPEN"],
        tasks_in_progress=tasks["IN_PROGRESS"],
        tasks_done=tasks["DONE"],
        tasks_cancelled=tasks["CANCELLED"],
        computed_at=now,
        window_start=start,
        window_end=end,
        timezone=scope.timezone,
    )
