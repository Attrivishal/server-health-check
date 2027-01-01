"""Monitor HTTP and TCP services configured for the Compose network."""

from __future__ import annotations

import base64
import hmac
import json
import math
import os
import signal
import socket
import sqlite3
import threading
import time
from contextlib import closing
from concurrent.futures import ThreadPoolExecutor
from dataclasses import dataclass
from datetime import UTC, datetime
from http.server import BaseHTTPRequestHandler, ThreadingHTTPServer
from pathlib import Path
from typing import Any
from collections.abc import Mapping
from urllib.error import HTTPError, URLError
from urllib.parse import quote_plus, urlsplit, urlunsplit
from urllib.request import Request, urlopen

try:
    import psycopg
except ImportError:
    psycopg = None

try:
    from psycopg_pool import ConnectionPool
except ImportError:
    ConnectionPool = None

try:
    from src.status_ui import render_status_dashboard_html
except ImportError:
    from status_ui import render_status_dashboard_html


@dataclass(frozen=True)
class Service:
    name: str
    check_type: str
    max_latency_ms: float
    url: str | None = None
    expected_status: int = 200
    host: str | None = None
    port: int | None = None
    startup_grace_seconds: float = 0.0


@dataclass(frozen=True)
class Thresholds:
    check_interval_seconds: int
    timeout_seconds: float
    max_consecutive_failures: int


@dataclass(frozen=True)
class CheckResult:
    ok: bool
    latency_ms: float
    detail: str


@dataclass
class ServiceState:
    status: str = "unknown"
    consecutive_failures: int = 0
    first_check_at: float | None = None
    ever_healthy: bool = False
    first_failure_at: float | None = None


SERVICE_STATUSES = (
    "unknown",
    "starting",
    "healthy",
    "degraded",
    "suspect",
    "unhealthy",
)


class Metrics:
    def __init__(self) -> None:
        self.started_at = time.monotonic()
        self.checks: dict[tuple[str, str], int] = {}
        self.transitions: dict[tuple[str, str], int] = {}
        self.alerts: dict[tuple[str, str, str], int] = {}
        self.failures: dict[str, int] = {}
        self.latencies: dict[str, list[float]] = {}
        self.last_check: dict[str, float] = {}
        self.current_status: dict[str, str] = {}
        self.cycles = 0
        self._lock = threading.Lock()

    def record_check(self, service: str, status: str, failures: int, latency_ms: float) -> None:
        with self._lock:
            key = (service, status)
            self.checks[key] = self.checks.get(key, 0) + 1
            self.failures[service] = failures
            self.latencies.setdefault(service, []).append(latency_ms)
            self.latencies[service] = self.latencies[service][-100:]
            self.last_check[service] = time.monotonic()
            self.current_status[service] = status

    def record_transition(self, service: str, event: str) -> None:
        with self._lock:
            key = (service, event)
            self.transitions[key] = self.transitions.get(key, 0) + 1

    def record_alert(self, service: str, event: str, outcome: str) -> None:
        with self._lock:
            key = (service, event, outcome)
            self.alerts[key] = self.alerts.get(key, 0) + 1

    def record_cycle(self) -> None:
        with self._lock:
            self.cycles += 1

    def render(self) -> str:
        with self._lock:
            now = time.monotonic()
            def percentile(samples: list[float], fraction: float) -> float:
                if not samples:
                    return 0.0
                ordered = sorted(samples)
                rank = max(1, math.ceil(len(ordered) * fraction))
                index = min(len(ordered) - 1, rank - 1)
                return ordered[index]
            lines = [
                "# HELP monitor_uptime_seconds Monitor process uptime.",
                "# TYPE monitor_uptime_seconds gauge",
                f"monitor_uptime_seconds {time.monotonic() - self.started_at:.2f}",
                "# HELP monitor_check_cycles_total Completed monitor check cycles.",
                "# TYPE monitor_check_cycles_total counter",
                f"monitor_check_cycles_total {self.cycles}",
            ]
            for (service, status), count in sorted(self.checks.items()):
                lines.append(f'monitor_checks_total{{service="{service}",status="{status}"}} {count}')
            if self.current_status:
                lines.append(
                    "# HELP monitor_service_status One-hot service status gauge "
                    "(1 for current status, 0 for all other statuses)."
                )
                lines.append("# TYPE monitor_service_status gauge")
                for service, active_status in sorted(self.current_status.items()):
                    for candidate in SERVICE_STATUSES:
                        value = 1 if candidate == active_status else 0
                        lines.append(
                            f'monitor_service_status{{service="{service}",status="{candidate}"}} {value}'
                        )
            for service, count in sorted(self.failures.items()):
                lines.append(f'monitor_consecutive_failures{{service="{service}"}} {count}')
            for service, samples in sorted(self.latencies.items()):
                if samples:
                    lines.append(f'monitor_probe_latency_ms_avg{{service="{service}"}} {sum(samples) / len(samples):.2f}')
                    lines.append(f'monitor_probe_latency_ms_p50{{service="{service}"}} {percentile(samples, 0.50):.2f}')
                    lines.append(f'monitor_probe_latency_ms_p95{{service="{service}"}} {percentile(samples, 0.95):.2f}')
                    lines.append(f'monitor_probe_latency_ms_p99{{service="{service}"}} {percentile(samples, 0.99):.2f}')
            for service, checked_at in sorted(self.last_check.items()):
                lines.append(f'monitor_probe_freshness_seconds{{service="{service}"}} {max(0.0, now - checked_at):.2f}')
            for (service, event), count in sorted(self.transitions.items()):
                lines.append(f'monitor_state_transitions_total{{service="{service}",event="{event}"}} {count}')
            for (service, event, outcome), count in sorted(self.alerts.items()):
                lines.append(
                    f'monitor_alerts_sent_total{{service="{service}",event="{event}",outcome="{outcome}"}} {count}'
                )
        return "\n".join(lines) + "\n"


