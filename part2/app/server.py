"""HTTP API for the lab queue."""

import json
import os
from http.server import BaseHTTPRequestHandler, HTTPServer
from pathlib import Path

from app.queue import join, take


class BackendUnavailable(Exception):
    """The queue backend is temporarily unavailable."""


class QueueHTTPServer(HTTPServer):
    request_queue_size = 256


def serve(
    host: str,
    port: int,
    data_dir: str,
    *,
    join_queue=join,
    take_queue=take,
) -> None:
    """Run the HTTP server until the process is stopped."""
    queue_path = Path(data_dir) / "queue.txt"

    class Handler(BaseHTTPRequestHandler):

        def respond(self, status: int, message: str) -> None:
            body = message.encode("utf-8")

            self.send_response(status)
            self.send_header(
                "Content-Type",
                "text/plain; charset=utf-8",
            )
            self.send_header("Content-Length", str(len(body)))
            self.end_headers()
            self.wfile.write(body)

        def do_GET(self) -> None:
            if self.path == "/health":
                self.respond(200, "ok")
            else:
                self.respond(404, "not found")

        def do_POST(self) -> None:
            if self.path == "/join":
                self.handle_join()

            elif self.path == "/next":
                self.handle_next()

            else:
                self.respond(404, "not found")

        def handle_join(self) -> None:
            try:
                length = int(
                    self.headers.get("Content-Length", "0")
                )

                if length <= 0:
                    raise ValueError("invalid body")

                payload = json.loads(
                    self.rfile.read(length).decode("utf-8")
                )

                if not isinstance(payload, dict):
                    raise TypeError("invalid body")

                ticket = join_queue(queue_path, payload.get("name"))

            except BackendUnavailable:
                self.respond(503, "backend unavailable")
                return

            except (ValueError, TypeError):
                self.respond(400, "invalid name")
                return

            self.respond(200, str(ticket))

        def handle_next(self) -> None:
            try:
                name = take_queue(queue_path)

            except BackendUnavailable:
                self.respond(503, "backend unavailable")
                return

            except LookupError:
                self.respond(404, "empty")
                return

            self.respond(200, name)

    with QueueHTTPServer((host, port), Handler) as server:
        print(f"Lab Queue listening on {host}:{port}", flush=True)
        server.serve_forever()


def main() -> None:
    port = int(os.environ.get("PORT", "8000"))
    data_dir = os.environ.get("DATA_DIR", "/data")

    serve("0.0.0.0", port, data_dir)


if __name__ == "__main__":
    main()

# Compose rebuild experiment
