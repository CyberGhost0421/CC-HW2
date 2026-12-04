"""Verify the Redis-backed HTTP API contract."""

import json
from urllib.error import HTTPError
from urllib.request import Request, urlopen

BASE_URL = "http://127.0.0.1:8000"


def request(method, route, payload=None):
    data = (
        None if payload is None
        else json.dumps(payload).encode()
    )

    req = Request(
        BASE_URL + route,
        method=method,
        data=data,
        headers={"Content-Type": "application/json"},
    )

    try:
        with urlopen(req, timeout=10) as response:
            return response.status, response.read().decode()

    except HTTPError as error:
        return error.code, error.read().decode()


def check(description, actual, expected):
    assert actual == expected, (
        f"{description}: expected {expected}, got {actual}"
    )

    print(f"PASS: {description} -> {actual}")


check("Health", request("GET", "/health"), (200, "ok"))

check(
    "Initially empty",
    request("POST", "/next"),
    (404, "empty"),
)

for invalid in ["", "   ", "x" * 41, "Ali\nReza", 123, None]:
    check(
        f"Invalid name {invalid!r}",
        request("POST", "/join", {"name": invalid}),
        (400, "invalid name"),
    )

check(
    "Trim whitespace and first ticket",
    request("POST", "/join", {"name": "  Ali  "}),
    (200, "1"),
)

check(
    "Second ticket",
    request("POST", "/join", {"name": "Sara"}),
    (200, "2"),
)

check(
    "FIFO first name",
    request("POST", "/next"),
    (200, "Ali"),
)

check(
    "Ticket equals current queue length",
    request("POST", "/join", {"name": "Reza"}),
    (200, "2"),
)

check(
    "FIFO second name",
    request("POST", "/next"),
    (200, "Sara"),
)

check(
    "FIFO third name",
    request("POST", "/next"),
    (200, "Reza"),
)

check(
    "Finally empty",
    request("POST", "/next"),
    (404, "empty"),
)

print("\nAll Redis API tests passed.")