class HistoryStore:
    def __init__(self, path: Path, retention_days: int = 30) -> None:
        path.parent.mkdir(parents=True, exist_ok=True)
        self.path = path
        self.retention_days = retention_days
        self._lock = threading.Lock()
        with closing(sqlite3.connect(path)) as conn, conn:
            conn.executescript(
                """
                CREATE TABLE IF NOT EXISTS checks (
                    id INTEGER PRIMARY KEY AUTOINCREMENT,
                    timestamp TEXT NOT NULL,
                    service TEXT NOT NULL,
                    status TEXT NOT NULL,
                    latency_ms REAL NOT NULL,
                    consecutive_failures INTEGER NOT NULL,
                    detail TEXT NOT NULL
                );
                CREATE TABLE IF NOT EXISTS transitions (
                    id INTEGER PRIMARY KEY AUTOINCREMENT,
                    timestamp TEXT NOT NULL,
                    service TEXT NOT NULL,
                    event TEXT NOT NULL,
                    status TEXT NOT NULL,
                    detail TEXT NOT NULL
                );
                """
            )

    def record_check(self, service: str, status: str, latency: float, failures: int, detail: str) -> None:
        with self._lock, closing(sqlite3.connect(self.path)) as conn, conn:
            conn.execute(
                "INSERT INTO checks(timestamp,service,status,latency_ms,consecutive_failures,detail) VALUES(?,?,?,?,?,?)",
                (utc_now(), service, status, latency, failures, detail),
            )

    def record_transition(self, service: str, event: str, status: str, detail: str) -> None:
        with self._lock, closing(sqlite3.connect(self.path)) as conn, conn:
            conn.execute(
                "INSERT INTO transitions(timestamp,service,event,status,detail) VALUES(?,?,?,?,?)",
                (utc_now(), service, event, status, detail),
            )

    def prune(self) -> None:
        cutoff = datetime.now(UTC).timestamp() - (self.retention_days * 86400)
        cutoff_text = datetime.fromtimestamp(cutoff, UTC).isoformat(timespec="seconds")
        with self._lock, closing(sqlite3.connect(self.path)) as conn, conn:
            conn.execute("DELETE FROM checks WHERE timestamp < ?", (cutoff_text,))
            conn.execute("DELETE FROM transitions WHERE timestamp < ?", (cutoff_text,))

    def recent(self, limit: int = 100) -> dict[str, Any]:
        limit = max(1, min(limit, 1000))
        with self._lock, closing(sqlite3.connect(self.path)) as conn:
            conn.row_factory = sqlite3.Row
            checks = [dict(row) for row in conn.execute(
                "SELECT * FROM checks ORDER BY id DESC LIMIT ?", (limit,)
            )]
            transitions = [dict(row) for row in conn.execute(
                "SELECT * FROM transitions ORDER BY id DESC LIMIT ?", (limit,)
            )]
        return {"checks": checks, "transitions": transitions}

    def close(self) -> None:
        return None


