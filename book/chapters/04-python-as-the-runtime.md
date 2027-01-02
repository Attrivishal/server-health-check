# Chapter 4: Python as the Runtime

Every running program needs an execution environment—something that reads instructions, manages memory, opens network sockets, and talks to the operating system. Before we study containers or cloud orchestration, we need to understand the runtime sitting inside the container: **Python 3.12**. This chapter explains what a process is, why Python was chosen for **Server Health Check**, why heavy third-party web frameworks were deliberately avoided, and how the monitor boots, parses configuration, runs worker threads, and logs events inside strict CPU and memory limits.

## From Program File to Running Process

On disk, [`src/health_monitor.py`](https://github.com/Attrivishal/server-health-check/blob/main/src/health_monitor.py) is just text. When you run `python /app/src/health_monitor.py` (the `CMD` in [`Dockerfile`](https://github.com/Attrivishal/server-health-check/blob/main/Dockerfile#L28)), the operating system starts a **process**: an isolated running instance with its own memory space, file descriptors, environment variables, and user ID.

Unlike compiled languages such as Go or Rust that turn source code into standalone machine-code binaries ahead of time, Python is an **interpreted language**. The `python` binary reads `.py` modules, compiles them to bytecode in memory, and executes them on the Python virtual machine. Because **Python 3.12** ships with a rich **standard library**—including HTTP clients, HTTP servers, TCP sockets, JSON parsing, SQLite, logging primitives, and thread pools—the monitor can do almost everything without external packages.

## Why Python 3.12, and Why Not FastAPI or Requests?

In [`requirements.txt`](https://github.com/Attrivishal/server-health-check/blob/main/requirements.txt), the monitor pins only two runtime packages: `psycopg[binary]==3.3.11` and `psycopg-pool==3.3.4` (used exclusively for PostgreSQL). Everything else—HTTP probing, TCP probing, the `/api/status` and `/metrics` web servers, SQLite persistence, and JSON serialization—uses Python 3.12's built-in modules:

- **`urllib.request`:** Built-in HTTP client used in `check_service()` to send `GET` requests with a `2`-second timeout and read the HTTP status code, and in `AlertManager.send()` to `POST` webhook JSON payloads.
- **`socket.create_connection`:** Built-in TCP helper used in `check_service()` to perform a TCP handshake against a host and port (such as `redis:6379`) with a strict timeout.
- **`http.server` and `ThreadingHTTPServer`:** Built-in HTTP server classes used by `DedicatedServer` so each incoming browser or Prometheus scrape request is handled in its own thread without blocking the main monitoring loop.

Why avoid popular packages like **Requests** (for HTTP) or **FastAPI + Uvicorn** (for web serving)? Every extra third-party dependency increases container image size, slows down builds, and expands the software supply-chain attack surface—meaning more CVEs to patch when Trivy scans the image. For a single-purpose monitoring agent serving two simple read-only JSON/HTML/text endpoints, Python's standard library is smaller, easier to audit, and plenty fast.

## Modules, Imports, and Graceful Optional Loading

Python organizes code into **modules** (`.py` files). Inside `src/health_monitor.py`, the `import` statements at the top load standard-library modules alongside two careful `try ... except ImportError` blocks:
- `psycopg` and `ConnectionPool` are imported optionally so the monitor can still run locally in SQLite mode (and run unit tests) even when PostgreSQL drivers are not installed.
- `render_status_dashboard_html` is imported from `src.status_ui` (when run as a package) with a fallback to `status_ui` (when `/app/src/health_monitor.py` is run directly inside the container).

## Environment Variables and Configuration Parsing

When the monitor starts, `run_monitor()` reads **environment variables**—key-value settings passed into the process by the OS, Docker Compose, or ECS—using `os.getenv(...)`. These control ports (`METRICS_PORT=9090`, `STATUS_PORT=8088`), file paths (`SERVICES_CONFIG`, `THRESHOLDS_CONFIG`, `LOG_FILE`, `HEARTBEAT_FILE`), retention (`HISTORY_RETENTION_DAYS=30`), database selection (`DATABASE_URL` or `DB_HOST`), and auth (`STATUS_AUTH_*`, `METRICS_AUTH_*`).

Next, `load_configuration()` ([`src/health_monitor.py`](https://github.com/Attrivishal/server-health-check/blob/main/src/health_monitor.py#L462-L566)) reads `services.json` and `thresholds.json` (or `SERVICES_JSON` / `THRESHOLDS_JSON` env overrides) and validates every field strictly:

```python
services, thresholds = load_configuration(
    services_path,
    thresholds_path,
    services_json=os.getenv("SERVICES_JSON", ""),
    thresholds_json=os.getenv("THRESHOLDS_JSON", ""),
)
```

In plain English, this checks that `services` is a non-empty list, service names are unique, types are only `"http"` or `"tcp"`, URLs start with `http://` or `https://`, ports are `1–65535`, and timeouts/intervals are valid positive numbers. If anything is invalid, it raises `ValueError` and stops immediately rather than running with broken settings.

## Complete Startup Lifecycle and Classes in `src/health_monitor.py`

Inside `run_monitor()`, startup proceeds in seven clean steps:
1. Validate ports (`1–65535`, and `METRICS_PORT != STATUS_PORT`), `HISTORY_RETENTION_DAYS` (`1–3650`), and `ALERT_COOLDOWN_SECONDS`.
2. Call `load_configuration()` to produce immutable `Service` and `Thresholds` dataclasses.
3. Create `JsonlLogger(log_path)` to write newline-delimited JSON events (`monitor_started`, `service_check`, transitions, `monitor_stopped`) to both stdout and the log file.
4. Initialize `states` (`dict[str, ServiceState]`) and `Metrics()`.
5. Call `create_history_store()` to open local `HistoryStore` (SQLite) or fail-fast `PostgresHistoryStore` (`psycopg_pool`).
6. Create `AlertManager` and start two `DedicatedServer` instances (`9090` for `/metrics`, `8088` for `/` and `/api/status`).
7. Register `ShutdownController` signal handlers (`SIGTERM`, `SIGINT`), log `monitor_started`, and enter the `while not shutdown.stopping` loop using two `ThreadPoolExecutor` pools:
   - **Probe worker pool (`max_workers=len(services)`):** Runs `check_service()` concurrently across all targets.
   - **Alert worker pool (`max_workers=2`):** Runs `dispatch_alert()` in the background so webhook retries never block probing.

## Threading vs. Sequential Loops vs. `asyncio`

| Approach | How It Handles Network Waits | Trade-Off in This Repository |
|---|---|---|
| **Sequential `for` loop** | Waits for Service A to finish (or time out) before starting Service B. | Simple, but slow: three `2s` timeouts would take `6s` instead of `2s`. |
| **`ThreadPoolExecutor` (Chosen)** | Submits all I/O-bound socket/HTTP checks to worker threads concurrently. | Works naturally with synchronous `urllib.request`, `sqlite3`, and `psycopg_pool`. |
| **`asyncio` event loop** | Runs thousands of coroutines on a single thread. | Scales higher for 10,000+ targets, but requires async HTTP/DB libraries (`aiohttp`, `asyncpg`) instead of stdlib `urllib`/`sqlite3`. |

## Non-Root Execution (`UID 10001`) and Container Resource Limits

Inside [`Dockerfile`](https://github.com/Attrivishal/server-health-check/blob/main/Dockerfile#L23), the process does **not** run as Linux `root`: it runs as `USER 10001:10001`. If an attacker ever exploited a bug in the Python process, they would have unprivileged permissions inside the container instead of root access.

In [`compose.yaml`](https://github.com/Attrivishal/server-health-check/blob/main/compose.yaml#L73-L74), the container is also capped at **`mem_limit: 128m`** and **`cpus: 0.50`**. Because Python's stdlib footprint is small, it runs comfortably within 128 MiB—whereas loading large frameworks or unbounded in-memory caches could trigger an Out-Of-Memory (`OOMKilled`) crash.

## Crash, Hang, and Exception Behavior

In `check_service()`, expected network errors (`OSError`, `URLError`, `TimeoutError`) are caught cleanly and converted into `CheckResult(ok=False, ...)` so one unreachable target never crashes the Python process. However, if an unhandled exception or OOM kill terminates the Python process, Docker's `restart: unless-stopped` restarts it—resetting in-memory `ServiceState` and `Metrics`, while SQLite/PostgreSQL retains historical rows. If the process hangs instead of crashing, `/tmp/monitor-heartbeat` stops updating and Docker's `HEALTHCHECK` marks the container `unhealthy` after `30s`.

## Production Scenario: When a Single Dependency Misconfiguration Hits Startup

Suppose an operator deploys the container to a cloud environment with `DATABASE_URL` set, but forgets to set `STATUS_AUTH_PASSWORD`. During step 5 of `run_monitor()`, `create_history_store()` raises `ValueError("Cloud DATABASE_URL mode requires STATUS_AUTH_USER and STATUS_AUTH_PASSWORD")` before starting the HTTP servers or probe loop. Instead of exposing an unauthenticated dashboard in cloud mode or silently falling back to SQLite, the Python process exits immediately with a clear error message in stdout logs.

---

## 1. Chapter Summary
**Server Health Check** uses **Python 3.12** and its standard library (`urllib.request`, `socket.create_connection`, `http.server.ThreadingHTTPServer`, `ThreadPoolExecutor`, `sqlite3`, `json`) to keep the runtime small, auditable, and free of heavy frameworks like FastAPI or Requests. The process boots through `run_monitor()`, validates configuration strictly, runs concurrent I/O-bound probes and background webhook alerts in separate thread pools, logs structured JSONL events, and executes as non-root `UID 10001` within `128 MiB` memory and `0.50` CPU limits.

## 2. Key Terms
- **Process:** An OS-isolated running instance of a program with its own memory and file descriptors.
- **Standard Library:** Modules built directly into Python (`urllib.request`, `http.server`, `socket`, `sqlite3`).
- **`ThreadingHTTPServer`:** A stdlib HTTP server that spawns a thread per incoming request.
- **`ThreadPoolExecutor`:** A managed pool of worker threads for executing tasks concurrently.
- **I/O-Bound Work:** Tasks that spend most of their time waiting on network or disk responses rather than CPU math.
- **`UID 10001`:** The unprivileged non-root Linux user ID running the monitor inside the container.

## 3. Architecture Decision
**Decision:** Build the monitor using Python 3.12's standard library and `ThreadPoolExecutor` rather than FastAPI, Requests, or `asyncio`.
**Why:** Minimizes third-party dependencies and container CVE exposure while keeping synchronous `sqlite3` and `psycopg_pool` code simple and readable.

## 4. Failure Model
- **Invalid config or missing cloud auth:** `load_configuration()` or `create_history_store()` raises `ValueError` and exits cleanly at startup.
- **Expected network timeout:** Caught inside `check_service()` and converted into a failed `CheckResult`.
- **Unhandled crash or hang:** In-memory state resets on container restart; a hang is detected by stale `/tmp/monitor-heartbeat`.

## 5. Production Exercise
Run the built-in Python compile and unit test suite locally from the repository root:

```bash
python3 -m compileall -q src test_support tests && python3 -m unittest discover -s tests -v
```

Notice `ConfigurationTests` (`4` tests validating `load_configuration`) and `NetworkCheckTests` (`test_http_check_accepts_expected_status`, `test_tcp_check_connects_to_listening_socket`, `test_tcp_check_reports_connection_refused`) passing without needing external FastAPI or Requests packages.

## 6. Interview Explanation
> *"We chose Python 3.12 with standard-library modules (`urllib.request`, `socket.create_connection`, `ThreadingHTTPServer`, `ThreadPoolExecutor`) instead of FastAPI or Requests to minimize dependencies, memory footprint (under 128 MiB), and container CVEs. Probes are I/O-bound, so separate thread pools handle concurrent checks and background webhook retries cleanly, while the container runs as non-root UID 10001."*

## 7. Review Questions
1. Why did this project avoid adding `fastapi` and `requests` to `requirements.txt`?
2. What is the difference between the two `ThreadPoolExecutor` pools inside `run_monitor()`?
3. What happens if `load_configuration()` receives a negative `max_latency_ms` or an invalid URL?

## 8. Next Chapter Link
Next: **Chapter 5: HTTP Monitoring** (`05-http-monitoring.md`), where we examine DNS resolution, TCP/TLS handshakes, HTTP request construction, timeouts, status codes, and why `HTTP 200` alone is not enough.

## 9. Sources and Evidence
- **Core Python runtime, classes, and `run_monitor()`:** [`src/health_monitor.py`](https://github.com/Attrivishal/server-health-check/blob/main/src/health_monitor.py) (`load_configuration`, `check_service`, `DedicatedServer`, `JsonlLogger`, `ShutdownController`, `run_monitor`) `[IMPLEMENTED AND TESTED]`
- **Pinned runtime dependencies:** [`requirements.txt`](https://github.com/Attrivishal/server-health-check/blob/main/requirements.txt) (`psycopg[binary]==3.3.11`, `psycopg-pool==3.3.4`) `[IMPLEMENTED AND TESTED]`
- **Non-root container & Compose limits:** [`Dockerfile`](https://github.com/Attrivishal/server-health-check/blob/main/Dockerfile#L1-L28) (`python:3.12-slim`, `USER 10001:10001`), [`compose.yaml`](https://github.com/Attrivishal/server-health-check/blob/main/compose.yaml#L73-L74) (`mem_limit: 128m`, `cpus: 0.50`) `[CI-VERIFIED]`
- **Unit & lint verification:** [`tests/test_monitor.py`](https://github.com/Attrivishal/server-health-check/blob/main/tests/test_monitor.py) (`41` unit tests), [`.github/workflows/tests.yml`](https://github.com/Attrivishal/server-health-check/blob/main/.github/workflows/tests.yml) (run `53267281225`: `unit-tests`, `ruff-lint`, `trivy-container-scan`) `[CI-VERIFIED]`
- **Cloud infrastructure status:** [`infra/aws/`](https://github.com/Attrivishal/server-health-check/tree/main/infra/aws) and [`infra/bootstrap/`](https://github.com/Attrivishal/server-health-check/tree/main/infra/bootstrap) are `[TERRAFORM SOURCE ONLY]` and `[NOT DEPLOYED]`.
- **Not verified:** Live AWS ECS Fargate execution of this Python container under real production traffic.
