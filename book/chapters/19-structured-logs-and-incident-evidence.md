# Chapter 19: Structured Logs and Incident Evidence

Metrics tell you *how many* failures happened and *how fast* latency rose, but during an outage you also need an exact, timestamped record of *what happened to each service in order*. Plain-text logs written for human eyes are hard to search reliably with scripts. **Structured logging** solves this by writing every event as a machine-readable JSON object on a single line. This chapter explains logging fundamentals, examines `JsonlLogger` in [`src/health_monitor.py`](https://github.com/Attrivishal/server-health-check/blob/main/src/health_monitor.py#L676-L691), traces how logs flow through Docker and CloudWatch (`[TERRAFORM SOURCE ONLY]`), and clarifies what logs do and do not capture.

## Logs, Streams (`stdout`/`stderr`), and JSON Lines

Every Unix process has two standard output streams: **`stdout`** (normal output) and **`stderr`** (error tracebacks and fatal messages). Container runtimes such as Docker and AWS ECS capture `stdout` and `stderr` automatically so operators can inspect them without entering the container.

**JSON Lines (JSONL)** is a log format where each line is a complete, valid JSON object ending in `\n`. Unlike a single giant JSON array, JSONL can be appended line by line, streamed in real time, and filtered with `grep` or `jq`.

## Inside `JsonlLogger` (`src/health_monitor.py`)

`JsonlLogger` ([`src/health_monitor.py`](https://github.com/Attrivishal/server-health-check/blob/main/src/health_monitor.py#L676-L691)) writes every event to **both** `stdout` and a file (`LOG_FILE`):

```python
def write(self, record: dict[str, Any]) -> None:
    line = json.dumps(record, sort_keys=True)
    print(line, flush=True)
    self._handle.write(line + "\n")
    self._handle.flush()
```

Flushing on every line (`flush=True` and `self._handle.flush()`) ensures that if the container crashes suddenly, events already written are not trapped inside an in-memory buffer. All timestamps use UTC ISO-8601 (`utc_now()`).

## Events Logged vs. What Is Not Logged

During `run_monitor()`, `JsonlLogger` emits four event shapes:
1. **`monitor_started`:** Lists monitored `services` and `check_interval_seconds`.
2. **`service_check`:** Emitted on every probe for every service with `service`, `status`, `latency_ms`, `consecutive_failures`, `startup_grace_seconds`, `ever_healthy`, and `detail`.
3. **Transition events (`starting`, `ready`, `degraded`, `suspect`, `unhealthy`, `recovered`):** Emitted whenever `evaluate_result()` returns a transition.
4. **`monitor_stopped`:** Emitted in `finally:` with the `signal` number (`15` for `SIGTERM`, `2` for `SIGINT`).

Notice two important repository truths:
- **Alert retries & DB startup errors:** `AlertManager` webhook retries do **not** emit per-attempt retry lines into `JsonlLogger`; instead, outcomes are recorded in Prometheus (`monitor_alerts_sent_total{outcome="sent|failed"}`). Startup database or configuration errors (`ValueError` / `RuntimeError`) raise exceptions to `stderr` and exit before the probe loop begins.
- **Sensitive data:** `JsonlLogger` never logs `DATABASE_URL`, `DB_PASSWORD`, or `STATUS_AUTH_PASSWORD`. However, `detail` strings from targets are logged verbatim—so target URLs or responses containing secrets should never be placed in error messages.

## Docker Volumes, ECS CloudWatch Logs, and Log Rotation

- **Docker Compose (`[IMPLEMENTED AND TESTED]` / `[CI-VERIFIED]`):** Mounts `LOG_FILE=/var/log/server-health-check/monitor.jsonl` onto the named `monitor-log` volume while `docker compose logs monitor` reads `stdout`. Automated **log rotation** and centralized log shipping are **not implemented locally** (`[FUTURE IMPROVEMENT]`).
- **AWS ECS & CloudWatch Logs (`[TERRAFORM SOURCE ONLY]` / `[NOT DEPLOYED]`):** Because [`infra/aws/ecs.tf`](https://github.com/Attrivishal/server-health-check/blob/main/infra/aws/ecs.tf#L84-L110) enforces `readonlyRootFilesystem = true`, it sets `LOG_FILE=/tmp/monitor.jsonl` (using the writable `/tmp` volume) and configures `logDriver = "awslogs"` so container `stdout`/`stderr` streams into CloudWatch Log Group `/ecs/${local.name}` with `retention_in_days = 30` (`aws_cloudwatch_log_group.app`).

## Incident Reconstruction and What Logs Do Not Prove

By correlating `timestamp` and `service` across JSONL lines (as `scripts/scenario_smoke.sh` does when verifying `ready` → `unhealthy` → `recovered` → `unhealthy`), an engineer can reconstruct the exact timeline of an outage. Still, logs have limits: a `service_check` log proves what the monitor observed from its network position, not *why* the target server crashed internally (you still need the target's own application logs or database metrics for root cause).

## Production Scenario: Reconstructing a Post-Recovery Outage From JSONL

An operator opens `docker compose logs monitor` after a brief service disruption and filters for `slowweb`:
- `16:51:33Z` — `{"event": "ready", "service": "slowweb", "status": "healthy", "consecutive_failures": 0}`
- `16:51:56Z` — `{"event": "service_check", "service": "slowweb", "status": "suspect", "consecutive_failures": 1, "ever_healthy": true, "detail": "HTTP 503; expected 200"}`
- `16:52:05Z` — `{"event": "unhealthy", "service": "slowweb", "status": "unhealthy", "consecutive_failures": 2, "detail": "HTTP 503; expected 200"}`
- `16:52:14Z` — `{"event": "recovered", "service": "slowweb", "status": "healthy", "consecutive_failures": 0}`

In four lines, the engineer proves startup grace was not re-armed (`ever_healthy: true`), confirms the exact `HTTP 503` failure, and verifies recovery 9 seconds later.

---

## 1. Chapter Summary
`JsonlLogger` ([`src/health_monitor.py`](https://github.com/Attrivishal/server-health-check/blob/main/src/health_monitor.py#L676-L691)) writes UTC-timestamped JSON Lines simultaneously to `stdout` and `LOG_FILE`, flushing after every event so crashes do not lose buffered records. Docker Compose persists `monitor.jsonl` in `monitor-log` (`[CI-VERIFIED]` via `scenario_smoke.sh`), while AWS ECS (`[TERRAFORM SOURCE ONLY]` / `[NOT DEPLOYED]`) ships `stdout` to CloudWatch Logs with 30-day retention.

## 2. Key Terms
- **JSON Lines (JSONL):** One valid JSON object per newline, enabling streaming and automated parsing.
- **`stdout` / `stderr`:** Standard output and error streams captured automatically by Docker and ECS.
- **Log Correlation:** Matching events across time using shared fields (`timestamp`, `service`, `event`).
- **Log Rotation:** Archiving or deleting old log files to prevent disk exhaustion (not implemented locally `[FUTURE IMPROVEMENT]`).

## 3. Architecture Decision
**Decision:** Write flushed JSONL events simultaneously to `stdout` (for Docker/CloudWatch log drivers) and a local `LOG_FILE` without adding a heavy logging framework.
**Why:** Satisfies container-native `stdout` logging while keeping an inspectable file on local volumes, and avoids non-standard dependencies.

## 4. Failure Model
- **Sudden process crash:** Immediate `flush()` preserves already-written JSONL lines; `stderr` captures unhandled startup tracebacks.
- **Webhook delivery failure:** Recorded in Prometheus (`monitor_alerts_sent_total{outcome="failed"}`), not as per-retry JSONL lines.
- **Unbounded local disk growth:** Local `monitor.jsonl` grows until manually cleared because local log rotation is `[FUTURE IMPROVEMENT]`.

## 5. Production Exercise
Run the fault-injection smoke test [`scripts/scenario_smoke.sh`](https://github.com/Attrivishal/server-health-check/blob/main/scripts/scenario_smoke.sh) (requires Docker) or inspect how it greps JSONL logs:

```bash
bash scripts/scenario_smoke.sh
```

Observe the printed JSONL lines for `ready`, `unhealthy`, `recovered`, and post-recovery `unhealthy` on `slowweb`.

## 6. Interview Explanation
> *"The monitor logs structured UTC JSON Lines via `JsonlLogger` to both flushed `stdout` and `LOG_FILE`. Each `service_check` and transition (`ready`, `unhealthy`, `recovered`, `monitor_stopped`) includes `service`, `status`, `latency_ms`, and `ever_healthy` for fast correlation. Locally it writes to a Docker volume (without built-in rotation yet), and in our source-only ECS Terraform it uses `awslogs` to ship `stdout` to CloudWatch Logs with 30-day retention."*

## 7. Review Questions
1. Why does `JsonlLogger.write()` call `flush()` on every single log line?
2. Where are webhook retry failures recorded if `JsonlLogger` does not log per-attempt retries?
3. Why does `infra/aws/ecs.tf` change `LOG_FILE` to `/tmp/monitor.jsonl` instead of `/var/log/server-health-check/monitor.jsonl`?

## 8. Next Chapter Link
Next: **Chapter 20: Docker Fundamentals** (`20-docker-fundamentals.md`), where we examine container images, layers, `Dockerfile`, pinned dependencies, non-root `UID 10001`, and `HEALTHCHECK`.

## 9. Sources and Evidence
- **`JsonlLogger` & logged events:** [`src/health_monitor.py`](https://github.com/Attrivishal/server-health-check/blob/main/src/health_monitor.py#L676-L691) (`monitor_started`, `service_check`, transitions, `monitor_stopped` L983–L1089) `[IMPLEMENTED AND TESTED]`
- **JSONL smoke test & Compose volume:** [`scripts/scenario_smoke.sh`](https://github.com/Attrivishal/server-health-check/blob/main/scripts/scenario_smoke.sh), [`compose.yaml`](https://github.com/Attrivishal/server-health-check/blob/main/compose.yaml#L58-L62), [`.github/workflows/tests.yml`](https://github.com/Attrivishal/server-health-check/blob/main/.github/workflows/tests.yml) (`scenario-smoke`, run `53267281225`) `[CI-VERIFIED]`
- **Log rotation limitation:** [`README.md`](https://github.com/Attrivishal/server-health-check/blob/main/README.md) (`Current Limitations & Out of Scope`) `[DOCUMENTED]` / `[FUTURE IMPROVEMENT]`
- **ECS CloudWatch Logs configuration:** [`infra/aws/ecs.tf`](https://github.com/Attrivishal/server-health-check/blob/main/infra/aws/ecs.tf#L17-L110) (`aws_cloudwatch_log_group.app`, `awslogs`) `[TERRAFORM SOURCE ONLY]` / `[NOT DEPLOYED]`
- **Not verified:** Live AWS CloudWatch Logs ingestion and retention enforcement (`[NOT DEPLOYED]`).
