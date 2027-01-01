
import json
import socket
import tempfile
import threading
import unittest
from http.server import BaseHTTPRequestHandler, ThreadingHTTPServer
from pathlib import Path

from src.health_monitor import (
    AlertManager,
    CheckResult,
    DedicatedServer,
    HistoryStore,
    Metrics,
    PostgresHistoryStore,
    Service,
    ServiceState,
    ShutdownController,
    Thresholds,
    check_service,
    create_history_store,
    dispatch_alert,
    evaluate_result,
    load_configuration,
    update_heartbeat,
)


class FoundationTests(unittest.TestCase):

    def test_status_basic_auth_accepts_and_rejects_credentials(self):
        server = DedicatedServer(
            8088,
            basic_auth_user="reader",
            basic_auth_password="secret",
        )
        encoded = __import__("base64").b64encode(b"reader:secret").decode("ascii")
        self.assertTrue(server._authorized({"Authorization": f"Basic {encoded}"}))
        self.assertFalse(server._authorized({"Authorization": "Basic " + __import__("base64").b64encode(b"reader:no").decode("ascii")}))
        self.assertFalse(server._authorized({}))

    def test_metrics_render_core_series(self):
        metrics = Metrics()
        metrics.record_check("web", "healthy", 0, 12.5)
        metrics.record_transition("web", "ready")
        metrics.record_cycle()
        rendered = metrics.render()
        self.assertIn("monitor_uptime_seconds", rendered)
        self.assertIn('monitor_checks_total{service="web",status="healthy"}', rendered)
        self.assertIn('monitor_state_transitions_total{service="web",event="ready"}', rendered)
        self.assertIn("monitor_check_cycles_total 1", rendered)
        self.assertIn('monitor_probe_latency_ms_avg{service="web"}', rendered)
        self.assertIn('monitor_probe_latency_ms_p50{service="web"}', rendered)
        self.assertIn('monitor_probe_latency_ms_p95{service="web"}', rendered)
        self.assertIn('monitor_probe_latency_ms_p99{service="web"}', rendered)
        self.assertIn('monitor_probe_freshness_seconds{service="web"}', rendered)
        self.assertIn('monitor_service_status{service="web",status="healthy"} 1', rendered)
        self.assertIn('monitor_service_status{service="web",status="unhealthy"} 0', rendered)

    def test_metrics_service_status_is_one_hot_and_updates(self):
        metrics = Metrics()
        metrics.record_check("web", "starting", 0, 50.0)
        first = metrics.render()
        expected_statuses = ("unknown", "starting", "healthy", "degraded", "suspect", "unhealthy")
        for status in expected_statuses:
            expected_val = 1 if status == "starting" else 0
            self.assertIn(f'monitor_service_status{{service="web",status="{status}"}} {expected_val}', first)

        metrics.record_check("web", "unhealthy", 2, 120.0)
        second = metrics.render()
        for status in expected_statuses:
            expected_val = 1 if status == "unhealthy" else 0
            self.assertIn(f'monitor_service_status{{service="web",status="{status}"}} {expected_val}', second)
        self.assertIn('monitor_probe_latency_ms_avg{service="web"}', second)
        self.assertIn('monitor_probe_latency_ms_p50{service="web"}', second)
        self.assertIn('monitor_probe_latency_ms_p95{service="web"}', second)
        self.assertIn('monitor_probe_latency_ms_p99{service="web"}', second)
        self.assertIn('monitor_probe_freshness_seconds{service="web"}', second)

    def test_history_persists_checks_and_transitions(self):
        with tempfile.TemporaryDirectory() as directory:
            store = HistoryStore(Path(directory) / "history.sqlite3")
            store.record_check("web", "healthy", 12.5, 0, "HTTP 200")
            store.record_transition("web", "ready", "healthy", "HTTP 200")
            history = store.recent()
            self.assertEqual(history["checks"][0]["service"], "web")
            self.assertEqual(history["transitions"][0]["event"], "ready")

    def test_alert_deduplicates_and_sends_structured_payload(self):
        sent = []

        class Response:
            status = 202

            def __enter__(self):
                return self

            def __exit__(self, *_args):
                return False

        def opener(request, timeout):
            sent.append(json.loads(request.data.decode("utf-8")))
            return Response()

        alerts = AlertManager("https://hooks.example.test", cooldown_seconds=300, opener=opener)
        self.assertTrue(alerts.send("web", "unhealthy", "unhealthy", "failed"))
        self.assertFalse(alerts.send("web", "unhealthy", "unhealthy", "failed again"))
        self.assertEqual(sent[0]["service"], "web")
        self.assertEqual(sent[0]["severity"], "critical")
        self.assertTrue(sent[0]["incident"])

    def test_alert_retries_transient_errors_with_backoff(self):
        attempts = []
        sleeps = []

        class Response:
            status = 200

            def __enter__(self):
                return self

            def __exit__(self, *_args):
                return False

        def opener(_request, timeout):
            attempts.append(timeout)
            if len(attempts) < 2:
                raise TimeoutError("transient timeout")
            return Response()

        alerts = AlertManager(
            "https://hooks.example.test",
            cooldown_seconds=0,
            opener=opener,
            max_attempts=3,
            backoff_seconds=0.5,
            sleep_fn=sleeps.append,
        )
        self.assertTrue(alerts.send("web", "unhealthy", "unhealthy", "failed"))
        self.assertEqual(len(attempts), 2)
        self.assertEqual(sleeps, [0.5])

    def test_alert_does_not_retry_client_4xx_response(self):
        attempts = []
        sleeps = []

        class BadRequestResponse:
            status = 400

            def __enter__(self):
                return self

            def __exit__(self, *_args):
                return False

        def opener(_request, timeout):
            attempts.append(timeout)
            return BadRequestResponse()

        alerts = AlertManager(
            "https://hooks.example.test",
            cooldown_seconds=0,
            opener=opener,
            max_attempts=3,
            backoff_seconds=0.5,
            sleep_fn=sleeps.append,
        )
        self.assertFalse(alerts.send("web", "unhealthy", "unhealthy", "bad payload"))
        self.assertEqual(len(attempts), 1)
        self.assertEqual(sleeps, [])

    def test_metrics_export_alert_delivery_outcomes(self):
        metrics = Metrics()
        metrics.record_alert("web", "unhealthy", "sent")
        metrics.record_alert("web", "unhealthy", "failed")
        rendered = metrics.render()
        self.assertIn('monitor_alerts_sent_total{service="web",event="unhealthy",outcome="sent"} 1', rendered)
        self.assertIn('monitor_alerts_sent_total{service="web",event="unhealthy",outcome="failed"} 1', rendered)


