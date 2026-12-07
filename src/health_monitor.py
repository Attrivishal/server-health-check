
#!/usr/bin/env python3
"""Monitor HTTP and TCP services configured for the Compose network."""

from __future__ import annotations

import json
import math
import os
import signal
import socket
import time
from concurrent.futures import ThreadPoolExecutor
from dataclasses import dataclass
from datetime import datetime, timezone
from pathlib import Path
from typing import Any
from urllib.error import HTTPError, URLError
from urllib.request import Request, urlopen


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
            raise ValueError(f"Service entry {index} must be an object")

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

        if check_type == "http":
            url = raw.get("url")
            expected_status = raw.get("expected_status", 200)

            if (
                not isinstance(url, str)
                or not url.startswith(("http://", "https://"))
            ):
                raise ValueError(
                    f"HTTP service '{name}' needs an "
                    "http:// or https:// URL"
                )

            if (
                isinstance(expected_status, bool)
                or not isinstance(expected_status, int)
                or not 100 <= expected_status <= 599
            ):
                raise ValueError(
                    f"HTTP service '{name}' expected_status "
                    "must be between 100 and 599"
                )

            services.append(
                Service(
                    **common_values,
                    url=url,
                    expected_status=expected_status,
                )
            )

        else:
            host = raw.get("host")
            port = raw.get("port")

            if not isinstance(host, str) or not host.strip():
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
            "timeout_seconds must be a finite number greater than zero"
        )

    if (
        isinstance(failures, bool)
        or not isinstance(failures, int)
        or failures < 1
    ):
        raise ValueError(
            "max_consecutive_failures must be an integer of at least 1"
        )

    return services, Thresholds(
        check_interval_seconds=interval,
        timeout_seconds=float(timeout),
        max_consecutive_failures=failures,
    )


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
                with urlopen(request, timeout=timeout_seconds) as response:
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


def evaluate_result(
    previous: ServiceState,
    result: CheckResult,
    service: Service,
    thresholds: Thresholds,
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

    transition = None

    if status == "starting" and prior_status != "starting":
        transition = "starting"

    elif status == "unhealthy" and prior_status != "unhealthy":
        transition = "unhealthy"

    elif (
        status == "healthy"
        and prior_status in {"suspect", "unhealthy", "degraded"}
    ):
        transition = "recovered"

    elif status == "degraded" and prior_status != "degraded":
        transition = "degraded"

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
    return datetime.now(timezone.utc).isoformat(timespec="seconds")


def run_monitor() -> None:
    services_path = Path(
        os.getenv("SERVICES_CONFIG", "/app/config/services.json")
    )

    thresholds_path = Path(
        os.getenv("THRESHOLDS_CONFIG", "/app/config/thresholds.json")
    )

    log_path = Path(
        os.getenv(
            "LOG_FILE",
            "/var/log/server-health-check/monitor.jsonl",
        )
    )

    heartbeat_path = Path(
        os.getenv("HEARTBEAT_FILE", "/tmp/monitor-heartbeat")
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

    finally:
        logger.write(
            {
                "timestamp": utc_now(),
                "event": "monitor_stopped",
            }
        )

        logger.close()


if __name__ == "__main__":
    run_monitor()
