"""Run the queue HTTP API using Redis."""

import os

from app.server import serve
from bonus.redis_backend import RedisQueue


def main() -> None:
    backend = RedisQueue()

    serve(
        "0.0.0.0",
        int(os.environ.get("PORT", "8000")),
        os.environ.get("DATA_DIR", "/data"),
        join_queue=backend.join,
        take_queue=backend.take,
    )


if __name__ == "__main__":
    main()