class PostgresHistoryStore:
    def __init__(
        self,
        database_url: str,
        *,
        min_size: int = 1,
        max_size: int = 4,
        timeout: float = 5.0,
        pool_factory: Any = None,
    ) -> None:
        if not database_url or not database_url.strip():
            raise ValueError("DATABASE_URL must be non-empty for PostgreSQL mode")
        if min_size < 1 or max_size < min_size:
            raise ValueError("Pool sizes must satisfy 1 <= min_size <= max_size")
        if not math.isfinite(timeout) or timeout <= 0:
            raise ValueError("Pool timeout must be a positive finite number")
        if pool_factory is None:
            if psycopg is None or ConnectionPool is None:
                raise RuntimeError(
                    "PostgreSQL support requires 'psycopg' and 'psycopg_pool' "
                    "(install psycopg[binary,pool])"
                )
            pool_factory = ConnectionPool
        self.database_url = database_url
        self._pool = pool_factory(
            conninfo=database_url,
            min_size=min_size,
            max_size=max_size,
            timeout=timeout,
            open=True,
        )
        try:
            self._verify_schema()
        except Exception:
            self.close()
            raise

    def _verify_schema(self) -> None:
        with self._pool.connection() as conn, conn.cursor() as cur:
            cur.execute(
                """
                    SELECT EXISTS (
                        SELECT FROM information_schema.tables
                        WHERE table_name = 'checks'
                    )
                    """
            )
            checks_exists = cur.fetchone()[0]
            cur.execute(
                """
                    SELECT EXISTS (
                        SELECT FROM information_schema.tables
                        WHERE table_name = 'transitions'
                    )
                    """
            )
            transitions_exists = cur.fetchone()[0]
        if not checks_exists or not transitions_exists:
            raise RuntimeError(
                "PostgreSQL schema is missing; apply migrations/001_init.sql "
                "before starting cloud mode"
            )

    def record_check(self, service: str, status: str, latency: float, failures: int, detail: str) -> None:
        with self._pool.connection() as conn, conn.cursor() as cur:
            cur.execute(
                "INSERT INTO checks(timestamp,service,status,latency_ms,consecutive_failures,detail) VALUES(%s,%s,%s,%s,%s,%s)",
                (utc_now(), service, status, latency, failures, detail),
            )

    def record_transition(self, service: str, event: str, status: str, detail: str) -> None:
        with self._pool.connection() as conn, conn.cursor() as cur:
            cur.execute(
                "INSERT INTO transitions(timestamp,service,event,status,detail) VALUES(%s,%s,%s,%s,%s)",
                (utc_now(), service, event, status, detail),
            )

    def recent(self, limit: int = 100) -> dict[str, Any]:
        limit = max(1, min(limit, 1000))
        with self._pool.connection() as conn, conn.cursor() as cur:
            cur.execute(
                "SELECT id,timestamp,service,status,latency_ms,consecutive_failures,detail FROM checks ORDER BY id DESC LIMIT %s",
                (limit,),
            )
            checks = [
                dict(zip(("id", "timestamp", "service", "status", "latency_ms", "consecutive_failures", "detail"), row, strict=True))
                for row in cur.fetchall()
            ]
            cur.execute(
                "SELECT id,timestamp,service,event,status,detail FROM transitions ORDER BY id DESC LIMIT %s",
                (limit,),
            )
            transitions = [
                dict(zip(("id", "timestamp", "service", "event", "status", "detail"), row, strict=True))
                for row in cur.fetchall()
            ]
        return {"checks": checks, "transitions": transitions}

    def prune(self) -> None:
        return None

    def close(self) -> None:
        if self._pool is not None:
            self._pool.close()
            self._pool = None


def resolve_database_url(env: Mapping[str, str] | None = None) -> str:
    """Return DATABASE_URL or build a PostgreSQL DSN from DB_* environment variables."""
    source = os.environ if env is None else env
    direct = source.get("DATABASE_URL", "").strip()
    if direct:
        return direct
    host = source.get("DB_HOST", "").strip()
    if not host:
        return ""
    user = quote_plus(source.get("DB_USER", "healthcheck").strip() or "healthcheck")
    password = quote_plus(source.get("DB_PASSWORD", ""))
    port = source.get("DB_PORT", "5432").strip() or "5432"
    dbname = source.get("DB_NAME", "healthcheck").strip() or "healthcheck"
    sslmode = source.get("DB_SSLMODE", "require").strip() or "require"
    auth = f"{user}:{password}@" if password else f"{user}@"
    return f"postgresql://{auth}{host}:{port}/{dbname}?sslmode={quote_plus(sslmode)}"


def create_history_store(
    *,
    database_url: str,
    database_path: Path,
    retention_days: int,
    status_auth_user: str = "",
    status_auth_password: str = "",
    postgres_factory: Any = PostgresHistoryStore,
) -> HistoryStore | PostgresHistoryStore:
    """Create cloud PostgreSQL or local SQLite history storage without silent fallback."""
    cleaned_url = database_url.strip()
    if cleaned_url:
        missing = []
        if not status_auth_user.strip():
            missing.append("STATUS_AUTH_USER")
        if not status_auth_password.strip():
            missing.append("STATUS_AUTH_PASSWORD")
        if missing:
            raise ValueError(
                "Cloud DATABASE_URL mode requires STATUS_AUTH_USER and "
                "STATUS_AUTH_PASSWORD"
            )
        return postgres_factory(cleaned_url)
    store = HistoryStore(database_path, retention_days)
    store.prune()
    return store


