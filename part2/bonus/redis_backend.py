"""Redis-based FIFO queue backend."""

import os

from redis import Redis
from redis.backoff import NoBackoff
from redis.exceptions import RedisError
from redis.retry import Retry

from app.queue import validate_name
from app.server import BackendUnavailable


class RedisQueue:
    """Store queue entries in a shared Redis list."""

    def __init__(self):
        self.observer = None
        self.key = os.environ.get(
            "REDIS_QUEUE_KEY", "lab:queue"
        )

        self.client = Redis(
            host=os.environ.get("REDIS_HOST", "db"),
            port=int(os.environ.get("REDIS_PORT", "6379")),
            decode_responses=True,
            socket_connect_timeout=2,
            socket_timeout=2,
            retry=Retry(NoBackoff(), 0),
            retry_on_timeout=False,
        )

    def execute(self, operation, function, *args):
        if self.observer is None:
            return function(*args)

        return self.observer(operation, function, *args)

    def join(self, _path, name: str) -> int:
        """Atomically append and return the queue length."""
        clean_name = validate_name(name)

        try:
            return self.execute(
                "rpush", self.client.rpush, self.key, clean_name
            )
        except RedisError as error:
            raise BackendUnavailable(
                "Redis operation failed"
            ) from error

    def take(self, _path) -> str:
        """Atomically remove the first queue entry."""
        try:
            name = self.execute("lpop", self.client.lpop, self.key)
        except RedisError as error:
            raise BackendUnavailable(
                "Redis operation failed"
            ) from error

        if name is None:
            raise LookupError("empty")

        return name

    def length(self) -> int:
        """Read the current queue length."""
        try:
            return self.execute("llen", self.client.llen, self.key)
        except RedisError as error:
            raise BackendUnavailable(
                "Redis operation failed"
            ) from error
