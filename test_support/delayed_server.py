
#!/usr/bin/env python3
"""Controllable HTTP test server for startup and recovery scenarios."""

<<<<<<< HEAD
from __future__ import annotations
=======
"""HTTP test server for startup and response-failure experiments."""
>>>>>>> 593572b14f8ffd3a234f852fb9b4718bb9dbea16

import json
import math
import os
import threading
import time

from http.server import BaseHTTPRequestHandler, ThreadingHTTPServer
from typing import Any
from urllib.parse import urlparse


<<<<<<< HEAD
def read_float_env(name: str, default: str) -> float:
    """Read and validate a finite, non-negative environment value."""
    try:
        value = float(os.getenv(name, default))
    except ValueError as exc:
        raise ValueError(f"{name} must be a valid number") from exc

    if not math.isfinite(value) or value < 0:
        raise ValueError(f"{name} must be finite and non-negative")

    return value


def read_bool_env(name: str, default: str = "false") -> bool:
    """Read a boolean environment setting."""
    value = os.getenv(name, default).strip().lower()

    if value in {"1", "true", "yes", "on"}:
        return True

    if value in {"0", "false", "no", "off"}:
        return False

    raise ValueError(f"{name} must be a valid boolean")


STARTUP_DELAY_SECONDS = read_float_env(
    "STARTUP_DELAY_SECONDS", "0"
)
RESPONSE_DELAY_SECONDS = read_float_env(
    "RESPONSE_DELAY_SECONDS", "1.7"
)
PORT = int(os.getenv("PORT", "8081"))

if not 1 <= PORT <= 65535:
    raise ValueError("PORT must be between 1 and 65535")

NEVER_READY = read_bool_env("NEVER_READY")

SERVER_STARTED_AT = time.monotonic()

# None means use the automatic startup configuration.
# True forces readiness; False forces an unavailable service.
READY_OVERRIDE: bool | None = None
STATE_LOCK = threading.Lock()


def service_is_ready() -> bool:
    """Determine whether the simulated service is ready."""
    with STATE_LOCK:
        override = READY_OVERRIDE

    if override is not None:
        return override

    if NEVER_READY:
        return False

    elapsed = time.monotonic() - SERVER_STARTED_AT
    return elapsed >= STARTUP_DELAY_SECONDS
=======
PORT = int(os.getenv("PORT", "8081"))

DELAY_SECONDS = float(
    os.getenv("RESPONSE_DELAY_SECONDS", "0.2")
)

STARTUP_DELAY_SECONDS = float(
    os.getenv("STARTUP_DELAY_SECONDS", "0")
)

NEVER_READY = (
    os.getenv("NEVER_READY", "false").strip().lower()
    in {"true", "1", "yes"}
)

if DELAY_SECONDS < 0:
    raise ValueError("RESPONSE_DELAY_SECONDS cannot be negative")
>>>>>>> 593572b14f8ffd3a234f852fb9b4718bb9dbea16

if STARTUP_DELAY_SECONDS < 0:
    raise ValueError("STARTUP_DELAY_SECONDS cannot be negative")


class DelayedHandler(BaseHTTPRequestHandler):
<<<<<<< HEAD

    def send_response_body(
        self,
        status: int,
        body: bytes,
        content_type: str = "text/plain",
    ) -> None:
=======

    def do_GET(self):
        path = urlparse(self.path).path

        if path == "/healthz":
            if NEVER_READY:
                self.respond(503, b"Service is not ready")
            else:
                self.respond(200, b"OK")
            return

        if path == "/slow":
            if NEVER_READY:
                self.respond(503, b"Service is not ready")
                return

            time.sleep(DELAY_SECONDS)
            self.respond(200, b"Delayed response OK")
            return

        self.respond(404, b"Not found")

    def respond(self, status, body):
