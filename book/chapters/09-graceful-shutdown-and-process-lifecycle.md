# Chapter 9: Graceful Shutdown and Process Lifecycle

Starting a service cleanly is only half of process management; stopping it cleanly is the other half. During deployments, configuration updates, or host maintenance, container platforms regularly stop running processes and replace them with new ones. If a monitoring process ignores stop signals or sleeps blindly through its interval, it risks being killed mid-write—dropping database transactions, leaving sockets open, and delaying rollouts. This chapter explains **graceful shutdown** from first principles and traces how `ShutdownController` and `run_monitor()` in [`src/health_monitor.py`](https://github.com/Attrivishal/server-health-check/blob/main/src/health_monitor.py) shut down cleanly.

## Signals: `SIGTERM`, `SIGINT`, and `SIGKILL`

Operating systems communicate lifecycle requests to running processes using **signals**:
- **`SIGINT` (Signal Interrupt, number `2`):** Sent when a user presses `Ctrl+C` in a terminal. The process can catch it and shut down cleanly.
- **`SIGTERM` (Signal Terminate, number `15`):** The standard polite stop signal sent by Docker (`docker stop`), Kubernetes, and AWS ECS when replacing a container. The process can catch it, finish in-flight work, close connections, and exit.
- **`SIGKILL` (Signal Kill, number `9`):** Forced termination by the kernel. A process **cannot** catch or ignore `SIGKILL`; it vanishes instantaneously, leaving open files and database transactions incomplete.

Container platforms give a process a fixed grace window after `SIGTERM` (10 seconds by default in Docker; 30 seconds by default in ECS). If the process has not exited before that timer expires, the platform sends `SIGKILL`.

## `threading.Event` and `ShutdownController`

In naive Python scripts, loops wait between cycles using `time.sleep(9)`. The problem with `time.sleep(9)` is that it does not wake up immediately when `SIGTERM` sets a boolean flag—it keeps sleeping for up to 9 full seconds, eating almost all of Docker's 10-second stop window.

To solve this, `Server Health Check` uses `ShutdownController` ([`src/health_monitor.py`](https://github.com/Attrivishal/server-health-check/blob/main/src/health_monitor.py#L395-L415)) backed by Python's `threading.Event`:

```python
class ShutdownController:
    def __init__(self) -> None:
        self._event = threading.Event()
        self.signal_number: int | None = None

    def request_stop(self, signum: int | None = None, _frame: Any = None) -> None:
        if self.signal_number is None and signum is not None:
            self.signal_number = signum
        self._event.set()

    def wait(self, timeout_seconds: float) -> bool:
        if timeout_seconds <= 0:
            return self.stopping
        return self._event.wait(timeout=timeout_seconds)
```

In `run_monitor()` (L980–L981), `signal.signal(signal.SIGTERM, shutdown.request_stop)` and `signal.signal(signal.SIGINT, shutdown.request_stop)` register that handler. Instead of `time.sleep()`, the end of every 9-second cycle calls `shutdown.wait(sleep_seconds)`. The instant `SIGTERM` arrives, `self._event.set()` wakes `wait()` in microseconds rather than waiting out the remaining sleep.

## Tracing the Complete Shutdown Sequence in `run_monitor()`

When `SIGTERM` arrives while `run_monitor()` ([`src/health_monitor.py`](https://github.com/Attrivishal/server-health-check/blob/main/src/health_monitor.py#L985-L1090)) is running:
1. **Immediate loop exit:** `shutdown.wait(sleep_seconds)` returns `True`, and `while not shutdown.stopping:` terminates. If probes were currently running, the `for service in services:` loop checks `if shutdown.stopping: continue` so no partial state evaluations or database writes occur after the stop request.
2. **Thread-pool exit:** Leaving the `with ThreadPoolExecutor(...)` block waits for any in-flight `check_service()` probe (bounded by `2s`) or active `dispatch_alert()` webhook attempt (bounded by `3s` per HTTP call) to finish cleanly.
3. **Stopping both HTTP servers:** Inside `finally:`, `metrics_server.stop()` (`:9090`) and `status_server.stop()` (`:8088`) call `server.shutdown()`, `server.server_close()`, and `thread.join(timeout=5.0)`.
4. **Closing persistence:** `history.close()` closes the SQLite connection (`HistoryStore`) or cleanly drains and closes the bounded `psycopg_pool.ConnectionPool` (`PostgresHistoryStore`).
5. **Final log & heartbeat state:** `logger.write({"event": "monitor_stopped", "signal": shutdown.signal_number})` flushes the final JSONL record before `logger.close()`. Note that `/tmp/monitor-heartbeat` is not deleted during shutdown because the entire container exits with code `0` immediately afterward.

## Docker Stop, ECS Stop, and State Loss on Restart

In local Docker verification documented in [`README.md`](https://github.com/Attrivishal/server-health-check/blob/main/README.md), stopping the monitor container with `SIGTERM` completed in **`0.6` seconds** and emitted `{"event": "monitor_stopped", "signal": 15}`.

In AWS ECS Fargate (`[TERRAFORM SOURCE ONLY]` / `[NOT DEPLOYED]`), ECS sends `SIGTERM` to the container during rolling deployments and waits before sending `SIGKILL`. Graceful shutdown ensures database connections in RDS are closed cleanly instead of sitting as orphaned sockets until RDS times them out.

It is equally important to distinguish **application restart** from **service recovery**:
- **Service recovery (`recovered`):** A *monitored target* (such as `slowweb`) fails and then becomes healthy again while the monitor keeps running.
- **Application restart:** The *monitor container itself* stops and restarts. Because `states` (`ever_healthy`, `consecutive_failures`) lives in memory, restarting the monitor resets `ever_healthy` to `False` and re-runs startup grace once, while SQLite/PostgreSQL preserves past check and transition rows on disk.

## Crash and Deadlock Scenarios

- **Unhandled crash or `SIGKILL`:** `finally:` does not execute on `SIGKILL` or power loss; in-flight DB transactions roll back automatically, and Docker's `restart: unless-stopped` starts a fresh process.
- **Hung thread / deadlock:** If the probe loop deadlocks and never exits, Docker's `HEALTHCHECK` detects that `/tmp/monitor-heartbeat` is older than `30s` and marks the container `unhealthy`.

## Production Scenario: Zero-Dropped-Write Rolling Deployment

An operator pushes a configuration update and runs `docker compose up -d --force-recreate monitor` right in the middle of the `7`-second idle wait between probe cycles. Docker sends `SIGTERM` (`signal 15`). `ShutdownController` wakes `shutdown.wait()` immediately in under a millisecond, skips starting a new probe cycle, drains the HTTP servers on `:8088` and `:9090`, closes the PostgreSQL connection pool cleanly, and logs `monitor_stopped` in `0.6s`—never risking `SIGKILL` or a corrupted SQLite/PostgreSQL transaction.

---

## 1. Chapter Summary
**Graceful shutdown** lets a process respond to `SIGTERM` (`15`) or `SIGINT` (`2`) before the platform resorts to `SIGKILL` (`9`). Using `ShutdownController` (`threading.Event`) instead of `time.sleep()`, `run_monitor()` wakes immediately, stops both `DedicatedServer` HTTP listeners, closes SQLite or drains `PostgresHistoryStore`'s connection pool, and flushes a `monitor_stopped` JSONL event—stopping in `0.6s` in local Docker verification.

## 2. Key Terms
- **`SIGTERM` / `SIGINT`:** Catchable termination and interrupt signals (`15` and `2`).
- **`SIGKILL`:** Uncatchable kernel kill (`9`) sent if a process ignores `SIGTERM` past the timeout.
- **`threading.Event`:** A thread-safe flag allowing `wait()` to wake immediately when `set()` is called.
- **`ShutdownController`:** The class in `src/health_monitor.py` coordinating signal handling and loop interruption.

## 3. Architecture Decision
**Decision:** Interrupt inter-cycle waits with `threading.Event` (`ShutdownController`) and clean up HTTP servers and DB pools inside a `finally:` block.
**Why:** Prevents up to `9s` of wasted shutdown delay from `time.sleep()`, avoiding forced `SIGKILL` termination and cleanly releasing database connections.

## 4. Failure Model
- **`SIGTERM` during sleep:** Wakes immediately (`0.6s` stop observed locally).
- **`SIGTERM` during active probes:** Skips evaluating remaining futures after stop is requested and waits for in-flight socket timeouts (`<= 2s`).
- **`SIGKILL`:** Bypasses `finally:`; DB transactions roll back and in-memory `ServiceState` resets on restart.

## 5. Production Exercise
Run the shutdown controller and HTTP server lifecycle unit tests in [`tests/test_monitor.py`](https://github.com/Attrivishal/server-health-check/blob/main/tests/test_monitor.py):

```bash
python3 -m unittest tests.test_monitor.ReliabilityAndShutdownTests.test_shutdown_controller_interrupts_wait_and_records_signal tests.test_monitor.ReliabilityAndShutdownTests.test_dedicated_server_start_and_stop -v
```

Confirm how `request_stop(signal.SIGTERM)` interrupts `wait(5.0)` immediately and records `signal_number == 15`.

## 6. Interview Explanation
> *"Instead of `time.sleep()` between probe cycles, we use a `threading.Event`-backed `ShutdownController` bound to `SIGTERM` and `SIGINT`. When Docker or ECS stops the container, `shutdown.wait()` wakes immediately, skips new evaluations, stops both `DedicatedServer` instances, closes SQLite or drains `psycopg_pool.ConnectionPool` in a `finally:` block, and logs `monitor_stopped`—achieving a 0.6-second stop locally without risking `SIGKILL`."*

## 7. Review Questions
1. Why is `time.sleep(9)` dangerous during a container stop when Docker's default grace period is `10` seconds?
2. In what order does `run_monitor()`'s `finally:` block clean up HTTP servers, database connections, and logs?
3. What happens to `ServiceState.ever_healthy` when the monitor container itself restarts?

## 8. Next Chapter Link
Next: **Chapter 10: SQLite and Local Persistence** (`10-sqlite-and-local-persistence.md`), where we study SQL basics, `HistoryStore`, retention pruning, Docker volumes, and SQLite's local limits.

## 9. Sources and Evidence
- **Shutdown controller, HTTP server stop & `finally:` cleanup:** [`src/health_monitor.py`](https://github.com/Attrivishal/server-health-check/blob/main/src/health_monitor.py) (`ShutdownController` L395–L415, `DedicatedServer.stop` L910–L920, `run_monitor` L980–L1090) `[IMPLEMENTED AND TESTED]`
- **Shutdown unit tests:** [`tests/test_monitor.py`](https://github.com/Attrivishal/server-health-check/blob/main/tests/test_monitor.py) (`test_shutdown_controller_interrupts_wait_and_records_signal`, `test_dedicated_server_start_and_stop`) `[IMPLEMENTED AND TESTED]` / `[CI-VERIFIED]`
- **Observed `0.6s` Docker stop timing:** [`README.md`](https://github.com/Attrivishal/server-health-check/blob/main/README.md) (`Verification Status`: stopped in `0.6s`, emitted `{"event": "monitor_stopped", "signal": 15}`) `[DOCUMENTED]`
- **Cloud infrastructure status:** [`infra/aws/`](https://github.com/Attrivishal/server-health-check/tree/main/infra/aws) and [`infra/bootstrap/`](https://github.com/Attrivishal/server-health-check/tree/main/infra/bootstrap) are `[TERRAFORM SOURCE ONLY]` and `[NOT DEPLOYED]`.
- **Not verified:** Live AWS ECS Fargate `SIGTERM` drain timing under production load.
