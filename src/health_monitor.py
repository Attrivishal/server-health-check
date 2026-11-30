#!/usr/bin/env python3
"""Monitor HTTP and TCP services configured for the Compose network."""

from __future__ import annotations

import json
import math
import os
import signal
import socket
import time

from dataclasses import dataclass
from datetime import datetime, timezone
from pathlib import Path
from typing import Any

from urllib.error import HTTPError, URLError
from urllib.request import Request, urlopen


# ---------------------------------------------------------------------------
# Data models
# ---------------------------------------------------------------------------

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


# ---------------------------------------------------------------------------
# Configuration loading and validation
# ---------------------------------------------------------------------------

def _read_json(path: Path) -> dict[str, Any]:
    try:
        value = json.loads(path.read_text(encoding="utf-8"))

    except FileNotFoundError as exc:
        raise ValueError(
            f"Configuration file not found: {path}"
        ) from exc

    except json.JSONDecodeError as exc:
        raise ValueError(
            f"Invalid JSON in {path}: {exc.msg}"
        ) from exc

    if not isinstance(value, dict):
        raise ValueError(
            f"Configuration root must be a JSON object: {path}"
        )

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
        raise ValueError(
            f"Service '{service_name}' {field_name} must be a valid number"
        )

    if allow_zero:
        if value < 0:
            raise ValueError(
                f"Service '{service_name}' {field_name} cannot be negative"
            )
    elif value <= 0:
        raise ValueError(
            f"Service '{service_name}' {field_name} must be greater than zero"
        )

    return float(value)


