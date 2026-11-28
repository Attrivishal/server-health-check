#!/usr/bin/env python3

"""HTTP test server with a deliberately delayed endpoint."""

import os
import time
from http.server import BaseHTTPRequestHandler, ThreadingHTTPServer
from urllib.parse import urlparse

DELAY_SECONDS = float(os.getenv("RESPONSE_DELAY_SECONDS", "1.7"))
PORT = int(os.getenv("PORT", "8081"))

if DELAY_SECONDS < 0:
    raise ValueError("RESPONSE_DELAY_SECONDS cannot be negative")


class DelayedHandler(BaseHTTPRequestHandler):
    def do_GET(self):
        path = urlparse(self.path).path

        if path == "/healthz":
            self.respond(200, b"OK")
            return

        if path == "/slow":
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


server = ThreadingHTTPServer(("0.0.0.0", PORT), DelayedHandler)

print(
    f"Delayed test server listening on port {PORT}; "
    f"/slow delay={DELAY_SECONDS}s",
    flush=True,
)

server.serve_forever()