>>>>>>> 593572b14f8ffd3a234f852fb9b4718bb9dbea16
        self.send_response(status)
        self.send_header("Content-Type", content_type)
        self.send_header("Content-Length", str(len(body)))
        self.end_headers()
        self.wfile.write(body)

    def send_json(
        self,
        status: int,
        payload: dict[str, Any],
    ) -> None:
        body = json.dumps(payload, sort_keys=True).encode("utf-8")
        self.send_response_body(
            status,
            body,
            content_type="application/json",
        )

    def do_GET(self) -> None:
        path = urlparse(self.path).path

        if path == "/state":
            self.send_json(
                200,
                {
                    "ready": service_is_ready(),
                    "never_ready_configured": NEVER_READY,
                    "startup_delay_seconds": STARTUP_DELAY_SECONDS,
                    "response_delay_seconds": RESPONSE_DELAY_SECONDS,
                    "elapsed_seconds": round(
                        time.monotonic() - SERVER_STARTED_AT, 2
                    ),
                    "manual_override": READY_OVERRIDE,
                },
            )
            return

        if path in {"/healthz", "/slow"}:

            if not service_is_ready():
                self.send_response_body(
                    503,
                    b"Service is not ready",
                )
                return

            if path == "/slow":
                time.sleep(RESPONSE_DELAY_SECONDS)
                self.send_response_body(
                    200,
                    b"Delayed response OK",
                )
                return

            self.send_response_body(200, b"OK")
            return

        self.send_response_body(404, b"Not found")

    def do_POST(self) -> None:
        global READY_OVERRIDE

        path = urlparse(self.path).path

        if path != "/control":
            self.send_json(
                404,
                {"error": "Unknown endpoint"},
            )
            return

        try:
            content_length = int(
                self.headers.get("Content-Length", "0")
            )

            if not 1 <= content_length <= 4096:
                raise ValueError("Request body size is invalid")

            payload = json.loads(
                self.rfile.read(content_length).decode("utf-8")
            )

            if not isinstance(payload, dict):
                raise ValueError("Request body must be a JSON object")

            if set(payload) != {"ready"}:
                raise ValueError(
                    "Provide exactly one field: ready"
                )

            ready = payload["ready"]

            if ready is not None and not isinstance(ready, bool):
                raise ValueError(
                    "ready must be true, false, or null"
                )

        except (
            ValueError,
            UnicodeDecodeError,
            json.JSONDecodeError,
        ) as exc:
            self.send_json(
                400,
                {"error": str(exc)},
            )
            return

        with STATE_LOCK:
            READY_OVERRIDE = ready

        self.send_json(
            200,
            {
                "message": "Service readiness updated",
                "manual_override": ready,
                "ready": service_is_ready(),
            },
        )

    def log_message(
        self,
        format_string: str,
        *args: Any,
    ) -> None:
        print(
            f"[delayed-server] {self.address_string()} "
            f"{format_string % args}",
            flush=True,
        )


<<<<<<< HEAD
class TestHTTPServer(ThreadingHTTPServer):
    daemon_threads = True


server = TestHTTPServer(
    ("0.0.0.0", PORT),
    DelayedHandler,
)

print(
    f"Controllable test server listening on port {PORT}; "
    f"startup delay={STARTUP_DELAY_SECONDS}s; "
    f"response delay={RESPONSE_DELAY_SECONDS}s; "
    f"never ready={NEVER_READY}",
    flush=True,
)

try:
    server.serve_forever()
except KeyboardInterrupt:
    print("[delayed-server] Shutdown requested", flush=True)
finally:
    server.server_close()
=======
print(
    f"Test server startup delay: {STARTUP_DELAY_SECONDS}s",
    flush=True,
)

if STARTUP_DELAY_SECONDS:
    time.sleep(STARTUP_DELAY_SECONDS)


server = ThreadingHTTPServer(
    ("0.0.0.0", PORT),
    DelayedHandler,
)

print(
    f"Delayed test server listening on port {PORT}; "
    f"/slow response delay={DELAY_SECONDS}s; "
    f"never_ready={NEVER_READY}",
    flush=True,
)

server.serve_forever()
>>>>>>> 593572b14f8ffd3a234f852fb9b4718bb9dbea16
