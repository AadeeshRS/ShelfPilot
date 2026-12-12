import asyncio
import logging
from typing import Literal, TypedDict
from uuid import uuid4

from fastapi import APIRouter, Request, Response
from fastapi.responses import JSONResponse
from psycopg import Connection
from psycopg import Error as PostgresError
from redis.asyncio import Redis
from redis.asyncio.retry import Retry
from redis.backoff import NoBackoff
from redis.exceptions import RedisError
from sqlalchemy.engine import make_url

from shelfpilot_api.config import Settings

router = APIRouter()
logger = logging.getLogger(__name__)
READINESS_TIMEOUT = 5


class UnavailableDetails(TypedDict):
    retryable: bool


class UnavailableError(TypedDict):
    code: Literal["SERVICE_UNAVAILABLE"]
    message: str
    request_id: str
    details: UnavailableDetails


class UnavailableEnvelope(TypedDict):
    error: UnavailableError


def check_postgres(settings: Settings) -> None:
    if settings.database_url is None:
        raise PostgresError("Database readiness is not configured.")
    dsn = make_url(settings.database_url.get_secret_value())
    with Connection.connect(
        dsn.set(drivername="postgresql").render_as_string(hide_password=False),
        connect_timeout=3,
        options="-c statement_timeout=2000",
        autocommit=True,
    ) as connection:
        connection.execute("SELECT 1")


async def check_redis(settings: Settings) -> None:
    if settings.redis_url is None:
        raise RedisError("Queue readiness is not configured.")
    async with Redis.from_url(
        settings.redis_url.get_secret_value(),
        socket_connect_timeout=2,
        socket_timeout=2,
        retry=Retry(NoBackoff(), 0),
    ) as client:
        await client.ping()


@router.get(
    "/readyz",
    operation_id="getReadiness",
    response_class=Response,
    responses={503: {"model": UnavailableEnvelope}},
)
async def get_readiness(request: Request) -> Response:
    dependency = "postgres"
    try:
        async with asyncio.timeout(READINESS_TIMEOUT):
            await asyncio.to_thread(check_postgres, request.app.state.settings)
            dependency = "redis"
            await check_redis(request.app.state.settings)
    except (TimeoutError, PostgresError, RedisError):
        request_id = str(uuid4())
        logger.warning("Readiness failed for %s (request_id=%s)", dependency, request_id)
        payload: UnavailableEnvelope = {
            "error": {
                "code": "SERVICE_UNAVAILABLE",
                "message": "A required dependency is unavailable.",
                "request_id": request_id,
                "details": {"retryable": True},
            }
        }
        return JSONResponse(status_code=503, content=payload)
    return Response(status_code=200)
