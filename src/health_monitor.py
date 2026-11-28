#!/usr/bin/env python3
"""Monitor HTTP and TCP services configured for the Compose network."""
from __future__ import annotations

import json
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


@dataclass(frozen=True)
class Service:
    name: str
    check_type: str
    max_latency_ms: float
    url: str | None = None
    expected_status: int = 200
    host: str | None = None
    port: int | None = None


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


def load_configuration(services_path: Path, thresholds_path: Path) -> tuple[list[Service], Thresholds]:
    service_data = _read_json(services_path)
    threshold_data = _read_json(thresholds_path)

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
        max_latency = raw.get("max_latency_ms", 1000)
        if not isinstance(max_latency, (int, float)) or max_latency <= 0:
            raise ValueError(f"Service '{name}' max_latency_ms must be greater than zero")

        if check_type == "http":
            url = raw.get("url")
            expected_status = raw.get("expected_status", 200)
            if not isinstance(url, str) or not url.startswith(("http://", "https://")):
                raise ValueError(f"HTTP service '{name}' needs an http:// or https:// URL")
            if not isinstance(expected_status, int) or not 100 <= expected_status <= 599:
                raise ValueError(f"HTTP service '{name}' expected_status must be between 100 and 599")
            services.append(Service(name, check_type, float(max_latency), url=url, expected_status=expected_status))
        else:
            host, port = raw.get("host"), raw.get("port")
            if not isinstance(host, str) or not host.strip():
                raise ValueError(f"TCP service '{name}' needs a host")
            if not isinstance(port, int) or not 1 <= port <= 65535:
                raise ValueError(f"TCP service '{name}' port must be between 1 and 65535")
            services.append(Service(name, check_type, float(max_latency), host=host, port=port))

    interval = threshold_data.get("check_interval_seconds", 10)
    timeout = threshold_data.get("timeout_seconds", 2)
    failures = threshold_data.get("max_consecutive_failures", 2)
    if not isinstance(interval, int) or interval < 1:
        raise ValueError("check_interval_seconds must be an integer of at least 1")
    if not isinstance(timeout, (int, float)) or timeout <= 0:
        raise ValueError("timeout_seconds must be greater than zero")
    if not isinstance(failures, int) or failures < 1:
        raise ValueError("max_consecutive_failures must be an integer of at least 1")

    return services, Thresholds(interval, float(timeout), failures)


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
            with socket.create_connection((service.host or "", service.port or 0), timeout=timeout_seconds):
                pass
            ok = True
            detail = f"TCP connection established to {service.host}:{service.port}"
    except (OSError, URLError, TimeoutError) as exc:
        ok = False
        detail = f"{type(exc).__name__}: {exc}"

    latency_ms = (time.monotonic() - started) * 1000
    if ok and latency_ms > service.max_latency_ms:
        detail += f"; latency exceeded {service.max_latency_ms:g} ms target"
    return CheckResult(ok, round(latency_ms, 2), detail)


def evaluate_result(
    previous: ServiceState,
    result: CheckResult,
    service: Service,
    thresholds: Thresholds,
) -> tuple[ServiceState, str | None]:
    """Return the new state and an optional state-transition event."""
    prior_status = previous.status
    if not result.ok:
        failures = previous.consecutive_failures + 1
        status = "unhealthy" if failures >= thresholds.max_consecutive_failures else "suspect"
        state = ServiceState(status=status, consecutive_failures=failures)
    else:
        failures = 0
        status = "degraded" if result.latency_ms > service.max_latency_ms else "healthy"
        state = ServiceState(status=status, consecutive_failures=failures)

    transition = None
    if status == "unhealthy" and prior_status != "unhealthy":
        transition = "unhealthy"
    elif status == "healthy" and prior_status in {"suspect", "unhealthy", "degraded"}:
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
    services_path = Path(os.getenv("SERVICES_CONFIG", "/app/config/services.json"))
    thresholds_path = Path(os.getenv("THRESHOLDS_CONFIG", "/app/config/thresholds.json"))
    log_path = Path(os.getenv("LOG_FILE", "/var/log/server-health-check/monitor.jsonl"))
    heartbeat_path = Path(os.getenv("HEARTBEAT_FILE", "/tmp/monitor-heartbeat"))
    services, thresholds = load_configuration(services_path, thresholds_path)
    logger = JsonlLogger(log_path)
    states = {service.name: ServiceState() for service in services}
    stopping = False

    def request_stop(_signum: int, _frame: Any) -> None:
        nonlocal stopping
        stopping = True

    signal.signal(signal.SIGTERM, request_stop)
    signal.signal(signal.SIGINT, request_stop)
    logger.write({"timestamp": utc_now(), "event": "monitor_started", "services": [s.name for s in services]})

    try:
        while not stopping:
            cycle_started = time.monotonic()
            for service in services:
                if stopping:
                    break
                result = check_service(service, thresholds.timeout_seconds)
                new_state, transition = evaluate_result(states[service.name], result, service, thresholds)
                states[service.name] = new_state
                record = {
                    "timestamp": utc_now(),
                    "event": "service_check",
                    "service": service.name,
                    "status": new_state.status,
                    "latency_ms": result.latency_ms,
                    "consecutive_failures": new_state.consecutive_failures,
                    "detail": result.detail,
                }
                logger.write(record)
                if transition:
                    logger.write({
                        "timestamp": utc_now(),
                        "event": transition,
                        "service": service.name,
                        "status": new_state.status,
                        "detail": result.detail,
                    })

            heartbeat_path.parent.mkdir(parents=True, exist_ok=True)
            heartbeat_path.touch()
            elapsed = time.monotonic() - cycle_started
            time.sleep(max(0, thresholds.check_interval_seconds - elapsed))
    finally:
        logger.write({"timestamp": utc_now(), "event": "monitor_stopped"})
        logger.close()


if __name__ == "__main__":
    run_monitor()
