import logging
import os
from time import sleep

from redis import Redis
from redis.exceptions import RedisError
from rq import Queue
from rq.serializers import JSONSerializer
from shelfpilot_api.config import get_settings
from shelfpilot_api.database import build_engine
from sqlalchemy import Connection, text
from sqlalchemy.exc import SQLAlchemyError

from shelfpilot_worker.analysis import MAX_ATTEMPTS

logger = logging.getLogger(__name__)


def recover(db: Connection) -> None:
    db.execute(
        text("""
        WITH expired AS (
            UPDATE scans SET
                status=CASE WHEN attempt_count>=:attempts THEN 'FAILED' ELSE 'QUEUED' END,
                error_code=CASE WHEN attempt_count>=:attempts THEN 'PROCESSING_RETRY_EXHAUSTED' END,
                lease_until=NULL,version=version+1,updated_at=now()
            WHERE status='PROCESSING' AND lease_until<=clock_timestamp() RETURNING id,status
        )
        UPDATE outbox_events o SET published_at=NULL
        FROM expired e WHERE o.scan_id=e.id AND e.status='QUEUED'
    """),
        {"attempts": MAX_ATTEMPTS},
    )


def dispatch(db: Connection, queue: Queue) -> None:
    rows = (
        db.execute(
            text("""
        SELECT o.scan_id FROM outbox_events o JOIN scans s ON s.id=o.scan_id
        WHERE s.status='QUEUED'
          AND (o.published_at IS NULL OR o.published_at<now()-interval '3 minutes')
        ORDER BY o.created_at LIMIT 20 FOR UPDATE OF o SKIP LOCKED
    """)
        )
        .scalars()
        .all()
    )
    for scan_id in rows:
        queue.enqueue(
            "shelfpilot_worker.analysis.process_scan",
            str(scan_id),
            job_timeout=45,
            result_ttl=300,
            failure_ttl=3600,
        )
        db.execute(
            text("""
            UPDATE outbox_events SET published_at=now(),attempts=attempts+1 WHERE scan_id=:id
        """),
            {"id": scan_id},
        )


def relay_loop() -> None:
    engine = build_engine(get_settings())
    try:
        with Redis.from_url(
            os.environ["REDIS_URL"], socket_connect_timeout=2, socket_timeout=5
        ) as connection:
            queue = Queue("scans", connection=connection, serializer=JSONSerializer)
            while True:
                try:
                    with engine.begin() as db:
                        recover(db)
                    with engine.begin() as db:
                        dispatch(db, queue)
                except (SQLAlchemyError, RedisError):
                    logger.warning("scan_relay_dependency_unavailable")
                sleep(2)
    finally:
        engine.dispose()
