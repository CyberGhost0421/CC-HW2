"""Test concurrent removal of 200 queue entries."""

import argparse
import json
import threading
from collections import Counter
from concurrent.futures import ThreadPoolExecutor
from urllib.error import HTTPError, URLError
from urllib.request import Request, urlopen


def main() -> int:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument(
        "--url", default="http://localhost:8000"
    )
    parser.add_argument("--count", type=int, default=200)
    parser.add_argument("--workers", type=int, default=200)
    args = parser.parse_args()

    if args.count < 1 or args.workers < 1:
        parser.error("count and workers must be positive")

    url = args.url.rstrip("/") + "/next"
    start = threading.Event()

    def post_next():
        request = Request(url, data=b"", method="POST")

        try:
            with urlopen(request, timeout=60) as response:
                return response.status, response.read().decode()

        except HTTPError as error:
            return error.code, error.read().decode()

        except (URLError, OSError) as error:
            return 0, str(error)

    def worker():
        start.wait()
        return post_next()

    with ThreadPoolExecutor(
        max_workers=min(args.workers, args.count)
    ) as pool:
        futures = [
            pool.submit(worker) for _ in range(args.count)
        ]
        start.set()
        results = [future.result() for future in futures]

    names = [
        body for status, body in results if status == 200
    ]

    errors = [
        {"status": status, "body": body}
        for status, body in results
        if status != 200
    ]

    expected = Counter(
        f"student-{i:03d}" for i in range(args.count)
    )

    actual = Counter(names)

    duplicates = {
        name: count
        for name, count in actual.items()
        if count > 1
    }

    missing = list((expected - actual).elements())
    extra = list((actual - expected).elements())

    final_status, final_body = post_next()

    passed = (
        not errors
        and actual == expected
        and final_status == 404
        and final_body == "empty"
    )

    report = {
        "sent": args.count,
        "successful": len(names),
        "unique_names": len(actual),
        "duplicate_names": duplicates,
        "missing_names": missing,
        "extra_names": extra,
        "errors": errors,
        "final_next": {
            "status": final_status,
            "body": final_body,
        },
        "passed": passed,
    }

    print(json.dumps(report, indent=2))
    return 0 if passed else 1


if __name__ == "__main__":
    raise SystemExit(main())