class ShutdownController:
    """Coordinates immediate, testable shutdown for SIGTERM/SIGINT handling."""

    def __init__(self) -> None:
        self._event = threading.Event()
        self.signal_number: int | None = None

    @property
    def stopping(self) -> bool:
        return self._event.is_set()

    def request_stop(self, signum: int | None = None, _frame: Any = None) -> None:
        if self.signal_number is None and signum is not None:
            self.signal_number = signum
        self._event.set()

    def wait(self, timeout_seconds: float) -> bool:
        if timeout_seconds <= 0:
            return self.stopping
        return self._event.wait(timeout=timeout_seconds)


def _read_json(path: Path) -> dict[str, Any]:
    try:
        value = json.loads(path.read_text(encoding="utf-8"))
    except FileNotFoundError as exc:
        raise ValueError(f"Configuration file not found: {path}") from exc
    except json.JSONDecodeError as exc:
        raise ValueError(f"Invalid JSON in {path}: {exc.msg}") from exc
    if not isinstance(value, dict):
        raise ValueError(f"Configuration root must be a JSON object: {path}")
    return value


def _parse_json_object(raw: str, source_name: str) -> dict[str, Any]:
    try:
        value = json.loads(raw)
    except json.JSONDecodeError as exc:
        raise ValueError(f"Invalid JSON in {source_name}: {exc.msg}") from exc
    if not isinstance(value, dict):
        raise ValueError(f"Configuration root must be a JSON object: {source_name}")
    return value


def _validate_positive_number(
    value: Any,
    field_name: str,
    service_name: str,
    allow_zero: bool = False,
) -> float:
    if (
        isinstance(value, bool)
        or not isinstance(value, (int, float))
        or not math.isfinite(value)
    ):
        raise ValueError(f"Service '{service_name}' {field_name} must be a valid number")
    if allow_zero:
        if value < 0:
            raise ValueError(f"Service '{service_name}' {field_name} cannot be negative")
    elif value <= 0:
        raise ValueError(f"Service '{service_name}' {field_name} must be greater than zero")
    return float(value)


def load_configuration(
    services_path: Path,
    thresholds_path: Path,
    services_json: str = "",
    thresholds_json: str = "",
) -> tuple[list[Service], Thresholds]:
    service_data = (
        _parse_json_object(services_json, "SERVICES_JSON")
        if services_json.strip()
        else _read_json(services_path)
    )
    threshold_data = (
        _parse_json_object(thresholds_json, "THRESHOLDS_JSON")
        if thresholds_json.strip()
        else _read_json(thresholds_path)
    )
    raw_services = service_data.get("services")
    if not isinstance(raw_services, list) or not raw_services:
        raise ValueError("services.json must contain a non-empty 'services' array")

    services: list[Service] = []
    names: set[str] = set()
    for index, raw in enumerate(raw_services, start=1):
        if not isinstance(raw, dict):
            raise ValueError(f"Service entry {index} must be an object")
        name = raw.get("name")
        check_type = raw.get("type")
        if not isinstance(name, str) or not name.strip():
            raise ValueError(f"Service entry {index} needs a non-empty name")
        if name in names:
            raise ValueError(f"Duplicate service name: {name}")
        names.add(name)
        if check_type not in {"http", "tcp"}:
            raise ValueError(f"Service '{name}' has unsupported type; use 'http' or 'tcp'")

        max_latency = _validate_positive_number(
            raw.get("max_latency_ms", 1000),
            "max_latency_ms",
            name,
        )
        startup_grace = _validate_positive_number(
            raw.get("startup_grace_seconds", 0),
            "startup_grace_seconds",
            name,
            allow_zero=True,
        )

        if check_type == "http":
            url = raw.get("url")
            expected_status = raw.get("expected_status", 200)
            if not isinstance(url, str) or not url.startswith(("http://", "https://")):
                raise ValueError(f"HTTP service '{name}' needs an http:// or https:// URL")
            if (
                not isinstance(expected_status, int)
                or isinstance(expected_status, bool)
                or not 100 <= expected_status <= 599
            ):
                raise ValueError(
                    f"HTTP service '{name}' expected_status must be between 100 and 599"
                )
            services.append(
                Service(
                    name=name,
                    check_type=check_type,
                    max_latency_ms=max_latency,
                    url=url,
                    expected_status=expected_status,
                    startup_grace_seconds=startup_grace,
                )
            )
        else:
            host = raw.get("host")
            port = raw.get("port")
            if not isinstance(host, str) or not host.strip():
                raise ValueError(f"TCP service '{name}' needs a host")
            if (
                not isinstance(port, int)
                or isinstance(port, bool)
                or not 1 <= port <= 65535
            ):
                raise ValueError(f"TCP service '{name}' port must be between 1 and 65535")
            services.append(
                Service(
                    name=name,
                    check_type=check_type,
                    max_latency_ms=max_latency,
                    host=host,
                    port=port,
                    startup_grace_seconds=startup_grace,
                )
            )

    interval = threshold_data.get("check_interval_seconds", 10)
    timeout = threshold_data.get("timeout_seconds", 2)
    failures = threshold_data.get("max_consecutive_failures", 2)
    if not isinstance(interval, int) or isinstance(interval, bool) or interval < 1:
        raise ValueError("check_interval_seconds must be an integer of at least 1")
    if (
        isinstance(timeout, bool)
        or not isinstance(timeout, (int, float))
        or not math.isfinite(timeout)
        or timeout <= 0
    ):
        raise ValueError("timeout_seconds must be a positive number")
    if not isinstance(failures, int) or isinstance(failures, bool) or failures < 1:
        raise ValueError("max_consecutive_failures must be an integer of at least 1")

    return services, Thresholds(
        check_interval_seconds=interval,
        timeout_seconds=float(timeout),
        max_consecutive_failures=failures,
    )


