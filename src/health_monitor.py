
#!/usr/bin/env python3
"""Monitor HTTP and TCP services configured for the Compose network."""

from __future__ import annotations

import json
import math
import os
import signal
import socket
import time
<<<<<<< HEAD
from concurrent.futures import ThreadPoolExecutor
=======

>>>>>>> 593572b14f8ffd3a234f852fb9b4718bb9dbea16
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
<<<<<<< HEAD
    first_failure_at: float | None = None
=======
>>>>>>> 593572b14f8ffd3a234f852fb9b4718bb9dbea16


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
<<<<<<< HEAD
        raise ValueError(f"Invalid JSON in {path}: {exc.msg}") from exc

    if not isinstance(value, dict):
        raise ValueError(f"Configuration root must be a JSON object: {path}")
=======
        raise ValueError(
            f"Invalid JSON in {path}: {exc.msg}"
        ) from exc

    if not isinstance(value, dict):
        raise ValueError(
            f"Configuration root must be a JSON object: {path}"
        )
>>>>>>> 593572b14f8ffd3a234f852fb9b4718bb9dbea16

    return value


<<<<<<< HEAD
=======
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


>>>>>>> 593572b14f8ffd3a234f852fb9b4718bb9dbea16
def load_configuration(
    services_path: Path,
    thresholds_path: Path,
) -> tuple[list[Service], Thresholds]:
<<<<<<< HEAD
=======

>>>>>>> 593572b14f8ffd3a234f852fb9b4718bb9dbea16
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
<<<<<<< HEAD
            raise ValueError(f"Service entry {index} must be an object")
=======
            raise ValueError(
                f"Service entry {index} must be an object"
            )
>>>>>>> 593572b14f8ffd3a234f852fb9b4718bb9dbea16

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

<<<<<<< HEAD
        max_latency = raw.get("max_latency_ms", 1000)

        if (
            isinstance(max_latency, bool)
            or not isinstance(max_latency, (int, float))
            or not math.isfinite(max_latency)
            or max_latency <= 0
        ):
            raise ValueError(
                f"Service '{name}' max_latency_ms must be "
                "a finite number greater than zero"
            )

        startup_grace = raw.get("startup_grace_seconds", 0)

        if (
            isinstance(startup_grace, bool)
            or not isinstance(startup_grace, (int, float))
            or not math.isfinite(startup_grace)
            or startup_grace < 0
        ):
            raise ValueError(
                f"Service '{name}' startup_grace_seconds must be "
                "a finite, non-negative number"
            )

        common_values = {
            "name": name,
            "check_type": check_type,
            "max_latency_ms": float(max_latency),
            "startup_grace_seconds": float(startup_grace),
        }
=======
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
>>>>>>> 593572b14f8ffd3a234f852fb9b4718bb9dbea16

        if check_type == "http":

            url = raw.get("url")
            expected_status = raw.get("expected_status", 200)

