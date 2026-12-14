import base64
import binascii
import hashlib
import hmac
import json
import secrets
from collections.abc import Iterable
from datetime import datetime
from typing import Annotated
from uuid import UUID

from fastapi import Query
from pydantic import BaseModel
from sqlalchemy import RowMapping

from shelfpilot_api.errors import ApiError

Limit = Annotated[int, Query(ge=1, le=100)]
Cursor = Annotated[str | None, Query(min_length=1, max_length=1024)]
Fingerprint = tuple[object, ...]
KEY = secrets.token_bytes(32)  # shortcut: per-process cursors, configure a shared key for replicas.


class Page[T](BaseModel):
    items: list[T]
    next_cursor: str | None


def signature(fingerprint: Fingerprint, data: bytes) -> bytes:
    scope = json.dumps(fingerprint, default=str, separators=(",", ":")).encode()
    return hmac.digest(KEY, hashlib.sha256(scope).digest() + data, "sha256")


def seek(cursor: str | None, fingerprint: Fingerprint) -> dict[str, datetime | UUID | None]:
    if cursor is None:
        return {"before": None, "before_id": None}
    try:
        signed = base64.b64decode(cursor, altchars=b"-_", validate=True)
        mac, data = signed[:32], signed[32:]
        if not hmac.compare_digest(mac, signature(fingerprint, data)):
            raise ValueError
        date, row_id = json.loads(data)
        return {"before": datetime.fromisoformat(date), "before_id": UUID(row_id)}
    except (ValueError, binascii.Error, TypeError):
        raise ApiError(422, reason_code="INVALID_CURSOR") from None


def page_results[T: BaseModel](
    rows: Iterable[RowMapping],
    model: type[T],
    limit: int,
    fingerprint: Fingerprint,
) -> Page[T]:
    found = list(rows)
    cursor = None
    if len(found) > limit:
        last = found[limit - 1]
        data = json.dumps([last["created_at"].isoformat(), str(last["id"])]).encode()
        cursor = base64.urlsafe_b64encode(signature(fingerprint, data) + data).decode()
    return Page[T](items=[model.model_validate(row) for row in found[:limit]], next_cursor=cursor)