def check_service(service: Service, timeout_seconds: float) -> CheckResult:
    started = time.monotonic()
    try:
        if service.check_type == "http":
            request = Request(service.url or "", headers={"User-Agent": "server-health-check/1.0"})
            try:
                with urlopen(request, timeout=timeout_seconds) as response:
                    actual_status = response.status
            except HTTPError as exc:
                actual_status = exc.code
            ok = actual_status == service.expected_status
            detail = f"HTTP {actual_status}; expected {service.expected_status}"
        else:
            with socket.create_connection(
                (service.host or "", service.port or 0),
                timeout=timeout_seconds,
            ):
                pass
            ok = True
            detail = f"TCP connection established to {service.host}:{service.port}"
    except (OSError, URLError, TimeoutError) as exc:
        ok = False
        detail = f"{type(exc).__name__}: {exc}"

    latency_ms = (time.monotonic() - started) * 1000
    if ok and latency_ms > service.max_latency_ms:
        detail += f"; latency exceeded {service.max_latency_ms:g} ms target"
    return CheckResult(ok=ok, latency_ms=round(latency_ms, 2), detail=detail)


def evaluate_result(
    previous: ServiceState,
    result: CheckResult,
    service: Service,
    thresholds: Thresholds,
    *,
    now: float | None = None,
    now_monotonic: float | None = None,
) -> tuple[ServiceState, str | None]:
    """Evaluate a probe and return the new state and transition event."""
    if now is not None and now_monotonic is not None:
        raise ValueError("Use only one of now and now_monotonic")
    evaluated_at = time.monotonic()
    if now is not None:
        evaluated_at = now
    elif now_monotonic is not None:
        evaluated_at = now_monotonic

    prior_status = previous.status
    first_check_at = previous.first_check_at
    if first_check_at is None:
        first_check_at = evaluated_at
    ever_healthy = previous.ever_healthy
    first_failure_at = previous.first_failure_at

    if not result.ok:
        startup_elapsed = max(0.0, evaluated_at - first_check_at)
        if not ever_healthy and startup_elapsed < service.startup_grace_seconds:
            state = ServiceState(
                status="starting",
                consecutive_failures=0,
                first_check_at=first_check_at,
                ever_healthy=False,
                first_failure_at=None,
            )
            return state, "starting" if prior_status != "starting" else None

        failures = previous.consecutive_failures + 1
        if first_failure_at is None:
            first_failure_at = evaluated_at
        status = "unhealthy" if failures >= thresholds.max_consecutive_failures else "suspect"
        state = ServiceState(
            status=status,
            consecutive_failures=failures,
            first_check_at=first_check_at,
            ever_healthy=ever_healthy,
            first_failure_at=first_failure_at,
        )
    else:
        status = "degraded" if result.latency_ms > service.max_latency_ms else "healthy"
        state = ServiceState(
            status=status,
            consecutive_failures=0,
            first_check_at=first_check_at,
            ever_healthy=True,
            first_failure_at=None,
        )

    transition = None
    if not result.ok:
        if status == "unhealthy" and prior_status != "unhealthy":
            transition = "unhealthy"
    elif status == "healthy" and prior_status in {"suspect", "unhealthy", "degraded"}:
        transition = "recovered"
    elif status == "degraded" and prior_status != "degraded":
        transition = "degraded"
    elif status == "healthy" and not ever_healthy:
        transition = "ready"
    return state, transition