class _FakeCursor:
    def __init__(self, responses):
        self._responses = list(responses)
        self.executed = []

    def __enter__(self):
        return self

    def __exit__(self, *_args):
        return False

    def execute(self, query, params=None):
        self.executed.append((query, params))

    def fetchone(self):
        return self._responses.pop(0)

    def fetchall(self):
        return self._responses.pop(0)


class _FakeConnection:
    def __init__(self, cursor):
        self._cursor = cursor

    def __enter__(self):
        return self

    def __exit__(self, *_args):
        return False

    def cursor(self):
        return self._cursor


class _FakePool:
    def __init__(self, cursor, kwargs):
        self._cursor = cursor
        self.kwargs = kwargs
        self.closed = False

    def connection(self):
        return _FakeConnection(self._cursor)

    def close(self):
        self.closed = True


class ReliabilityAndShutdownTests(unittest.TestCase):

    def test_postgres_store_uses_pool_factory_and_closes_cleanly(self):
        created = []
        cursor = _FakeCursor([(True,), (True,)])

        def pool_factory(**kwargs):
            pool = _FakePool(cursor, kwargs)
            created.append(pool)
            return pool

        store = PostgresHistoryStore(
            "postgresql://user:pass@db.internal:5432/healthcheck",
            min_size=2,
            max_size=6,
            timeout=3.5,
            pool_factory=pool_factory,
        )
        self.assertEqual(len(created), 1)
        self.assertEqual(created[0].kwargs["min_size"], 2)
        self.assertEqual(created[0].kwargs["max_size"], 6)
        self.assertEqual(created[0].kwargs["timeout"], 3.5)
        self.assertTrue(created[0].kwargs["open"])

        store.record_check("web", "healthy", 10.2, 0, "HTTP 200")
        self.assertIn("INSERT INTO checks", cursor.executed[-1][0])
        store.close()
        self.assertTrue(created[0].closed)

    def test_postgres_store_missing_schema_fails_fast_and_closes_pool(self):
        created = []
        cursor = _FakeCursor([(True,), (False,)])

        def pool_factory(**kwargs):
            pool = _FakePool(cursor, kwargs)
            created.append(pool)
            return pool

        with self.assertRaisesRegex(RuntimeError, "schema is missing"):
            PostgresHistoryStore(
                "postgresql://user:pass@db.internal:5432/healthcheck",
                pool_factory=pool_factory,
            )
        self.assertTrue(created[0].closed)

    def test_create_history_store_never_falls_back_to_sqlite(self):
        with tempfile.TemporaryDirectory() as directory:
            sqlite_path = Path(directory) / "history.sqlite3"
            with self.assertRaisesRegex(ValueError, "STATUS_AUTH_USER"):
                create_history_store(
                    database_url="postgresql://user:pass@db.internal:5432/healthcheck",
                    database_path=sqlite_path,
                    retention_days=7,
                    status_auth_user="",
                    status_auth_password="",
                )
            self.assertFalse(sqlite_path.exists())

            def failing_postgres(_url):
                raise RuntimeError("db unreachable")

            with self.assertRaisesRegex(RuntimeError, "db unreachable"):
                create_history_store(
                    database_url="postgresql://user:pass@db.internal:5432/healthcheck",
                    database_path=sqlite_path,
                    retention_days=7,
                    status_auth_user="operator",
                    status_auth_password="secret",
                    postgres_factory=failing_postgres,
                )
            self.assertFalse(sqlite_path.exists())

    def test_shutdown_controller_interrupts_wait_and_records_signal(self):
        controller = ShutdownController()
        self.assertFalse(controller.stopping)
        self.assertFalse(controller.wait(0.01))
        controller.request_stop(15)
        self.assertTrue(controller.stopping)
        self.assertEqual(controller.signal_number, 15)
        self.assertTrue(controller.wait(5.0))

    def test_dedicated_server_start_and_stop(self):
        server = DedicatedServer(0, metrics=Metrics())
        server.start()
        self.assertIsNotNone(server._server)
        self.assertIsNotNone(server._thread)
        server.stop(timeout_seconds=2.0)
        self.assertIsNone(server._server)
        self.assertIsNone(server._thread)

    def test_status_dashboard_html_uses_live_api_without_dummy_data(self):
        from src.status_ui import render_status_dashboard_html

        html = render_status_dashboard_html().decode("utf-8")
        self.assertIn("fetch(\"/api/status\"", html)
        self.assertIn("Server Health Check", html)
        self.assertNotIn("github-status", html)
        self.assertNotIn("slowweb", html)


