#!/usr/bin/env python3

"""HTTP test server for startup and response-failure experiments."""

import os
import time

from http.server import BaseHTTPRequestHandler, ThreadingHTTPServer
from urllib.parse import urlparse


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

if STARTUP_DELAY_SECONDS < 0:
    raise ValueError("STARTUP_DELAY_SECONDS cannot be negative")


class DelayedHandler(BaseHTTPRequestHandler):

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
        self.send_response(status)
        self.send_header("Content-Type", "text/plain")
        self.send_header("Content-Length", str(len(body)))
        self.end_headers()
        self.wfile.write(body)

    def log_message(self, format_string, *args):
        print(
            f"[delayed-server] {self.address_string()} "
            f"{format_string % args}",
            flush=True,
        )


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