class JsonlLogger:
    def __init__(self, log_path: Path) -> None:
        log_path.parent.mkdir(parents=True, exist_ok=True)
        self._handle = log_path.open("a", encoding="utf-8")

    def write(self, record: dict[str, Any]) -> None:
        line = json.dumps(record, sort_keys=True)
        print(line, flush=True)
        self._handle.write(line + "\n")
        self._handle.flush()

    def close(self) -> None:
        self._handle.close()


def utc_now() -> str:
    return datetime.now(UTC).isoformat(timespec="seconds")


def update_heartbeat(path: Path) -> None:
    path.parent.mkdir(parents=True, exist_ok=True)
    path.touch()


class AlertManager:
    def __init__(
        self,
        webhook_url: str,
        cooldown_seconds: float = 300,
        opener: Any = urlopen,
        max_attempts: int = 3,
        backoff_seconds: float = 0.5,
        sleep_fn: Any = time.sleep,
    ) -> None:
        self.webhook_url = webhook_url
        self.cooldown_seconds = max(0.0, cooldown_seconds)
        self._opener = opener
        self.max_attempts = max(1, max_attempts)
        self.backoff_seconds = max(0.0, backoff_seconds)
        self._sleep = sleep_fn
        self._last_sent: dict[str, float] = {}
        self._lock = threading.Lock()

    def send(self, service: str, event: str, status: str, detail: str) -> bool:
        if not self.webhook_url:
            return False
        now = time.monotonic()
        key = f"{service}:{event}"
        with self._lock:
            previous = self._last_sent.get(key)
            if previous is not None and now - previous < self.cooldown_seconds:
                return False
            self._last_sent[key] = now
        severity = "critical" if event in {"unhealthy", "starting"} else "info"
        payload = json.dumps({
            "severity": severity,
            "service": service,
            "event": event,
            "status": status,
            "timestamp": utc_now(),
            "detail": detail,
            "incident": event == "unhealthy",
            "recovery": event in {"ready", "recovered"},
        }).encode("utf-8")
        request = Request(
            self.webhook_url,
            data=payload,
            headers={"Content-Type": "application/json", "User-Agent": "server-health-check/1.0"},
            method="POST",
        )
        for attempt in range(1, self.max_attempts + 1):
            try:
                with self._opener(request, timeout=3) as response:
                    if 200 <= response.status < 300:
                        return True
                    if 400 <= response.status < 500:
                        return False
            except HTTPError as exc:
                if 400 <= exc.code < 500:
                    return False
            except (OSError, URLError, TimeoutError):
                pass
            if attempt < self.max_attempts and self.backoff_seconds > 0:
                self._sleep(self.backoff_seconds * (2 ** (attempt - 1)))
        return False


def dispatch_alert(
    executor: ThreadPoolExecutor,
    alerts: AlertManager,
    metrics: Metrics,
    service_name: str,
    transition: str,
    status: str,
    detail: str,
) -> Any:
    """Submit webhook delivery in the background so retries never block the probe cycle."""

    def _send_and_record() -> bool:
        delivered = alerts.send(service_name, transition, status, detail)
        metrics.record_alert(
            service_name,
            transition,
            "sent" if delivered else "failed",
        )
        return delivered

    return executor.submit(_send_and_record)


def _sanitize_target(service: Service) -> str:
    """Return a credential-free display target for status API consumers."""
    if service.check_type == "http":
        parts = urlsplit(service.url)
        host = parts.hostname or ""
        port = f":{parts.port}" if parts.port else ""
        netloc = f"{host}{port}" if host else parts.netloc.split("@")[-1]
        return urlunsplit((parts.scheme, netloc, parts.path, parts.query, ""))
    return f"{service.host}:{service.port}"