def load_configuration(
    services_path: Path,
    thresholds_path: Path,
) -> tuple[list[Service], Thresholds]:

    service_data = _read_json(services_path)
    threshold_data = _read_json(thresholds_path)

    raw_services = service_data.get("services")

    if not isinstance(raw_services, list) or not raw_services:
        raise ValueError(
            "services.json must contain a non-empty 'services' array"
        )

    services: list[Service] = []
    names: set[str] = set()

    for index, raw in enumerate(raw_services, start=1):

        if not isinstance(raw, dict):
            raise ValueError(
                f"Service entry {index} must be an object"
            )

        name = raw.get("name")
        check_type = raw.get("type")

        if not isinstance(name, str) or not name.strip():
            raise ValueError(
                f"Service entry {index} needs a non-empty name"
            )

        if name in names:
            raise ValueError(f"Duplicate service name: {name}")

        names.add(name)

        if check_type not in {"http", "tcp"}:
            raise ValueError(
                f"Service '{name}' has unsupported type; "
                "use 'http' or 'tcp'"
            )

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

            if not isinstance(url, str) or not url.startswith(
                ("http://", "https://")
            ):
                raise ValueError(
                    f"HTTP service '{name}' needs an "
                    "http:// or https:// URL"
                )

            if (
                not isinstance(expected_status, int)
                or isinstance(expected_status, bool)
                or not 100 <= expected_status <= 599
            ):
                raise ValueError(
                    f"HTTP service '{name}' expected_status "
                    "must be between 100 and 599"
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
                raise ValueError(
                    f"TCP service '{name}' needs a host"
                )

            if (
                not isinstance(port, int)
                or isinstance(port, bool)
                or not 1 <= port <= 65535
            ):
                raise ValueError(
                    f"TCP service '{name}' port must be "
                    "between 1 and 65535"
                )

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

    interval = threshold_data.get(
        "check_interval_seconds", 10
    )

    timeout = threshold_data.get(
        "timeout_seconds", 2
    )

    failures = threshold_data.get(
        "max_consecutive_failures", 2
    )

    if (
        not isinstance(interval, int)
        or isinstance(interval, bool)
        or interval < 1
    ):
        raise ValueError(
            "check_interval_seconds must be an integer of at least 1"
        )

    if (
        isinstance(timeout, bool)
        or not isinstance(timeout, (int, float))
        or not math.isfinite(timeout)
        or timeout <= 0
    ):
        raise ValueError(
            "timeout_seconds must be a positive number"
        )

    if (
        not isinstance(failures, int)
        or isinstance(failures, bool)
        or failures < 1
    ):
        raise ValueError(
            "max_consecutive_failures must be an integer of at least 1"
        )

    thresholds = Thresholds(
        check_interval_seconds=interval,
        timeout_seconds=float(timeout),
        max_consecutive_failures=failures,
    )

    return services, thresholds


# ---------------------------------------------------------------------------
# HTTP and TCP health checks
# ---------------------------------------------------------------------------

def check_service(
    service: Service,
    timeout_seconds: float,
) -> CheckResult:

    started = time.monotonic()

    try:

        if service.check_type == "http":

            request = Request(
                service.url or "",
                headers={
                    "User-Agent": "server-health-check/1.0"
                },
            )

            try:
                with urlopen(
                    request,
                    timeout=timeout_seconds,
                ) as response:

                    actual_status = response.status

            except HTTPError as exc:
                actual_status = exc.code

            ok = actual_status == service.expected_status

            detail = (
                f"HTTP {actual_status}; "
                f"expected {service.expected_status}"
            )

        else:

            with socket.create_connection(
                (service.host or "", service.port or 0),
                timeout=timeout_seconds,
            ):
                pass

            ok = True

            detail = (
                f"TCP connection established to "
                f"{service.host}:{service.port}"
            )

    except (OSError, URLError, TimeoutError) as exc:

        ok = False
        detail = f"{type(exc).__name__}: {exc}"

    latency_ms = (
        time.monotonic() - started
    ) * 1000

    if ok and latency_ms > service.max_latency_ms:

        detail += (
            f"; latency exceeded "
            f"{service.max_latency_ms:g} ms target"
        )

    return CheckResult(
        ok=ok,
        latency_ms=round(latency_ms, 2),
        detail=detail,
    )


# ---------------------------------------------------------------------------
# Service state evaluation
# ---------------------------------------------------------------------------

def evaluate_result(
    previous: ServiceState,
    result: CheckResult,
    service: Service,
    thresholds: Thresholds,
    now_monotonic: float | None = None,
) -> tuple[ServiceState, str | None]:
    """
    Evaluate a health check and return the new service state
    and an optional state-transition event.

    Startup grace applies only before the first successful
    health check. It is never re-enabled after recovery.
    """

    now = (
        time.monotonic()
        if now_monotonic is None
        else now_monotonic
    )

    prior_status = previous.status

    first_check_at = (
        previous.first_check_at
        if previous.first_check_at is not None
        else now
    )

    startup_elapsed = max(
        0.0,
        now - first_check_at,
    )

    # Suppress failures during initial startup grace.
    if (
        not result.ok
        and not previous.ever_healthy
        and startup_elapsed < service.startup_grace_seconds
    ):

        state = ServiceState(
            status="starting",
            consecutive_failures=0,
            first_check_at=first_check_at,
            ever_healthy=False,
        )

        transition = (
            "starting"
            if prior_status != "starting"
            else None
        )

        return state, transition

    # Process a failed health check.
    if not result.ok:

        failures = previous.consecutive_failures + 1

        status = (
            "unhealthy"
            if failures >= thresholds.max_consecutive_failures
            else "suspect"
        )

        state = ServiceState(
            status=status,
            consecutive_failures=failures,
            first_check_at=first_check_at,
            ever_healthy=previous.ever_healthy,
        )

    # Process a successful health check.
    else:

        failures = 0

        status = (
            "degraded"
            if result.latency_ms > service.max_latency_ms
            else "healthy"
        )

        state = ServiceState(
            status=status,
            consecutive_failures=0,
            first_check_at=first_check_at,
            ever_healthy=True,
        )

    # Determine the state-transition event.
    transition = None

    if status == "unhealthy" and prior_status != "unhealthy":

        transition = "unhealthy"

    elif status == "healthy" and not previous.ever_healthy:

        transition = "ready"

    elif (
        status == "healthy"
        and prior_status in {"suspect", "unhealthy", "degraded"}
    ):

        transition = "recovered"

    elif status == "degraded" and prior_status != "degraded":

        transition = "degraded"

    # Return both values expected by the monitor and tests.
    return state, transition


# ---------------------------------------------------------------------------
# JSON Lines logging
# ---------------------------------------------------------------------------

class JsonlLogger:

    def __init__(self, log_path: Path) -> None:

        log_path.parent.mkdir(
            parents=True,
            exist_ok=True,
        )

        self._handle = log_path.open(
            "a",
            encoding="utf-8",
        )

    def write(self, record: dict[str, Any]) -> None:

        line = json.dumps(
            record,
            sort_keys=True,
        )

        print(line, flush=True)

        self._handle.write(line + "\n")
        self._handle.flush()

    def close(self) -> None:

        self._handle.close()


# ---------------------------------------------------------------------------
# Time utilities
# ---------------------------------------------------------------------------

def utc_now() -> str:

    return datetime.now(
        timezone.utc
    ).isoformat(timespec="seconds")


# ---------------------------------------------------------------------------
# Main monitoring loop
# ---------------------------------------------------------------------------

def run_monitor() -> None:

    services_path = Path(
        os.getenv(
            "SERVICES_CONFIG",
            "/app/config/services.json",
        )
    )

    thresholds_path = Path(
        os.getenv(
            "THRESHOLDS_CONFIG",
            "/app/config/thresholds.json",
        )
    )

    log_path = Path(
        os.getenv(
            "LOG_FILE",
            "/var/log/server-health-check/monitor.jsonl",
        )
    )

    heartbeat_path = Path(
        os.getenv(
            "HEARTBEAT_FILE",
            "/tmp/monitor-heartbeat",
        )
    )

    services, thresholds = load_configuration(
        services_path,
        thresholds_path,
    )

    logger = JsonlLogger(log_path)

    states = {
        service.name: ServiceState()
        for service in services
    }

    stopping = False

    def request_stop(
        _signum: int,
        _frame: Any,
    ) -> None:

        nonlocal stopping
        stopping = True

    signal.signal(
        signal.SIGTERM,
        request_stop,
    )

    signal.signal(
        signal.SIGINT,
        request_stop,
    )

    logger.write({
        "timestamp": utc_now(),
        "event": "monitor_started",
        "services": [
            service.name
            for service in services
        ],
    })

    try:

        while not stopping:

            cycle_started = time.monotonic()

            for service in services:

                if stopping:
                    break

                result = check_service(
                    service,
                    thresholds.timeout_seconds,
                )

                previous_state = states[service.name]

                new_state, transition = evaluate_result(
                    previous_state,
                    result,
                    service,
                    thresholds,
                )

                states[service.name] = new_state

                logger.write({
                    "timestamp": utc_now(),
                    "event": "service_check",
                    "service": service.name,
                    "status": new_state.status,
                    "latency_ms": result.latency_ms,
                    "consecutive_failures": (
                        new_state.consecutive_failures
                    ),
                    "startup_grace_seconds": (
                        service.startup_grace_seconds
                    ),
                    "ever_healthy": new_state.ever_healthy,
                    "detail": result.detail,
                })

                if transition:

                    logger.write({
                        "timestamp": utc_now(),
                        "event": transition,
                        "service": service.name,
                        "status": new_state.status,
                        "detail": result.detail,
                    })

            # Update monitor heartbeat after every cycle.
            heartbeat_path.parent.mkdir(
                parents=True,
                exist_ok=True,
            )

            heartbeat_path.touch()

            elapsed = (
                time.monotonic() - cycle_started
            )

            sleep_duration = max(
                0.0,
                thresholds.check_interval_seconds - elapsed,
            )

            if sleep_duration > 0:
                time.sleep(sleep_duration)

    finally:

        logger.write({
            "timestamp": utc_now(),
            "event": "monitor_stopped",
        })

        logger.close()


if __name__ == "__main__":
    run_monitor()