class MonitorHeartbeatTests(unittest.TestCase):

    def test_heartbeat_file_is_created(self):
        with tempfile.TemporaryDirectory() as directory:
            heartbeat_path = Path(directory) / "monitor-heartbeat"

            update_heartbeat(heartbeat_path)

            self.assertTrue(heartbeat_path.is_file())


class ConfigurationTests(unittest.TestCase):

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
            )

    def test_rejects_unsupported_check_type(self):
        with tempfile.TemporaryDirectory() as directory:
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
            with (
                self.subTest(value=invalid_value),
                tempfile.TemporaryDirectory() as directory,
            ):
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


class StateTransitionTests(unittest.TestCase):

    def setUp(self):
        self.service = Service(
            "web",
            "http",
            1000,
            url="http://web/",
        )
        self.startup_service = Service(
            "startup",
            "http",
            1000,
            url="http://startup/",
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
        self.assertIsNone(state.first_failure_at)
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

        # The first successful check after a sustained outage is recovery,
        # not initial readiness.
        state, event = evaluate_result(
            state,
            CheckResult(True, 200, "HTTP 200"),
            self.startup_service,
            self.thresholds,
            now_monotonic=127,
        )

        self.assertEqual(state.status, "healthy")
        self.assertTrue(state.ever_healthy)
        self.assertEqual(event, "recovered")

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
        self.assertEqual(event, "ready")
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

            result = check_service(
                service,
                timeout_seconds=1,
            )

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

            result = check_service(
                service,
                timeout_seconds=1,
            )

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

        result = check_service(
            service,
            timeout_seconds=0.5,
        )

        self.assertFalse(result.ok)
        self.assertTrue(result.detail)

    def test_dispatch_alert_runs_in_background_and_records_metric(self):
        from concurrent.futures import ThreadPoolExecutor

        started = threading.Event()
        release = threading.Event()

        def slow_opener(_request, timeout=3):
            started.set()
            release.wait(timeout=2)

            class _Resp:
                status = 200

                def __enter__(self):
                    return self

                def __exit__(self, *_args):
                    return False

            return _Resp()

        alerts = AlertManager(
            "http://example.invalid/hook",
            cooldown_seconds=0,
            opener=slow_opener,
            max_attempts=1,
        )
        metrics = Metrics()
        with ThreadPoolExecutor(max_workers=1) as executor:
            future = dispatch_alert(
                executor,
                alerts,
                metrics,
                "web",
                "unhealthy",
                "unhealthy",
                "timeout",
            )
            self.assertTrue(started.wait(timeout=1))
            self.assertFalse(future.done())
            release.set()
            self.assertTrue(future.result(timeout=2))

        rendered = metrics.render()
        self.assertIn(
            'monitor_alerts_sent_total{service="web",event="unhealthy",outcome="sent"} 1',
            rendered,
        )

    def test_load_configuration_supports_env_json_overrides(self):
        with tempfile.TemporaryDirectory() as tmp:
            tmp_path = Path(tmp)
            services_file = tmp_path / "missing_services.json"
            thresholds_file = tmp_path / "missing_thresholds.json"
            services, thresholds = load_configuration(
                services_file,
                thresholds_file,
                services_json=json.dumps({
                    "services": [
                        {
                            "name": "api",
                            "type": "http",
                            "url": "https://example.com/health",
                            "expected_status": 200,
                            "max_latency_ms": 800,
                            "startup_grace_seconds": 10,
                        }
                    ]
                }),
                thresholds_json=json.dumps({
                    "check_interval_seconds": 5,
                    "timeout_seconds": 2,
                    "max_consecutive_failures": 3,
                }),
            )
            self.assertEqual(len(services), 1)
            self.assertEqual(services[0].name, "api")
            self.assertEqual(thresholds.check_interval_seconds, 5)

    def test_migrate_requires_database_url_and_executes_sql(self):
        from src.migrate import run_migrations

        with tempfile.TemporaryDirectory() as tmp:
            sql_path = Path(tmp) / "001_init.sql"
            sql_path.write_text("CREATE TABLE IF NOT EXISTS t (id INT);", encoding="utf-8")

            with self.assertRaises(ValueError):
                run_migrations("", sql_path)

            executed = []

            class _FakeConn:
                def __enter__(self):
                    return self

                def __exit__(self, *_args):
                    return False

                def execute(self, sql):
                    executed.append(sql)

                def commit(self):
                    executed.append("COMMIT")

            run_migrations("postgresql://user:pass@host:5432/db", sql_path, connector=lambda _u: _FakeConn())
            self.assertEqual(executed, ["CREATE TABLE IF NOT EXISTS t (id INT);", "COMMIT"])

    def test_resolve_database_url_builds_dsn_from_db_env(self):
        from src.health_monitor import resolve_database_url

        self.assertEqual(
            resolve_database_url({"DATABASE_URL": "postgresql://direct/db"}),
            "postgresql://direct/db",
        )
        self.assertEqual(resolve_database_url({}), "")
        dsn = resolve_database_url({
            "DB_HOST": "rds.internal",
            "DB_PORT": "5432",
            "DB_NAME": "healthcheck",
            "DB_USER": "healthcheck",
            "DB_PASSWORD": "p@ss/word",
        })
        self.assertEqual(
            dsn,
            "postgresql://healthcheck:p%40ss%2Fword@rds.internal:5432/healthcheck?sslmode=require",
        )

    def test_status_api_exposes_sanitized_targets_and_thresholds(self):
        from urllib.request import urlopen

        with tempfile.TemporaryDirectory() as tmp:
            history = HistoryStore(Path(tmp) / "history.sqlite3", retention_days=7)
            svc = Service(
                "secret-api",
                "http",
                750,
                url="https://user:supersecret@api.example.com:8443/health",
                expected_status=200,
                startup_grace_seconds=15,
            )
            thresholds = Thresholds(
                check_interval_seconds=9,
                timeout_seconds=2,
                max_consecutive_failures=2,
            )
            states = {"secret-api": ServiceState(status="healthy", ever_healthy=True)}
            server = DedicatedServer(
                0,
                states=states,
                history=history,
                services=[svc],
                thresholds=thresholds,
            )
            server.start()
            try:
                port = server._server.server_port
                with urlopen(f"http://127.0.0.1:{port}/api/status", timeout=2) as resp:
                    data = json.loads(resp.read().decode("utf-8"))
                self.assertEqual(
                    data["services"]["secret-api"]["target"],
                    "https://api.example.com:8443/health",
                )
                self.assertNotIn("supersecret", json.dumps(data))
                self.assertEqual(data["services"]["secret-api"]["max_latency_ms"], 750)
                self.assertEqual(data["thresholds"]["check_interval_seconds"], 9)
            finally:
                server.stop()
                history.close()


if __name__ == "__main__":
    unittest.main()
