
import json
import socket
import tempfile
import threading
import unittest

from http.server import BaseHTTPRequestHandler, ThreadingHTTPServer
from pathlib import Path

from src.health_monitor import (
    CheckResult,
    check_service,
    Service,
    ServiceState,
    Thresholds,
    evaluate_result,
    load_configuration,
)


class ConfigurationTests(unittest.TestCase):

    def test_loads_http_and_tcp_services_and_thresholds(self):
        with tempfile.TemporaryDirectory() as directory:
            root = Path(directory)
            services = root / "services.json"
            thresholds = root / "thresholds.json"

            services.write_text(json.dumps({
                "services": [
                    {
                        "name": "web",
                        "type": "http",
                        "url": "http://web/",
                        "expected_status": 200,
                        "max_latency_ms": 1000,
                        "startup_grace_seconds": 15,
                    },
                    {
                        "name": "cache",
                        "type": "tcp",
                        "host": "cache",
                        "port": 6379,
                        "max_latency_ms": 300,
                    },
                ]
            }), encoding="utf-8")

            thresholds.write_text(json.dumps({
                "check_interval_seconds": 10,
                "timeout_seconds": 2,
                "max_consecutive_failures": 2,
            }), encoding="utf-8")

            loaded_services, loaded_thresholds = load_configuration(
                services, thresholds
            )

            self.assertEqual(
                [service.name for service in loaded_services],
                ["web", "cache"],
            )
            self.assertEqual(
                loaded_thresholds.max_consecutive_failures, 2
            )
            self.assertEqual(
                loaded_services[0].startup_grace_seconds, 15
            )
            self.assertEqual(
                loaded_services[1].startup_grace_seconds, 0
            )

    def test_rejects_unsupported_check_type(self):
        with tempfile.TemporaryDirectory() as directory:
            root = Path(directory)
            services = root / "services.json"
            thresholds = root / "thresholds.json"

            services.write_text(
                json.dumps({
                    "services": [
                        {"name": "db", "type": "sql"}
                    ]
                }),
                encoding="utf-8",
            )

            thresholds.write_text("{}", encoding="utf-8")

            with self.assertRaisesRegex(ValueError, "unsupported type"):
                load_configuration(services, thresholds)


