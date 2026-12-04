"""Run the Redis queue with Prometheus instrumentation."""

import os

from app.server import serve
from bonus.monitoring import Metrics
from bonus.redis_backend import RedisQueue


def main() -> None:
    backend = RedisQueue()
    metrics = Metrics(backend)

    backend.observer = metrics.observe_db

    serve(
        "0.0.0.0",
        int(os.environ.get("PORT", "8000")),
        os.environ.get("DATA_DIR", "/data"),
        join_queue=backend.join,
        take_queue=backend.take,
        metrics=metrics,
    )


if __name__ == "__main__":
    main()
