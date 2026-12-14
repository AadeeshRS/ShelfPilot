from collections.abc import Iterator
from typing import Annotated, Literal
from uuid import UUID

from fastapi import APIRouter, Depends, Request
from fastapi.security import HTTPAuthorizationCredentials, HTTPBearer
from pydantic import BaseModel
from sqlalchemy import Connection, text

from shelfpilot_api.auth import TokenVerifier
from shelfpilot_api.errors import ApiError

router = APIRouter(prefix="/v1")
Role = Literal["ASSOCIATE", "MANAGER", "ADMIN"]
bearer = HTTPBearer(auto_error=False)


class Actor(BaseModel):
    user_id: UUID
    display_name: str


class Membership(BaseModel):
    store_id: UUID
    store_name: str
    role: Role


class CurrentUser(Actor):
    memberships: list[Membership]


class Store(BaseModel):
    id: UUID
    name: str
    code: str
    timezone: str


class StoreList(BaseModel):
    items: list[Store]


class Scope(BaseModel):
    store_id: UUID
    user_id: UUID
    tenant_id: UUID
    role: Role
    timezone: str

    def require_manager(self) -> None:
        if self.role == "ASSOCIATE":
            raise ApiError(403)


def db_connection(request: Request) -> Iterator[Connection]:
    if request.app.state.engine is None:
        raise ApiError(503, retryable=True)
    with request.app.state.engine.connect() as connection:
        yield connection


DB = Annotated[Connection, Depends(db_connection)]


def verified_subject(
    request: Request,
    credentials: Annotated[HTTPAuthorizationCredentials | None, Depends(bearer)],
) -> UUID:
    if credentials is None:
        raise ApiError(401)
    verifier: TokenVerifier | None = request.app.state.verifier
    if verifier is None:
        raise ApiError(503, retryable=True)
    return verifier.verify(credentials.credentials)


def current_actor(subject: Annotated[UUID, Depends(verified_subject)], db: DB) -> Actor:
    row = (
        db.execute(
            text("SELECT id AS user_id, display_name FROM users WHERE auth_subject = :subject"),
            {"subject": subject},
        )
        .mappings()
        .one_or_none()
    )
    if row is None:
        raise ApiError(403)
    return Actor.model_validate(row)


CurrentActor = Annotated[Actor, Depends(current_actor)]
ACTIVE_STORES = """
    FROM store_memberships m
    JOIN stores s ON s.id = m.store_id AND s.status = 'ACTIVE'
    JOIN tenants t ON t.id = s.tenant_id AND t.status = 'ACTIVE'
    WHERE m.active AND m.user_id = :user_id
"""


def store_scope(store_id: UUID, actor: CurrentActor, db: DB) -> Scope:
    row = (
        db.execute(
            text(f"""SELECT s.id AS store_id, s.tenant_id, s.timezone, m.role, m.user_id
                 {ACTIVE_STORES} AND s.id = :store_id"""),
            {"user_id": actor.user_id, "store_id": store_id},
        )
        .mappings()
        .one_or_none()
    )
    if row is None:
        raise ApiError(403)
    return Scope.model_validate(row)


StoreScope = Annotated[Scope, Depends(store_scope)]


@router.get("/me", operation_id="getCurrentUser")
def get_me(actor: CurrentActor, db: DB) -> CurrentUser:
    rows = db.execute(
        text(f"""SELECT s.id AS store_id, s.name AS store_name, m.role
                 {ACTIVE_STORES} ORDER BY s.name, s.id"""),
        {"user_id": actor.user_id},
    ).mappings()
    return CurrentUser(
        **actor.model_dump(),
        memberships=[Membership.model_validate(row) for row in rows],
    )


@router.get("/stores", operation_id="listStores")
def list_stores(actor: CurrentActor, db: DB) -> StoreList:
    rows = db.execute(
        text(f"SELECT s.id, s.name, s.code, s.timezone {ACTIVE_STORES} ORDER BY s.name, s.id"),
        {"user_id": actor.user_id},
    ).mappings()
    return StoreList(items=[Store.model_validate(row) for row in rows])
