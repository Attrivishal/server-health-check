# Chapter 7: Concurrent Probe Execution

In Chapters 5 and 6, we traced single HTTP and TCP probes. Yet a real monitoring platform never checks just one target—it checks many targets on every cycle, serves live `/metrics` and `/api/status` HTTP requests at the same time, writes to storage, and delivers webhook alerts. If those operations ran one after another in a single line, one slow server would stall the entire monitor. This chapter explains **concurrency** from first principles and examines how **Server Health Check** uses two `ThreadPoolExecutor` worker pools to keep probing fast and non-blocking.

## Processes, Threads, and I/O-Bound vs. CPU-Bound Work

A **process** is an isolated running program with its own memory space. Inside a process, the operating system can run multiple **threads**—lighter-weight execution paths that *share* the same process memory.

Whether threads speed up a program depends on the kind of work:
- **CPU-bound work** spends its time doing heavy math (video encoding, password hashing, large matrix multiplication). In Python, the Global Interpreter Lock (GIL) allows only one thread to execute Python bytecode at a time, so CPU-bound work does not run faster across Python threads.
- **I/O-bound work** spends almost all of its time *waiting* on external networks or disks—waiting for DNS, a TCP handshake, an HTTP response, or a database write. While one Python thread waits on a socket, it releases the GIL so other threads can run immediately.

Health monitoring is overwhelmingly **I/O-bound**. Waiting two seconds for `slowweb` uses almost zero CPU; the thread is simply waiting for network bytes.

## Concurrent vs. Sequential Execution

Consider three targets (`web`, `redis`, `slowweb`), each with `timeout_seconds: 2`:
- **Sequential `for` loop:** If `web` hangs for `2s` and `slowweb` hangs for `2s`, the cycle takes `4+` seconds before even touching storage. With 20 slow targets, a `9s` cycle would fall behind immediately.
- **Concurrent `ThreadPoolExecutor`:** All three probes start at `t = 0.00s`. Even if `web` and `slowweb` both hit the full `2.0s` timeout simultaneously, the entire probing phase finishes in `~2.0s` instead of `4.0s`.

## Inside the Two `ThreadPoolExecutor` Pools in `run_monitor()`

