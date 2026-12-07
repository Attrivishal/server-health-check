
import json
import socket
import tempfile
import threading
import unittest

from http.server import BaseHTTPRequestHandler, ThreadingHTTPServer
from pathlib import Path

from src.health_monitor import (
    CheckResult,
    Service,
    ServiceState,
    Thresholds,
    check_service,
    evaluate_result,
    load_configuration,
)


class ConfigurationTests(unittest.TestCase):

<<<<<<< HEAD
    def setUp(self):
        self.thresholds_data = {
            "check_interval_seconds": 10,
            "timeout_seconds": 2,
            "max_consecutive_failures": 2,
        }

    def write_configuration(self, directory, services_data):
        root = Path(directory)
        services_path = root / "services.json"
        thresholds_path = root / "thresholds.json"

        services_path.write_text(
            json.dumps(services_data),
            encoding="utf-8",
        )

        thresholds_path.write_text(
            json.dumps(self.thresholds_data),
            encoding="utf-8",
        )

        return services_path, thresholds_path

    def test_loads_http_and_tcp_services_and_thresholds(self):
        with tempfile.TemporaryDirectory() as directory:
            services_data = {
=======
    def test_loads_http_and_tcp_services_and_thresholds(self):
        with tempfile.TemporaryDirectory() as directory:
            root = Path(directory)
            services = root / "services.json"
            thresholds = root / "thresholds.json"

            services.write_text(json.dumps({
>>>>>>> 593572b14f8ffd3a234f852fb9b4718bb9dbea16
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
<<<<<<< HEAD
                        "startup_grace_seconds": 10,
                    },
                ]
            }

            services_path, thresholds_path = (
                self.write_configuration(directory, services_data)
            )

            services, thresholds = load_configuration(
                services_path,
                thresholds_path,
            )

            self.assertEqual(
                [service.name for service in services],
                ["web", "cache"],
            )

            self.assertEqual(
                services[0].startup_grace_seconds,
                15,
            )

            self.assertEqual(
                services[1].startup_grace_seconds,
                10,
            )

            self.assertEqual(
                thresholds.max_consecutive_failures,
                2,
            )

    def test_missing_grace_period_defaults_to_zero(self):
        with tempfile.TemporaryDirectory() as directory:
            services_data = {
                "services": [
                    {
                        "name": "web",
                        "type": "http",
                        "url": "http://web/",
                    }
                ]
            }

            services_path, thresholds_path = (
                self.write_configuration(directory, services_data)
            )

            services, _ = load_configuration(
                services_path,
                thresholds_path,
            )

            self.assertEqual(
                services[0].startup_grace_seconds,
                0,
=======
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
>>>>>>> 593572b14f8ffd3a234f852fb9b4718bb9dbea16
            )

    def test_rejects_unsupported_check_type(self):
        with tempfile.TemporaryDirectory() as directory:
<<<<<<< HEAD
            services_data = {
                "services": [
                    {
                        "name": "db",
                        "type": "sql",
                    }
                ]
            }

            services_path, thresholds_path = (
                self.write_configuration(directory, services_data)
            )

            with self.assertRaisesRegex(
                ValueError,
                "unsupported type",
            ):
                load_configuration(
                    services_path,
                    thresholds_path,
                )

    def test_rejects_invalid_startup_grace_values(self):
        invalid_values = [
            -1,
            True,
            float("nan"),
            float("inf"),
            "15",
        ]

        for invalid_value in invalid_values:
            with self.subTest(value=invalid_value):
                with tempfile.TemporaryDirectory() as directory:
                    services_data = {
                        "services": [
                            {
                                "name": "web",
                                "type": "http",
                                "url": "http://web/",
                                "startup_grace_seconds": invalid_value,
                            }
                        ]
                    }

                    services_path, thresholds_path = (
                        self.write_configuration(
                            directory,
                            services_data,
                        )
                    )

                    with self.assertRaisesRegex(
                        ValueError,
                        "startup_grace_seconds",
                    ):
                        load_configuration(
                            services_path,
                            thresholds_path,
                        )
=======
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
>>>>>>> 593572b14f8ffd3a234f852fb9b4718bb9dbea16


class StateTransitionTests(unittest.TestCase):

    def setUp(self):
        self.service = Service(
            "web",
            "http",
            1000,
            url="http://web/",
        )

<<<<<<< HEAD
=======
        self.startup_service = Service(
            "slowweb",
            "http",
            1500,
            url="http://slowweb:8081/",
            startup_grace_seconds=15,
        )

>>>>>>> 593572b14f8ffd3a234f852fb9b4718bb9dbea16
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
<<<<<<< HEAD
=======
            ever_healthy=True,
>>>>>>> 593572b14f8ffd3a234f852fb9b4718bb9dbea16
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
<<<<<<< HEAD
        self.assertIsNone(state.first_failure_at)
=======
>>>>>>> 593572b14f8ffd3a234f852fb9b4718bb9dbea16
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


class StartupGraceTests(unittest.TestCase):

    def setUp(self):
        self.service = Service(
            "slowweb",
            "http",
            1500,
            url="http://slowweb:8081/healthz",
            startup_grace_seconds=15,
        )

        self.thresholds = Thresholds(
            check_interval_seconds=10,
            timeout_seconds=2,
            max_consecutive_failures=2,
        )

        self.failed_result = CheckResult(
            False,
            20,
            "HTTP 503; expected 200",
        )

        self.healthy_result = CheckResult(
            True,
            25,
            "HTTP 200",
        )

    def test_startup_failures_do_not_become_unhealthy_during_grace(self):
        state, event = evaluate_result(
            ServiceState(),
            self.failed_result,
            self.service,
            self.thresholds,
            now=100,
        )

        self.assertEqual(state.status, "starting")
        self.assertEqual(state.consecutive_failures, 0)
        self.assertEqual(event, "starting")

        state, event = evaluate_result(
            state,
            self.failed_result,
            self.service,
            self.thresholds,
            now=110,
        )

        self.assertEqual(state.status, "starting")
        self.assertEqual(state.consecutive_failures, 0)
        self.assertIsNone(event)

        state, event = evaluate_result(
            state,
            self.failed_result,
            self.service,
            self.thresholds,
            now=114.9,
        )

        self.assertEqual(state.status, "starting")
        self.assertEqual(state.consecutive_failures, 0)

    def test_failure_counting_begins_after_grace_expires(self):
        state, _ = evaluate_result(
            ServiceState(),
            self.failed_result,
            self.service,
            self.thresholds,
            now=100,
        )

        state, event = evaluate_result(
            state,
            self.failed_result,
            self.service,
            self.thresholds,
            now=110,
        )

        self.assertEqual(state.status, "starting")

        state, event = evaluate_result(
            state,
            self.failed_result,
            self.service,
            self.thresholds,
            now=115,
        )

        self.assertEqual(state.status, "suspect")
        self.assertEqual(state.consecutive_failures, 1)
        self.assertIsNone(event)

    def test_never_ready_service_detected_within_30_seconds(self):
        state = ServiceState()
        first_failed_probe_at = 100

        probe_times = [
            100,
            110,
            120,
            130,
        ]

        for probe_time in probe_times:
            state, event = evaluate_result(
                state,
                self.failed_result,
                self.service,
                self.thresholds,
                now=probe_time,
            )

        self.assertEqual(state.status, "unhealthy")
        self.assertEqual(state.consecutive_failures, 2)
        self.assertEqual(event, "unhealthy")

        detection_elapsed = (
            probe_times[-1] - first_failed_probe_at
        )

        self.assertEqual(detection_elapsed, 30)
        self.assertLessEqual(detection_elapsed, 30)

    def test_service_becoming_healthy_during_startup(self):
        state, _ = evaluate_result(
            ServiceState(),
            self.failed_result,
            self.service,
            self.thresholds,
            now=100,
        )

        state, event = evaluate_result(
            state,
            self.healthy_result,
            self.service,
            self.thresholds,
            now=105,
        )

        self.assertEqual(state.status, "healthy")
        self.assertTrue(state.ever_healthy)
        self.assertEqual(state.consecutive_failures, 0)
        self.assertIsNone(state.first_failure_at)


class RecoveryAndSubsequentFailureTests(unittest.TestCase):

    def setUp(self):
        self.service = Service(
            "web",
            "http",
            1000,
            url="http://web/",
            startup_grace_seconds=15,
        )

        self.thresholds = Thresholds(
            check_interval_seconds=10,
            timeout_seconds=2,
            max_consecutive_failures=2,
        )

        self.failed_result = CheckResult(
            False,
            20,
            "connection refused",
        )

        self.healthy_result = CheckResult(
            True,
            25,
            "HTTP 200",
        )

    def test_recovery_resets_failure_count(self):
        initial = ServiceState(
            status="unhealthy",
            consecutive_failures=3,
            first_check_at=0,
            ever_healthy=True,
            first_failure_at=10,
        )

        state, event = evaluate_result(
            initial,
            self.healthy_result,
            self.service,
            self.thresholds,
            now=30,
        )

        self.assertEqual(state.status, "healthy")
        self.assertEqual(state.consecutive_failures, 0)
        self.assertIsNone(state.first_failure_at)
        self.assertTrue(state.ever_healthy)
        self.assertEqual(event, "recovered")

    def test_failure_after_recovery_does_not_restart_startup_grace(self):
        # The service first becomes healthy.
        state, _ = evaluate_result(
            ServiceState(),
            self.healthy_result,
            self.service,
            self.thresholds,
            now=0,
        )

        self.assertEqual(state.status, "healthy")
        self.assertTrue(state.ever_healthy)

        # It fails once.
        state, event = evaluate_result(
            state,
            self.failed_result,
            self.service,
            self.thresholds,
            now=10,
        )

        self.assertEqual(state.status, "suspect")
        self.assertEqual(state.consecutive_failures, 1)
        self.assertIsNone(event)

        # A second consecutive failure makes it unhealthy.
        state, event = evaluate_result(
            state,
            self.failed_result,
            self.service,
            self.thresholds,
            now=20,
        )

        self.assertEqual(state.status, "unhealthy")
        self.assertEqual(event, "unhealthy")

        # A successful probe records recovery.
        state, event = evaluate_result(
            state,
            self.healthy_result,
            self.service,
            self.thresholds,
            now=30,
        )

        self.assertEqual(state.status, "healthy")
        self.assertEqual(state.consecutive_failures, 0)
        self.assertEqual(event, "recovered")

        # A later failure is counted immediately.
        state, event = evaluate_result(
            state,
            self.failed_result,
            self.service,
            self.thresholds,
            now=40,
        )

        self.assertEqual(state.status, "suspect")
        self.assertEqual(state.consecutive_failures, 1)
        self.assertIsNotNone(state.first_failure_at)

        state, event = evaluate_result(
            state,
            self.failed_result,
            self.service,
            self.thresholds,
            now=50,
        )

        self.assertEqual(state.status, "unhealthy")
        self.assertEqual(event, "unhealthy")

        self.assertTrue(state.ever_healthy)
        self.assertEqual(
            state.first_failure_at,
            40,
        )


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

<<<<<<< HEAD
            result = check_service(
                service,
                timeout_seconds=1,
            )
=======
            result = check_service(service, timeout_seconds=1)
>>>>>>> 593572b14f8ffd3a234f852fb9b4718bb9dbea16

            self.assertTrue(result.ok)
            self.assertIn("HTTP 200", result.detail)

        finally:
            server.shutdown()
            server.server_close()
            thread.join(timeout=2)

    def test_tcp_check_connects_to_listening_socket(self):
        listener = socket.socket(
            socket.AF_INET,
            socket.SOCK_STREAM,
        )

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

<<<<<<< HEAD
            result = check_service(
                service,
                timeout_seconds=1,
            )
=======
            result = check_service(service, timeout_seconds=1)
>>>>>>> 593572b14f8ffd3a234f852fb9b4718bb9dbea16

            self.assertTrue(result.ok)
            self.assertIn(
                "TCP connection established",
                result.detail,
            )

        finally:
            listener.close()

    def test_tcp_check_reports_connection_refused(self):
        with socket.socket(
            socket.AF_INET,
            socket.SOCK_STREAM,
        ) as probe:
            probe.bind(("127.0.0.1", 0))
            unused_port = probe.getsockname()[1]

        service = Service(
            "closed-port",
            "tcp",
            2000,
            host="127.0.0.1",
            port=unused_port,
        )

<<<<<<< HEAD
        result = check_service(
            service,
            timeout_seconds=0.5,
        )
=======
        result = check_service(service, timeout_seconds=0.5)
>>>>>>> 593572b14f8ffd3a234f852fb9b4718bb9dbea16

        self.assertFalse(result.ok)
        self.assertTrue(result.detail)


if __name__ == "__main__":
    unittest.main()