class StateTransitionTests(unittest.TestCase):

    def setUp(self):
        self.service = Service(
            "web",
            "http",
            1000,
            url="http://web/",
        )

        self.startup_service = Service(
            "slowweb",
            "http",
            1500,
            url="http://slowweb:8081/",
            startup_grace_seconds=15,
        )

        self.thresholds = Thresholds(10, 2, 2)

    def test_first_failure_is_suspect_not_unhealthy(self):
        state, event = evaluate_result(
            ServiceState(),
            CheckResult(False, 20, "connection refused"),
            self.service,
            self.thresholds,
        )

        self.assertEqual(state.status, "suspect")
        self.assertEqual(state.consecutive_failures, 1)
        self.assertIsNone(event)

    def test_second_consecutive_failure_transitions_to_unhealthy(self):
        initial = ServiceState(
            status="suspect",
            consecutive_failures=1,
        )

        state, event = evaluate_result(
            initial,
            CheckResult(False, 20, "connection refused"),
            self.service,
            self.thresholds,
        )

        self.assertEqual(state.status, "unhealthy")
        self.assertEqual(state.consecutive_failures, 2)
        self.assertEqual(event, "unhealthy")

    def test_healthy_result_after_failure_transitions_to_recovered(self):
        initial = ServiceState(
            status="unhealthy",
            consecutive_failures=3,
            ever_healthy=True,
        )

        state, event = evaluate_result(
            initial,
            CheckResult(True, 25, "HTTP 200"),
            self.service,
            self.thresholds,
        )

        self.assertEqual(state.status, "healthy")
        self.assertEqual(state.consecutive_failures, 0)
        self.assertTrue(state.ever_healthy)
        self.assertEqual(event, "recovered")

    def test_slow_success_is_degraded(self):
        state, event = evaluate_result(
            ServiceState(),
            CheckResult(True, 1200, "HTTP 200"),
            self.service,
            self.thresholds,
        )

        self.assertEqual(state.status, "degraded")
        self.assertEqual(event, "degraded")
        self.assertTrue(state.ever_healthy)

    def test_startup_failures_are_suppressed_during_grace(self):
        state, event = evaluate_result(
            ServiceState(),
            CheckResult(False, 20, "connection refused"),
            self.startup_service,
            self.thresholds,
            now_monotonic=100,
        )

        self.assertEqual(state.status, "starting")
        self.assertEqual(state.consecutive_failures, 0)
        self.assertEqual(event, "starting")

        state, event = evaluate_result(
            state,
            CheckResult(False, 20, "connection refused"),
            self.startup_service,
            self.thresholds,
            now_monotonic=110,
        )

        self.assertEqual(state.status, "starting")
        self.assertEqual(state.consecutive_failures, 0)
        self.assertIsNone(event)

    def test_never_ready_service_eventually_becomes_unhealthy(self):
        state, _ = evaluate_result(
            ServiceState(),
            CheckResult(False, 20, "connection refused"),
            self.startup_service,
            self.thresholds,
            now_monotonic=100,
        )

        state, _ = evaluate_result(
            state,
            CheckResult(False, 20, "connection refused"),
            self.startup_service,
            self.thresholds,
            now_monotonic=116,
        )

        self.assertEqual(state.status, "suspect")

        state, event = evaluate_result(
            state,
            CheckResult(False, 20, "connection refused"),
            self.startup_service,
            self.thresholds,
            now_monotonic=126,
        )

        self.assertEqual(state.status, "unhealthy")
        self.assertEqual(event, "unhealthy")

    def test_first_success_ends_startup_grace_period(self):
        state, event = evaluate_result(
            ServiceState(),
            CheckResult(True, 200, "HTTP 200"),
            self.startup_service,
            self.thresholds,
            now_monotonic=100,
        )

        self.assertEqual(state.status, "healthy")
        self.assertTrue(state.ever_healthy)
        self.assertEqual(event, "ready")

        state, event = evaluate_result(
            state,
            CheckResult(False, 20, "connection refused"),
            self.startup_service,
            self.thresholds,
            now_monotonic=101,
        )

        self.assertEqual(state.status, "suspect")
        self.assertEqual(state.consecutive_failures, 1)
        self.assertIsNone(event)

    def test_recovery_does_not_rearm_startup_grace(self):
        state, _ = evaluate_result(
            ServiceState(),
            CheckResult(False, 20, "connection refused"),
            self.startup_service,
            self.thresholds,
            now_monotonic=100,
        )

        state, _ = evaluate_result(
            state,
            CheckResult(False, 20, "connection refused"),
            self.startup_service,
            self.thresholds,
            now_monotonic=116,
        )

        state, event = evaluate_result(
            state,
            CheckResult(False, 20, "connection refused"),
            self.startup_service,
            self.thresholds,
            now_monotonic=126,
        )

        self.assertEqual(state.status, "unhealthy")
        self.assertEqual(event, "unhealthy")

        # First successful check must be classified as ready.
        state, event = evaluate_result(
            state,
            CheckResult(True, 200, "HTTP 200"),
            self.startup_service,
            self.thresholds,
            now_monotonic=127,
        )

        self.assertEqual(state.status, "healthy")
        self.assertTrue(state.ever_healthy)
        self.assertEqual(event, "ready")

        # A subsequent outage must not receive startup grace.
        state, event = evaluate_result(
            state,
            CheckResult(False, 20, "connection refused"),
            self.startup_service,
            self.thresholds,
            now_monotonic=128,
        )

        self.assertEqual(state.status, "suspect")
        self.assertEqual(state.consecutive_failures, 1)
        self.assertIsNone(event)

        # Second failure must trigger an unhealthy transition.
        state, event = evaluate_result(
            state,
            CheckResult(False, 20, "connection refused"),
            self.startup_service,
            self.thresholds,
            now_monotonic=138,
        )

        self.assertEqual(state.status, "unhealthy")
        self.assertEqual(event, "unhealthy")

        # Recovery after an actual outage must be classified correctly.
        state, event = evaluate_result(
            state,
            CheckResult(True, 200, "HTTP 200"),
            self.startup_service,
            self.thresholds,
            now_monotonic=139,
        )

        self.assertEqual(state.status, "healthy")
        self.assertEqual(event, "recovered")


class NetworkCheckTests(unittest.TestCase):

    def test_http_check_accepts_expected_status(self):

        class Handler(BaseHTTPRequestHandler):

            def do_GET(self):
                self.send_response(200)
                self.end_headers()
                self.wfile.write(b"ok")

            def log_message(self, _format, *_args):
                pass

        server = ThreadingHTTPServer(
            ("127.0.0.1", 0),
            Handler,
        )

        thread = threading.Thread(
            target=server.serve_forever,
            daemon=True,
        )

        thread.start()

        try:
            service = Service(
                "local-web",
                "http",
                2000,
                url=f"http://127.0.0.1:{server.server_port}/",
                expected_status=200,
            )

            result = check_service(service, timeout_seconds=1)

            self.assertTrue(result.ok)
            self.assertIn("HTTP 200", result.detail)

        finally:
            server.shutdown()
            server.server_close()
            thread.join(timeout=2)

    def test_tcp_check_connects_to_listening_socket(self):
        listener = socket.socket(socket.AF_INET, socket.SOCK_STREAM)
        listener.bind(("127.0.0.1", 0))
        listener.listen(1)

        try:
            service = Service(
                "local-tcp",
                "tcp",
                2000,
                host="127.0.0.1",
                port=listener.getsockname()[1],
            )

            result = check_service(service, timeout_seconds=1)

            self.assertTrue(result.ok)
            self.assertIn(
                "TCP connection established",
                result.detail,
            )

        finally:
            listener.close()

    def test_tcp_check_reports_connection_refused(self):
        with socket.socket(socket.AF_INET, socket.SOCK_STREAM) as probe:
            probe.bind(("127.0.0.1", 0))
            unused_port = probe.getsockname()[1]

        service = Service(
            "closed-port",
            "tcp",
            2000,
            host="127.0.0.1",
            port=unused_port,
        )

        result = check_service(service, timeout_seconds=0.5)

        self.assertFalse(result.ok)
        self.assertTrue(result.detail)


if __name__ == "__main__":
    unittest.main()