<<<<<<< HEAD
            if (
                not isinstance(url, str)
                or not url.startswith(("http://", "https://"))
=======
            if not isinstance(url, str) or not url.startswith(
                ("http://", "https://")
>>>>>>> 593572b14f8ffd3a234f852fb9b4718bb9dbea16
            ):
                raise ValueError(
                    f"HTTP service '{name}' needs an "
                    "http:// or https:// URL"
                )

            if (
<<<<<<< HEAD
                isinstance(expected_status, bool)
                or not isinstance(expected_status, int)
=======
                not isinstance(expected_status, int)
                or isinstance(expected_status, bool)
>>>>>>> 593572b14f8ffd3a234f852fb9b4718bb9dbea16
                or not 100 <= expected_status <= 599
            ):
                raise ValueError(
                    f"HTTP service '{name}' expected_status "
                    "must be between 100 and 599"
                )

            services.append(
                Service(
<<<<<<< HEAD
                    **common_values,
                    url=url,
                    expected_status=expected_status,
=======
                    name=name,
                    check_type=check_type,
                    max_latency_ms=max_latency,
                    url=url,
                    expected_status=expected_status,
                    startup_grace_seconds=startup_grace,
>>>>>>> 593572b14f8ffd3a234f852fb9b4718bb9dbea16
                )
            )

        else:
<<<<<<< HEAD
=======

>>>>>>> 593572b14f8ffd3a234f852fb9b4718bb9dbea16
            host = raw.get("host")
            port = raw.get("port")

            if not isinstance(host, str) or not host.strip():
<<<<<<< HEAD
                raise ValueError(f"TCP service '{name}' needs a host")

            if (
                isinstance(port, bool)
                or not isinstance(port, int)
                or not 1 <= port <= 65535
            ):
                raise ValueError(
                    f"TCP service '{name}' port must be "
                    "between 1 and 65535"
                )

            services.append(
                Service(
                    **common_values,
                    host=host,
                    port=port,
                )
            )

    interval = threshold_data.get("check_interval_seconds", 10)
    timeout = threshold_data.get("timeout_seconds", 2)
    failures = threshold_data.get("max_consecutive_failures", 2)

    if (
        isinstance(interval, bool)
        or not isinstance(interval, int)
=======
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
>>>>>>> 593572b14f8ffd3a234f852fb9b4718bb9dbea16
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
<<<<<<< HEAD
            "timeout_seconds must be a finite number greater than zero"
        )

    if (
        isinstance(failures, bool)
        or not isinstance(failures, int)
=======
            "timeout_seconds must be a positive number"
        )

    if (
        not isinstance(failures, int)
        or isinstance(failures, bool)
>>>>>>> 593572b14f8ffd3a234f852fb9b4718bb9dbea16
        or failures < 1
    ):
        raise ValueError(
            "max_consecutive_failures must be an integer of at least 1"
        )

<<<<<<< HEAD
    return services, Thresholds(
=======
    thresholds = Thresholds(
>>>>>>> 593572b14f8ffd3a234f852fb9b4718bb9dbea16
        check_interval_seconds=interval,
        timeout_seconds=float(timeout),
        max_consecutive_failures=failures,
    )
<<<<<<< HEAD


=======

    return services, thresholds


# ---------------------------------------------------------------------------
# HTTP and TCP health checks
# ---------------------------------------------------------------------------

>>>>>>> 593572b14f8ffd3a234f852fb9b4718bb9dbea16
def check_service(
    service: Service,
    timeout_seconds: float,
) -> CheckResult:
<<<<<<< HEAD
=======

>>>>>>> 593572b14f8ffd3a234f852fb9b4718bb9dbea16
    started = time.monotonic()

    try:

        if service.check_type == "http":
<<<<<<< HEAD
=======

>>>>>>> 593572b14f8ffd3a234f852fb9b4718bb9dbea16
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
<<<<<<< HEAD
=======

>>>>>>> 593572b14f8ffd3a234f852fb9b4718bb9dbea16
            with socket.create_connection(
                (service.host or "", service.port or 0),
                timeout=timeout_seconds,
            ):
                pass

            ok = True
<<<<<<< HEAD
=======

>>>>>>> 593572b14f8ffd3a234f852fb9b4718bb9dbea16
            detail = (
                f"TCP connection established to "
                f"{service.host}:{service.port}"
            )

    except (OSError, URLError, TimeoutError) as exc:

        ok = False
        detail = f"{type(exc).__name__}: {exc}"

<<<<<<< HEAD
    latency_ms = (time.monotonic() - started) * 1000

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
=======
    latency_ms = (
        time.monotonic() - started
    ) * 1000
>>>>>>> 593572b14f8ffd3a234f852fb9b4718bb9dbea16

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
<<<<<<< HEAD
    *,
    now: float | None = None,
) -> tuple[ServiceState, str | None]:
    """Evaluate a probe and return the new state and transition event."""

    evaluated_at = time.monotonic() if now is None else now

    prior_status = previous.status

    first_check_at = previous.first_check_at
    if first_check_at is None:
        first_check_at = evaluated_at

    ever_healthy = previous.ever_healthy
    first_failure_at = previous.first_failure_at

    if result.ok:
        consecutive_failures = 0
        first_failure_at = None
        ever_healthy = True

        status = (
            "degraded"
            if result.latency_ms > service.max_latency_ms
            else "healthy"
        )

    else:
        if first_failure_at is None:
            first_failure_at = evaluated_at

        startup_elapsed = max(
            0.0,
            evaluated_at - first_check_at,
        )

        in_startup_grace = (
            not ever_healthy
            and startup_elapsed < service.startup_grace_seconds
        )

        if in_startup_grace:
            # Ignore temporary failures while the service is starting.
            # These probes do not count toward the failure threshold.
            consecutive_failures = 0
            status = "starting"

        else:
            consecutive_failures = (
                previous.consecutive_failures + 1
            )

            status = (
                "unhealthy"
                if consecutive_failures
                >= thresholds.max_consecutive_failures
                else "suspect"
            )

    state = ServiceState(
        status=status,
        consecutive_failures=consecutive_failures,
        first_check_at=first_check_at,
        ever_healthy=ever_healthy,
        first_failure_at=first_failure_at,
    )
=======
    now_monotonic: float | None = None,
) -> tuple[ServiceState, str | None]:
    """
    Evaluate a health check and return the new service state
    and an optional state-transition event.
>>>>>>> 593572b14f8ffd3a234f852fb9b4718bb9dbea16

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

<<<<<<< HEAD
    if status == "starting" and prior_status != "starting":
        transition = "starting"

    elif status == "unhealthy" and prior_status != "unhealthy":
        transition = "unhealthy"

=======
    if status == "unhealthy" and prior_status != "unhealthy":

        transition = "unhealthy"

    elif status == "healthy" and not previous.ever_healthy:

        transition = "ready"

>>>>>>> 593572b14f8ffd3a234f852fb9b4718bb9dbea16
    elif (
        status == "healthy"
        and prior_status in {"suspect", "unhealthy", "degraded"}
    ):
<<<<<<< HEAD
=======

>>>>>>> 593572b14f8ffd3a234f852fb9b4718bb9dbea16
        transition = "recovered"

    elif status == "degraded" and prior_status != "degraded":

        transition = "degraded"

<<<<<<< HEAD
=======
    # Return both values expected by the monitor and tests.
>>>>>>> 593572b14f8ffd3a234f852fb9b4718bb9dbea16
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
<<<<<<< HEAD
        line = json.dumps(record, sort_keys=True)
=======

        line = json.dumps(
            record,
            sort_keys=True,
        )
>>>>>>> 593572b14f8ffd3a234f852fb9b4718bb9dbea16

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
<<<<<<< HEAD
    services_path = Path(
        os.getenv("SERVICES_CONFIG", "/app/config/services.json")
    )

    thresholds_path = Path(
        os.getenv("THRESHOLDS_CONFIG", "/app/config/thresholds.json")
=======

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
>>>>>>> 593572b14f8ffd3a234f852fb9b4718bb9dbea16
    )

    log_path = Path(
        os.getenv(
            "LOG_FILE",
            "/var/log/server-health-check/monitor.jsonl",
        )
    )

    heartbeat_path = Path(
<<<<<<< HEAD
        os.getenv("HEARTBEAT_FILE", "/tmp/monitor-heartbeat")
=======
        os.getenv(
            "HEARTBEAT_FILE",
            "/tmp/monitor-heartbeat",
        )
>>>>>>> 593572b14f8ffd3a234f852fb9b4718bb9dbea16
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
<<<<<<< HEAD
        nonlocal stopping
        stopping = True

    signal.signal(signal.SIGTERM, request_stop)
    signal.signal(signal.SIGINT, request_stop)

    monitor_started_at = time.monotonic()

    logger.write(
        {
            "timestamp": utc_now(),
            "event": "monitor_started",
            "services": [service.name for service in services],
            "check_interval_seconds": (
                thresholds.check_interval_seconds
            ),
            "timeout_seconds": thresholds.timeout_seconds,
            "startup_grace_seconds": {
                service.name: service.startup_grace_seconds
                for service in services
            },
        }
    )

    try:
        # Running service probes concurrently ensures that all initial
        # checks begin promptly instead of waiting for earlier probes
        # to finish one by one.
        with ThreadPoolExecutor(
            max_workers=len(services),
            thread_name_prefix="health-check",
        ) as executor:

            while not stopping:
                cycle_started = time.monotonic()

                futures = {}
                probe_times = {}

                # Dispatch all probes immediately at the beginning
                # of each monitoring cycle.
                for service in services:
                    probe_started_at = time.monotonic()
                    probe_started_utc = utc_now()

                    probe_times[service.name] = {
                        "monotonic": probe_started_at,
                        "utc": probe_started_utc,
                    }

                    futures[service.name] = executor.submit(
                        check_service,
                        service,
                        thresholds.timeout_seconds,
                    )

                # Collect results and update each service state.
                for service in services:
                    if stopping:
                        break

                    result = futures[service.name].result()

                    probe_started_at = probe_times[
                        service.name
                    ]["monotonic"]

                    probe_started_utc = probe_times[
                        service.name
                    ]["utc"]

                    new_state, transition = evaluate_result(
                        states[service.name],
                        result,
                        service,
                        thresholds,
                        now=probe_started_at,
                    )

                    states[service.name] = new_state

                    startup_elapsed = max(
                        0.0,
                        probe_started_at
                        - new_state.first_check_at,
                    )

                    failure_elapsed = None

                    if new_state.first_failure_at is not None:
                        failure_elapsed = round(
                            max(
                                0.0,
                                probe_started_at
                                - new_state.first_failure_at,
                            ),
                            2,
                        )

                    record = {
=======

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
>>>>>>> 593572b14f8ffd3a234f852fb9b4718bb9dbea16
                        "timestamp": utc_now(),
                        "check_started_at": probe_started_utc,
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
                        "startup_elapsed_seconds": round(
                            startup_elapsed,
                            2,
                        ),
                        "ever_healthy": new_state.ever_healthy,
                        "failure_elapsed_seconds": failure_elapsed,
                        "seconds_since_monitor_start": round(
                            max(
                                0.0,
                                probe_started_at
                                - monitor_started_at,
                            ),
                            2,
                        ),
                        "detail": result.detail,
                    }

                    logger.write(record)

                    if transition:
                        logger.write(
                            {
                                "timestamp": utc_now(),
                                "event": transition,
                                "service": service.name,
                                "status": new_state.status,
                                "consecutive_failures": (
                                    new_state.consecutive_failures
                                ),
                                "failure_elapsed_seconds": (
                                    failure_elapsed
                                ),
                                "detail": result.detail,
                            }
                        )

                heartbeat_path.parent.mkdir(
                    parents=True,
                    exist_ok=True,
                )

                heartbeat_path.touch()

                elapsed = time.monotonic() - cycle_started

                sleep_seconds = max(
                    0.0,
                    thresholds.check_interval_seconds - elapsed,
                )

                if sleep_seconds > 0 and not stopping:
                    time.sleep(sleep_seconds)

<<<<<<< HEAD
    finally:
        logger.write(
            {
                "timestamp": utc_now(),
                "event": "monitor_stopped",
            }
        )
=======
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
>>>>>>> 593572b14f8ffd3a234f852fb9b4718bb9dbea16

        logger.close()


if __name__ == "__main__":
    run_monitor()