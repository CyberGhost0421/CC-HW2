"""Prometheus metrics for the Redis-backed queue."""

from time import perf_counter

from prometheus_client import (
    CONTENT_TYPE_LATEST,
    Counter,
    Gauge,
    Histogram,
    generate_latest,
)
from redis.exceptions import RedisError

from app.server import BackendUnavailable

BUCKETS = (
    0.0001,
    0.0005,
    0.001,
    0.0025,
    0.005,
    0.01,
    0.025,
    0.05,
    0.1,
    0.25,
    0.5,
    1.0,
    2.5,
    5.0,
)

HTTP_REQUESTS = Counter(
    "http_requests_total",
    "Total HTTP requests",
    ["method", "route", "status"],
)

HTTP_DURATION = Histogram(
    "http_request_duration_seconds",
    "HTTP request duration in seconds",
    ["method", "route"],
    buckets=BUCKETS,
)

HTTP_ERRORS = Counter(
    "http_errors_total",
    "HTTP responses with status 400 or higher",
    ["method", "route", "status"],
)

DB_DURATION = Histogram(
    "db_operation_duration_seconds",
    "Redis operation duration observed by the application",
    ["operation"],
    buckets=BUCKETS,
)

DB_ERRORS = Counter(
    "db_errors_total",
    "Failed Redis operations",
    ["operation"],
)

QUEUE_LENGTH = Gauge(
    "queue_length",
    "Current length of the shared Redis queue",
)


class Metrics:
    """Collect HTTP and database metrics."""

    def __init__(self, backend):
        self.backend = backend

        for operation in ("rpush", "lpop", "llen"):
            DB_DURATION.labels(operation)
            DB_ERRORS.labels(operation)

        for method, route, status in (
            ("GET", "/health", "200"),
            ("POST", "/join", "200"),
            ("POST", "/join", "400"),
            ("POST", "/join", "503"),
            ("POST", "/next", "200"),
            ("POST", "/next", "404"),
            ("POST", "/next", "503"),
        ):
            HTTP_REQUESTS.labels(method, route, status)
            HTTP_DURATION.labels(method, route)

            if int(status) >= 400:
                HTTP_ERRORS.labels(method, route, status)

    def record_http(self, method, path, status, duration):
        if path not in ("/health", "/join", "/next"):
            path = "unknown"

        HTTP_REQUESTS.labels(
            method, path, str(status)
        ).inc()

        HTTP_DURATION.labels(
            method, path
        ).observe(duration)

        if status >= 400:
            HTTP_ERRORS.labels(
                method, path, str(status)
            ).inc()

    def observe_db(self, operation, function, *args):
        started = perf_counter()

        try:
            return function(*args)

        except RedisError:
            DB_ERRORS.labels(operation).inc()
            raise

        finally:
            DB_DURATION.labels(operation).observe(
                perf_counter() - started
            )

    def render(self):
        try:
            QUEUE_LENGTH.set(self.backend.length())

        except BackendUnavailable:
            QUEUE_LENGTH.set(float("nan"))

        return (
            generate_latest().decode("utf-8"),
            CONTENT_TYPE_LATEST,
        )
