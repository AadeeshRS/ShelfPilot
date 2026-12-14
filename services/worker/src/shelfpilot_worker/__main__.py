import os
from multiprocessing import get_context

from redis import Redis
from rq import Queue, Worker
from rq.serializers import JSONSerializer
from shelfpilot_api.config import get_settings

from shelfpilot_worker.relay import relay_loop


def main() -> None:
    with Redis.from_url(os.environ["REDIS_URL"], socket_connect_timeout=2) as connection:
        queue = Queue("scans", connection=connection, serializer=JSONSerializer)
        relay = None
        if get_settings().database_url:
            relay = get_context("spawn").Process(target=relay_loop, daemon=True)
            relay.start()
        try:
            Worker(
                [queue],
                connection=connection,
                serializer=JSONSerializer,
                log_job_description=False,
            ).work()
        finally:
            if relay is not None:
                relay.terminate()
                relay.join(timeout=5)


if __name__ == "__main__":
    main()