class DedicatedServer:
    def __init__(
        self,
        port: int,
        metrics: Metrics | None = None,
        states: dict[str, ServiceState] | None = None,
        history: HistoryStore | None = None,
        basic_auth_user: str = "",
        basic_auth_password: str = "",
        services: list[Service] | None = None,
        thresholds: Thresholds | None = None,
    ) -> None:
        self.port = port
        self.metrics = metrics
        self.states = states or {}
        self.history = history
        self.basic_auth_user = basic_auth_user
        self.basic_auth_password = basic_auth_password
        self.services = {svc.name: svc for svc in (services or [])}
        self.thresholds = thresholds
        self._thread: threading.Thread | None = None
        self._server: ThreadingHTTPServer | None = None

    def _authorized(self, headers: Any) -> bool:
        if not self.basic_auth_user:
            return True
        expected = f"{self.basic_auth_user}:{self.basic_auth_password}".encode()
        authorization = headers.get("Authorization", "")
        scheme, _, encoded = authorization.partition(" ")
        if scheme.lower() != "basic":
            return False
        try:
            provided = base64.b64decode(encoded.strip(), validate=True)
        except ValueError:
            return False
        return hmac.compare_digest(provided, expected)

    def start(self) -> None:
        owner = self

        class Handler(BaseHTTPRequestHandler):
            def log_message(self, _format: str, *_args: Any) -> None:
                return

            def do_GET(self) -> None:
                path = self.path.split("?", 1)[0]
                if path != "/health" and not owner._authorized(self.headers):
                    self.send_response(401)
                    self.send_header("WWW-Authenticate", 'Basic realm="Server Health Check"')
                    self.send_header("Content-Length", "0")
                    self.end_headers()
                    return
                if path == "/health":
                    body = b'{"status":"ok"}'
                    self.send_response(200)
                    self.send_header("Content-Type", "application/json")
                    self.send_header("Content-Length", str(len(body)))
                    self.end_headers()
                    self.wfile.write(body)
                    return
                if owner.metrics is not None and path == "/metrics":
                    body = owner.metrics.render().encode("utf-8")
                    self.send_response(200)
                    self.send_header("Content-Type", "text/plain; version=0.0.4")
                    self.send_header("Content-Length", str(len(body)))
                    self.end_headers()
                    self.wfile.write(body)
                    return
                if owner.history is not None and path in {"/", "/api/status"}:
                    service_payload = {}
                    for name, state in owner.states.items():
                        entry: dict[str, Any] = {
                            "status": state.status,
                            "consecutive_failures": state.consecutive_failures,
                            "ever_healthy": state.ever_healthy,
                        }
                        svc = owner.services.get(name)
                        if svc is not None:
                            entry["type"] = svc.check_type
                            entry["target"] = _sanitize_target(svc)
                            entry["max_latency_ms"] = svc.max_latency_ms
                            entry["startup_grace_seconds"] = svc.startup_grace_seconds
                        service_payload[name] = entry
                    payload: dict[str, Any] = {
                        "services": service_payload,
                        "history": owner.history.recent(),
                    }
                    if owner.thresholds is not None:
                        payload["thresholds"] = {
                            "check_interval_seconds": owner.thresholds.check_interval_seconds,
                            "timeout_seconds": owner.thresholds.timeout_seconds,
                            "max_consecutive_failures": owner.thresholds.max_consecutive_failures,
                        }
                    body = json.dumps(payload, sort_keys=True).encode("utf-8")
                    if path == "/":
                        body = render_status_dashboard_html()
                        content_type = "text/html; charset=utf-8"
                    else:
                        content_type = "application/json"
                    self.send_response(200)
                    self.send_header("Content-Type", content_type)
                    self.send_header("Content-Length", str(len(body)))
                    self.end_headers()
                    self.wfile.write(body)
                    return
                self.send_error(404)

        server = ThreadingHTTPServer(("0.0.0.0", self.port), Handler)
        self._server = server

        def serve() -> None:
            server.serve_forever(poll_interval=0.5)

        self._thread = threading.Thread(target=serve, name="dedicated-http", daemon=True)
        self._thread.start()

    def stop(self, timeout_seconds: float = 5.0) -> None:
        server = self._server
        self._server = None
        if server is not None:
            server.shutdown()
            server.server_close()
        thread = self._thread
        self._thread = None
        if thread is not None and thread.is_alive():
            thread.join(timeout=timeout_seconds)


