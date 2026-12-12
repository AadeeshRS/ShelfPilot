import os

from redis import Redis
from rq import Queue, Worker
from rq.serializers import JSONSerializer


def main() -> None:
    with Redis.from_url(os.environ["REDIS_URL"], socket_connect_timeout=2) as connection:
        queue = Queue("scans", connection=connection, serializer=JSONSerializer)
        Worker(
            [queue], connection=connection, serializer=JSONSerializer, log_job_description=False
        ).work()


if __name__ == "__main__":
    main()
