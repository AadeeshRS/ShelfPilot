import json
from hashlib import sha256
from typing import Annotated

from fastapi import Header
from pydantic import BaseModel
from sqlalchemy import Connection, bindparam, text
from sqlalchemy.dialects.postgresql import JSONB

from shelfpilot_api.errors import ApiError
from shelfpilot_api.identity import Scope

IdempotencyKey = Annotated[
    str,
    Header(alias="Idempotency-Key", min_length=1, max_length=128, pattern=r"^[ -~]+$"),
]


class Replay:
    def __init__(
        self,
        db: Connection,
        scope: Scope,
        route: str,
        key: str,
        payload: BaseModel,
    ) -> None:
        self.db = db
        self.params = {"store": scope.store_id, "actor": scope.user_id, "route": route, "key": key}
        encoded = json.dumps(payload.model_dump(mode="json"), sort_keys=True, separators=(",", ":"))
        self.request_hash = sha256(encoded.encode()).hexdigest()
        # Serialize identical keys before doing storage I/O or domain writes.
        lock_id = json.dumps([str(scope.store_id), str(scope.user_id), "POST", route, key])
        db.execute(
            text("SELECT pg_advisory_xact_lock(hashtextextended(:lock,0))"), {"lock": lock_id}
        )

    def lookup[T: BaseModel](self, model: type[T], status: int) -> T | None:
        row = (
            self.db.execute(
                text("""
            SELECT request_hash,response_status,response_json FROM idempotency_records
            WHERE store_id=:store AND actor_user_id=:actor AND method='POST' AND route_key=:route
                AND idempotency_key=:key AND expires_at > now()
        """),
                self.params,
            )
            .mappings()
            .one_or_none()
        )
        if row is None:
            return None
        if row["request_hash"] != self.request_hash:
            raise ApiError(409, reason_code="IDEMPOTENCY_KEY_REUSED")
        if row["response_status"] != status:
            raise ApiError(500)
        return model.model_validate(row["response_json"])

    def remember(self, result: BaseModel, status: int) -> None:
        self.db.execute(
            text("""
            DELETE FROM idempotency_records
            WHERE store_id=:store AND actor_user_id=:actor AND method='POST' AND route_key=:route
                AND idempotency_key=:key AND expires_at <= now()
        """),
            self.params,
        )
        self.db.execute(
            text("""
            INSERT INTO idempotency_records
            (store_id,actor_user_id,method,route_key,idempotency_key,request_hash,
                response_status,response_json)
            VALUES (:store,:actor,'POST',:route,:key,:hash,:status,:response)
        """).bindparams(bindparam("response", type_=JSONB)),
            self.params
            | {
                "hash": self.request_hash,
                "status": status,
                "response": result.model_dump(mode="json"),
            },
        )
