# Chapter 8: The Six-State Lifecycle

Raw probe results—`ok=True` in `12 ms`, or `ok=False` with `HTTP 503`—are just individual data points. Turning those raw points into trustworthy operational decisions requires memory of what happened *before*. Without state, a single dropped packet during a deployment looks identical to a twenty-minute outage. This chapter explains **state machines** from first principles and walks line by line through `evaluate_result()` in [`src/health_monitor.py`](https://github.com/Attrivishal/server-health-check/blob/main/src/health_monitor.py#L599-L673), the core reliability engine of **Server Health Check**.

## State Machines from First Principles

A **state machine** is a model that tracks the current condition (*state*) of a system and defines strict rules for how new inputs (*events* or *probe results*) move it from one state to another. Instead of reacting blindly to the latest probe in isolation, a state machine combines the **previous state** (`ServiceState`) with the **new probe** (`CheckResult`) to compute the **next state** and decide whether a **transition event** occurred.

## Persistent Statuses vs. Transition Events

In `Server Health Check`, every service maintains six possible **persistent statuses** (`unknown`, `starting`, `healthy`, `degraded`, `suspect`, `unhealthy`) and emits five **transition events** (`starting`, `ready`, `degraded`, `unhealthy`, `recovered`) stored in history (`history.record_transition()`) and logged as JSONL:

- **`unknown`:** Initial status before the first probe completes.
- **`starting`:** Probe failed while `ever_healthy` is still `False` and `startup_elapsed < startup_grace_seconds`. `consecutive_failures` stays `0`.
- **`ready` (event):** Emitted once when a service with `ever_healthy == False` achieves its first `healthy` check.
- **`healthy`:** Probe succeeded (`ok=True`) and `latency_ms <= max_latency_ms`. Resets `consecutive_failures` to `0` and sets `ever_healthy = True`.
- **`degraded` (status & event):** Probe succeeded (`ok=True`), but `latency_ms > max_latency_ms`. `ever_healthy` is `True` and `consecutive_failures` resets to `0`.
- **`suspect`:** Probe failed after startup grace expired (or after `ever_healthy == True`), and `consecutive_failures < max_consecutive_failures`.
- **`unhealthy` (status & event):** Probe failed and `consecutive_failures >= max_consecutive_failures`.
- **`recovered` (event):** Emitted when a service transitions to `healthy` from `suspect`, `unhealthy`, or `degraded`.

## `ever_healthy`, Startup Grace, and Why Grace Never Re-Arms

Two fields inside `ServiceState` (`src/health_monitor.py` L68–L74) prevent both bootup noise and blind post-recovery outages:
1. **`first_check_at`:** Recorded on the very first probe (`evaluated_at`). `startup_elapsed` is `max(0.0, evaluated_at - first_check_at)`.
2. **`ever_healthy`:** Starts `False` and flips permanently to `True` on the first successful probe (`ok=True`).

During initial boot, if `not ever_healthy and startup_elapsed < service.startup_grace_seconds`, a failed probe places the service into `starting` without incrementing `consecutive_failures`. Once `ever_healthy` becomes `True`, that `if not ever_healthy` branch can **never execute again** for the lifetime of the process. Why? Because a service that has already proven it can serve traffic is no longer booting—if it crashes ten minutes later, operators want it to enter `suspect` → `unhealthy` immediately, not hide behind another 15-second grace period.

## Tracing `evaluate_result()` and Transition Ordering

Inside `evaluate_result()` ([`src/health_monitor.py`](https://github.com/Attrivishal/server-health-check/blob/main/src/health_monitor.py#L620-L673)):

```python
if not result.ok:
    startup_elapsed = max(0.0, evaluated_at - first_check_at)
    if not ever_healthy and startup_elapsed < service.startup_grace_seconds:
        state = ServiceState(status="starting", consecutive_failures=0,
                             first_check_at=first_check_at, ever_healthy=False, first_failure_at=None)
        return state, "starting" if prior_status != "starting" else None

    failures = previous.consecutive_failures + 1
    status = "unhealthy" if failures >= thresholds.max_consecutive_failures else "suspect"
    state = ServiceState(status=status, consecutive_failures=failures,
                         first_check_at=first_check_at, ever_healthy=ever_healthy,
                         first_failure_at=first_failure_at or evaluated_at)
```

Notice the **transition ordering** after `state` is built:
- If `not result.ok` and `status == "unhealthy"` and `prior_status != "unhealthy"`, emit `"unhealthy"`.
- Else if `status == "healthy"` and `prior_status in {"suspect", "unhealthy", "degraded"}`, emit `"recovered"`.
- Else if `status == "degraded"` and `prior_status != "degraded"`, emit `"degraded"`.
- Else if `status == "healthy"` and `not ever_healthy` (using the *prior* `ever_healthy` flag), emit `"ready"`.

When `run_monitor()` receives a non-`None` transition, it records `metrics.record_transition()`, inserts a row into `history.record_transition()` (SQLite or PostgreSQL), logs the event, and dispatches webhook alerts for `{"unhealthy", "ready", "recovered"}`.

## Worked Numerical Example (`slowweb`: 9s Interval, 15s Grace, 2-Failure Threshold)

Assume `slowweb` has `startup_grace_seconds = 15`, `max_latency_ms = 1500`, `check_interval_seconds = 9`, and `max_consecutive_failures = 2`:

| Time | Probe Result | `ever_healthy` (Before → After) | `consecutive_failures` | New Status | Transition Event |
|---|---|---|---|---|---|
| `t = 0s` | Fail (`503`) | `False → False` | `0` (`0 < 15s` grace) | `starting` | `"starting"` |
| `t = 9s` | Fail (`503`) | `False → False` | `0` (`9 < 15s` grace) | `starting` | `None` |
| `t = 18s` | OK (`200`, `180 ms`) | `False → True` | `0` | `healthy` | `"ready"` |
| `t = 27s` | OK (`200`, `1900 ms`) | `True → True` | `0` (`1900 > 1500`) | `degraded` | `"degraded"` |
| `t = 36s` | Fail (Timeout) | `True → True` | `1` (`1 < 2`) | `suspect` | `None` (no webhook) |
| `t = 45s` | Fail (Timeout) | `True → True` | `2` (`2 >= 2`) | `unhealthy` | `"unhealthy"` (webhook) |
| `t = 54s` | OK (`200`, `210 ms`) | `True → True` | `0` | `healthy` | `"recovered"` (webhook) |
| `t = 63s` | Fail (`503`) | `True → True` | `1` (grace **not** re-armed!) | `suspect` | `None` |

## Comparing With Circuit Breakers and Kubernetes Readiness

| Pattern | Goal | How It Compares to This State Machine |
|---|---|---|
| **Circuit Breaker** | Stops a caller from sending traffic to a broken dependency (`Closed` → `Open` → `Half-Open`). | `Server Health Check` never blocks traffic—it observes externally (`healthy` → `suspect` → `unhealthy`) and notifies operators. |
| **Kubernetes Readiness Probe** | Removes a Pod IP from a Service load balancer when not ready (`readinessProbe`). | Similar to `starting` vs. `ready`, except Kubernetes acts on traffic routing whereas `evaluate_result()` records observability and alerts. |

## Edge Cases and Failure Scenarios
- **Never-ready service:** If `slowweb` never succeeds, at `t = 0s` and `t = 9s` it stays `starting`, at `t = 18s` (`18 >= 15s`) it enters `suspect` (`1`), and at `t = 27s` it enters `unhealthy` (`2`)—detected within 30 seconds (`test_never_ready_service_detected_within_30_seconds`).
- **Slow first success:** If the first `ok=True` probe exceeds `max_latency_ms`, `status` becomes `degraded`, `ever_healthy` flips to `True`, and `"degraded"` (not `"ready"`) is emitted; a subsequent fast check emits `"recovered"`.
- **Restart state loss:** Because `states` is held in memory, restarting the monitor container resets `ever_healthy` back to `False` and re-runs startup grace once.

## Production Scenario: Rolling Restart vs. Post-Recovery Crash

During a rolling deployment, a backend container takes `12` seconds to warm its connection pool. Under `startup_grace_seconds = 15`, probes at `t = 0s` and `t = 9s` record `starting` with zero `unhealthy` alerts; at `t = 18s` the service emits `ready`. Forty minutes later, an out-of-memory error crashes the backend. Because `ever_healthy` is `True`, the monitor skips startup grace, moves to `suspect` on failure #1, and pages via `"unhealthy"` on failure #2—confirming the outage in `9–18` seconds.

---

## 1. Chapter Summary
`evaluate_result()` turns stateless `CheckResult` probes into six persistent statuses (`unknown`, `starting`, `healthy`, `degraded`, `suspect`, `unhealthy`) and five transition events (`starting`, `ready`, `degraded`, `unhealthy`, `recovered`). Using `ever_healthy`, `first_check_at`, and `consecutive_failures`, it absorbs initial boot delays without ever re-arming startup grace after recovery, separates latency degradation from availability failure, and applies `max_consecutive_failures` hysteresis to eliminate false positives.

## 2. Key Terms
- **State Machine:** Logic that computes the next state from both the previous state and a new input.
- **`ever_healthy`:** A latch in `ServiceState` that flips permanently to `True` on first success so startup grace never re-arms.
- **Alert Hysteresis:** Requiring `max_consecutive_failures` (`2`) before alerting so transient blips (`suspect`) do not page.
- **`ready` vs. `recovered`:** First-ever healthy availability (`ready`) versus returning to `healthy` after `suspect`, `unhealthy`, or `degraded` (`recovered`).

## 3. Architecture Decision
**Decision:** Latch `ever_healthy = True` permanently in `ServiceState` and separate `degraded` (slow `ok=True`) from `suspect`/`unhealthy` (`ok=False`).
**Why:** Prevents false alarms during initial startup while ensuring post-recovery outages are never masked by a reset grace timer.

## 4. Failure Model
- **Boot failure within grace:** `starting`, `consecutive_failures = 0`.
- **Single transient blip post-recovery:** `suspect`, `consecutive_failures = 1`, no outage alert.
- **Sustained failure (`>= 2`):** `unhealthy`, triggers `"unhealthy"` transition and webhook alert.

## 5. Production Exercise
Run the state-transition, startup-grace, and post-recovery unit tests in [`tests/test_monitor.py`](https://github.com/Attrivishal/server-health-check/blob/main/tests/test_monitor.py):

```bash
python3 -m unittest tests.test_monitor.StateTransitionTests tests.test_monitor.StartupGraceTests tests.test_monitor.RecoveryAndSubsequentFailureTests -v
```

Verify how `test_failure_after_recovery_does_not_restart_startup_grace` simulates monotonic timestamps to prove `ever_healthy` blocks re-entering `starting`.

## 6. Interview Explanation
> *"Our `evaluate_result()` state machine tracks `ever_healthy` and `consecutive_failures` per service. Failures before first health within `startup_grace_seconds` stay in `starting` without alerting; first success latches `ever_healthy = True` and emits `ready`. After that, startup grace never re-arms: slow `200`s become `degraded`, while failures move through `suspect` to `unhealthy` after `max_consecutive_failures`, emitting `recovered` when healthy again."*

## 7. Review Questions
1. In the worked example above, why does the failure at `t = 63s` move to `suspect` instead of `starting`?
2. Which transition events trigger `dispatch_alert()` in `run_monitor()`?
3. What happens if `slowweb` passes its first probe in `1,900 ms` against `max_latency_ms: 1500`?

## 8. Next Chapter Link
Next: **Chapter 9: Graceful Shutdown and Process Lifecycle** (`09-graceful-shutdown-and-process-lifecycle.md`), where we study `SIGTERM`, `SIGINT`, `SIGKILL`, `ShutdownController`, HTTP server draining, and database pool cleanup.

## 9. Sources and Evidence
- **State machine & `ServiceState`:** [`src/health_monitor.py`](https://github.com/Attrivishal/server-health-check/blob/main/src/health_monitor.py) (`ServiceState` L68–L74, `evaluate_result` L599–L673, transition dispatch L1037–L1062) `[IMPLEMENTED AND TESTED]`
- **State transition, grace & recovery tests:** [`tests/test_monitor.py`](https://github.com/Attrivishal/server-health-check/blob/main/tests/test_monitor.py) (`StateTransitionTests`, `StartupGraceTests`, `RecoveryAndSubsequentFailureTests`) `[IMPLEMENTED AND TESTED]` / `[CI-VERIFIED]`
- **Fault-injection scenario:** [`scripts/scenario_smoke.sh`](https://github.com/Attrivishal/server-health-check/blob/main/scripts/scenario_smoke.sh) `[IMPLEMENTED AND TESTED]` / `[CI-VERIFIED]`
- **Cloud infrastructure status:** [`infra/aws/`](https://github.com/Attrivishal/server-health-check/tree/main/infra/aws) and [`infra/bootstrap/`](https://github.com/Attrivishal/server-health-check/tree/main/infra/bootstrap) are `[TERRAFORM SOURCE ONLY]` and `[NOT DEPLOYED]`.
- **Not verified:** Live AWS ECS task restart state recovery under production traffic.