In [`src/health_monitor.py`](https://github.com/Attrivishal/server-health-check/blob/main/src/health_monitor.py#L985-L1069), `run_monitor()` opens **two separate thread pools** using `with` context managers:

```python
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
```

1. **The Probe Pool (`executor`, `max_workers=len(services)`):** Creates one worker per configured service. In each cycle, `executor.submit(check_service, service, thresholds.timeout_seconds)` queues every target and returns a `Future` object (a placeholder for a result that will arrive soon). The loop then calls `futures[service.name].result()` to collect each `CheckResult` in order.
2. **The Alert Pool (`alert_executor`, `max_workers=2`):** When a service transitions to `unhealthy`, `ready`, or `recovered` and `ALERT_WEBHOOK_URL` is set, `dispatch_alert()` ([L757–L776](https://github.com/Attrivishal/server-health-check/blob/main/src/health_monitor.py#L757-L776)) submits `alerts.send(...)` + `metrics.record_alert(...)` to `alert_executor` without blocking the main loop.

## Webhook Retries, Exponential Backoff, and Why Alerts Are Separated

Inside `AlertManager.send()` ([`src/health_monitor.py`](https://github.com/Attrivishal/server-health-check/blob/main/src/health_monitor.py#L705-L754)), webhook delivery uses up to `max_attempts: 3`, a `3s` HTTP timeout per attempt, and **exponential backoff** (`0.5s * 2^(attempt - 1)` = `0.5s`, then `1.0s`). HTTP `4xx` client errors stop retrying immediately, while `5xx` and network errors retry.

If all 3 attempts time out, `AlertManager.send()` takes `3 + 0.5 + 3 + 1.0 + 3 = 10.5 seconds`—longer than the entire `9`-second probe interval! By moving `AlertManager.send()` onto `alert_executor`, slow or unreachable webhook endpoints never delay the next probe cycle or cause `monitor_probe_freshness_seconds` to go stale.

## Thread Safety, Locking, and Shared State

Because multiple threads read and write shared objects (probe threads, alert threads, and `DedicatedServer` HTTP handler threads serving `/metrics` and `/api/status`), synchronization is critical:
- **`Metrics` (`self._lock = threading.Lock()`):** Every `record_check()`, `record_transition()`, `record_alert()`, and `render()` acquires `_lock` so Prometheus never reads a half-updated dictionary.
- **`AlertManager` (`self._lock = threading.Lock()`):** Protects `_last_sent` cooldown timestamps so two threads never bypass `ALERT_COOLDOWN_SECONDS` simultaneously.
- **`states` (`dict[str, ServiceState]`):** Updated sequentially by the main loop thread after `.result()` returns, avoiding race conditions in state transitions.

## Comparing Threads, `asyncio`, and Multiprocessing

| Model | Best For | Why Used / Not Used Here |
|---|---|---|
| **Threads (`ThreadPoolExecutor`)** | I/O-bound workloads with synchronous libraries. | **Chosen:** Works cleanly with stdlib `urllib.request`, `socket`, `sqlite3`, and `psycopg_pool`. |
| **`asyncio`** | Tens of thousands of concurrent network sockets on one thread. | **Not used:** Requires async HTTP/DB clients (`aiohttp`, `asyncpg`) instead of stdlib `urllib` and `sqlite3`. |
| **Multiprocessing** | CPU-bound work needing multiple CPU cores. | **Not used:** Heavy RAM overhead per process (would blow past the `128 MiB` container limit) and harder shared in-memory `Metrics`. |

## Failure Scenarios: Saturation, Overlap, and Pool Exhaustion

1. **Worker saturation & alert queue backlog:** `alert_executor` has `max_workers=2`. If an alert storm triggers 20 simultaneous `unhealthy` webhooks to a hanging receiver (10.5s each), tasks queue behind those 2 workers. While the probe loop stays unblocked, alert delivery falls behind.
2. **Probe-cycle overlap:** Within a single monitor, the next cycle does not start until all `.result()` calls finish and `shutdown.wait()` completes—so cycles cannot overlap each other, though slow `2s` timeouts stretch a `9s` cycle slightly (`elapsed = 2s`, `sleep = 7s`).
3. **Database pool saturation:** `PostgresHistoryStore` uses a bounded `ConnectionPool(min_size=1, max_size=4, timeout=5.0)`. If PostgreSQL stalls for >5s, `pool.connection()` times out and raises an error rather than spawning unlimited connections.
4. **1,000–10,000+ targets (`[FUTURE IMPROVEMENT]`):** Spawning `max_workers=10000` threads in one Python process would exhaust memory and OS file descriptors, requiring `asyncio` or distributed worker partitions.

## Production Scenario: The Hanging Webhook During an Outage

During an outage on `slowweb`, the configured Slack webhook endpoint experiences a network blackhole. `slowweb` fails twice and transitions to `unhealthy`. `dispatch_alert()` submits the webhook to `alert_executor`, where the background worker spends `10.5s` across 3 attempts with exponential backoff before recording `monitor_alerts_sent_total{...,outcome="failed"}`. Meanwhile, the main probe loop finishes `web` and `redis` checks on time, updates `/metrics` and `/api/status`, and starts the next 9-second cycle without skipping a beat.

---

## 1. Chapter Summary
Because health probing and webhook delivery are **I/O-bound**, **Server Health Check** uses two `ThreadPoolExecutor` pools inside `run_monitor()`: a probe pool (`max_workers=len(services)`) that runs HTTP and TCP checks concurrently, and a separate alert pool (`max_workers=2`) that runs `AlertManager` retries with exponential backoff in the background. `threading.Lock` protects shared `Metrics` and cooldown state, while `PostgresHistoryStore` bounds database connections (`max_size=4`).

## 2. Key Terms
- **I/O-Bound:** Work dominated by waiting on network or disk rather than CPU computation.
- **`ThreadPoolExecutor`:** A pool of reusable OS threads managed via `submit()` and `Future` objects.
- **`Future`:** An object representing the eventual result of an asynchronous background task.
- **Thread Safety (`threading.Lock`):** Ensuring only one thread mutates or reads shared state at a time.
- **Exponential Backoff:** Increasing wait delays between retries (`0.5s`, `1.0s`) to avoid hammering a struggling receiver.

## 3. Architecture Decision
**Decision:** Separate concurrent probing (`max_workers=len(services)`) from background webhook delivery (`max_workers=2`) using stdlib `ThreadPoolExecutor` rather than `asyncio` or sequential loops.
**Why:** Keeps `9s` probe cycles deterministic even when webhooks take `10.5s` to fail, while preserving simple synchronous stdlib and `psycopg_pool` code.

## 4. Failure Model
- **Slow or dead webhook:** Absorbed in `alert_executor` (`3` attempts, `4xx` stops immediately, `5xx`/network retries) and recorded under `outcome="failed"`.
- **Database pool exhaustion:** Bounded `ConnectionPool(max_size=4, timeout=5.0)` prevents unbounded DB connections.
- **Massive target counts (`[FUTURE IMPROVEMENT]`):** `max_workers=len(services)` does not scale to 10,000 targets in one process.

## 5. Production Exercise
Run the background alert dispatch unit test in [`tests/test_monitor.py`](https://github.com/Attrivishal/server-health-check/blob/main/tests/test_monitor.py) alongside the retry tests:

```bash
python3 -m unittest tests.test_monitor.NetworkCheckTests.test_dispatch_alert_runs_in_background_and_records_metric tests.test_monitor.FoundationTests.test_alert_retries_transient_errors_with_backoff -v
```

Notice how `test_dispatch_alert_runs_in_background_and_records_metric` blocks the mock HTTP opener with a `threading.Event` to prove `dispatch_alert()` returns an unfinished `Future` immediately to the caller before recording `outcome="sent"`.

## 6. Interview Explanation
> *"Health probing is I/O-bound, so we use `ThreadPoolExecutor` to run HTTP and TCP checks concurrently and collect `Future` results. Crucially, webhook retries with exponential backoff (up to 10.5 seconds) run on a separate background `ThreadPoolExecutor(max_workers=2)` via `dispatch_alert()`, so a slow alert receiver never stalls the 9-second monitoring loop. Shared `Metrics` and cooldown maps are protected with `threading.Lock`."*

## 7. Review Questions
1. Why is `ThreadPoolExecutor` effective for HTTP/TCP probing in Python despite the GIL?
2. What would happen to `monitor_probe_freshness_seconds` if `AlertManager.send()` ran synchronously inside the 9-second probe loop during a webhook outage?
3. Why did the repository choose `ThreadPoolExecutor` over `multiprocessing` for a `128 MiB` container?

## 8. Next Chapter Link
Next: **Chapter 8: The Six-State Lifecycle** (`08-the-six-state-lifecycle.md`), where we study `evaluate_result()`, `ever_healthy`, `starting`, `ready`, `degraded`, `suspect`, `unhealthy`, and `recovered` with worked numerical examples.

## 9. Sources and Evidence
- **Thread pools, locking, retries, and `dispatch_alert`:** [`src/health_monitor.py`](https://github.com/Attrivishal/server-health-check/blob/main/src/health_monitor.py) (`Metrics` L90–L176, `PostgresHistoryStore` L245–L275, `AlertManager` L705–L754, `dispatch_alert` L757–L776, `run_monitor` L985–L1069) `[IMPLEMENTED AND TESTED]`
- **Concurrency & retry tests:** [`tests/test_monitor.py`](https://github.com/Attrivishal/server-health-check/blob/main/tests/test_monitor.py) (`test_dispatch_alert_runs_in_background_and_records_metric`, `test_alert_retries_transient_errors_with_backoff`, `test_alert_does_not_retry_client_4xx_response`) `[IMPLEMENTED AND TESTED]` / `[CI-VERIFIED]`
- **Cloud infrastructure status:** [`infra/aws/`](https://github.com/Attrivishal/server-health-check/tree/main/infra/aws) and [`infra/bootstrap/`](https://github.com/Attrivishal/server-health-check/tree/main/infra/bootstrap) are `[TERRAFORM SOURCE ONLY]` and `[NOT DEPLOYED]`.
- **Scaling limits:** Worker partitioning and SQS/DLQ outbox for 10,000+ targets are `[FUTURE IMPROVEMENT]`.
- **Not verified:** Live load testing of `ThreadPoolExecutor` saturation at 1,000+ targets in production.