def run_monitor() -> None:
    services_path = Path(os.getenv("SERVICES_CONFIG", "/app/config/services.json"))
    thresholds_path = Path(os.getenv("THRESHOLDS_CONFIG", "/app/config/thresholds.json"))
    log_path = Path(os.getenv("LOG_FILE", "/var/log/server-health-check/monitor.jsonl"))
    heartbeat_path = Path(os.getenv("HEARTBEAT_FILE", "/tmp/monitor-heartbeat"))
    metrics_port = int(os.getenv("METRICS_PORT", "9090"))
    status_port = int(os.getenv("STATUS_PORT", "8088"))
    if not 1 <= metrics_port <= 65535 or not 1 <= status_port <= 65535:
        raise ValueError("METRICS_PORT and STATUS_PORT must be between 1 and 65535")
    if metrics_port == status_port:
        raise ValueError("METRICS_PORT and STATUS_PORT must be different")
    database_path = Path(os.getenv("DATABASE_PATH", "/tmp/server-health-history.sqlite3"))
    retention_days = int(os.getenv("HISTORY_RETENTION_DAYS", "30"))
    if not 1 <= retention_days <= 3650:
        raise ValueError("HISTORY_RETENTION_DAYS must be between 1 and 3650")
    cooldown = float(os.getenv("ALERT_COOLDOWN_SECONDS", "300"))
    if not math.isfinite(cooldown) or cooldown < 0:
        raise ValueError("ALERT_COOLDOWN_SECONDS must be finite and non-negative")
    services, thresholds = load_configuration(
        services_path,
        thresholds_path,
        services_json=os.getenv("SERVICES_JSON", ""),
        thresholds_json=os.getenv("THRESHOLDS_JSON", ""),
    )
    logger = JsonlLogger(log_path)
    states = {service.name: ServiceState() for service in services}
    metrics = Metrics()
    status_auth_user = os.getenv("STATUS_AUTH_USER", "").strip()
    status_auth_password = os.getenv("STATUS_AUTH_PASSWORD", "").strip()
    history = create_history_store(
        database_url=resolve_database_url(),
        database_path=database_path,
        retention_days=retention_days,
        status_auth_user=status_auth_user,
        status_auth_password=status_auth_password,
    )
    alerts = AlertManager(os.getenv("ALERT_WEBHOOK_URL", "").strip(), cooldown)
    metrics_server = DedicatedServer(
        metrics_port,
        metrics=metrics,
        basic_auth_user=os.getenv("METRICS_AUTH_USER", "").strip(),
        basic_auth_password=os.getenv("METRICS_AUTH_PASSWORD", "").strip(),
    )
    status_server = DedicatedServer(
        status_port,
        states=states,
        history=history,
        basic_auth_user=status_auth_user,
        basic_auth_password=status_auth_password,
        services=services,
        thresholds=thresholds,
    )
    metrics_server.start()
    status_server.start()
    shutdown = ShutdownController()

    signal.signal(signal.SIGTERM, shutdown.request_stop)
    signal.signal(signal.SIGINT, shutdown.request_stop)
    logger.write({
        "timestamp": utc_now(),
        "event": "monitor_started",
        "services": [service.name for service in services],
        "check_interval_seconds": thresholds.check_interval_seconds,
    })

    try:
        with (
            ThreadPoolExecutor(
                max_workers=len(services),
                thread_name_prefix="health-check",
            ) as executor,
            ThreadPoolExecutor(
                max_workers=2,
                thread_name_prefix="alert-dispatch",
            ) as alert_executor,
        ):
            while not shutdown.stopping:
                cycle_started = time.monotonic()
                futures = {
                    service.name: executor.submit(
                        check_service,
                        service,
                        thresholds.timeout_seconds,
                    )
                    for service in services
                }
                for service in services:
                    result = futures[service.name].result()
                    if shutdown.stopping:
                        continue
                    new_state, transition = evaluate_result(
                        states[service.name],
                        result,
                        service,
                        thresholds,
                    )
                    states[service.name] = new_state
                    metrics.record_check(
                        service.name,
                        new_state.status,
                        new_state.consecutive_failures,
                        result.latency_ms,
                    )
                    history.record_check(
                        service.name,
                        new_state.status,
                        result.latency_ms,
                        new_state.consecutive_failures,
                        result.detail,
                    )
                    logger.write({
                        "timestamp": utc_now(),
                        "event": "service_check",
                        "service": service.name,
                        "status": new_state.status,
                        "latency_ms": result.latency_ms,
                        "consecutive_failures": new_state.consecutive_failures,
                        "startup_grace_seconds": service.startup_grace_seconds,
                        "ever_healthy": new_state.ever_healthy,
                        "detail": result.detail,
                    })
                    if transition:
                        metrics.record_transition(service.name, transition)
                        history.record_transition(
                            service.name,
                            transition,
                            new_state.status,
                            result.detail,
                        )
                        if transition in {"unhealthy", "ready", "recovered"} and alerts.webhook_url:
                            dispatch_alert(
                                alert_executor,
                                alerts,
                                metrics,
                                service.name,
                                transition,
                                new_state.status,
                                result.detail,
                            )
                        logger.write({
                            "timestamp": utc_now(),
                            "event": transition,
                            "service": service.name,
                            "status": new_state.status,
                            "consecutive_failures": new_state.consecutive_failures,
                            "detail": result.detail,
                        })
                if not shutdown.stopping:
                    metrics.record_cycle()
                    update_heartbeat(heartbeat_path)
                elapsed = time.monotonic() - cycle_started
                sleep_seconds = max(0.0, thresholds.check_interval_seconds - elapsed)
                if sleep_seconds > 0 and not shutdown.stopping:
                    shutdown.wait(sleep_seconds)
    finally:
        metrics_server.stop()
        status_server.stop()
        history.close()
        logger.write({
            "timestamp": utc_now(),
            "event": "monitor_stopped",
            "signal": shutdown.signal_number,
        })
        logger.close()


if __name__ == "__main__":
    run_monitor()
