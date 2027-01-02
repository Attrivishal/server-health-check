# Chapter 30: Fault Injection and Smoke Testing

Unit tests verify functions in isolation using mocks or in-memory state, but they cannot prove that a containerized monitor actually boots, binds its HTTP ports, talks to a real PostgreSQL instance, survives startup delays, or transitions cleanly when a downstream dependency breaks and recovers. **Smoke testing** runs a small, fast set of end-to-end checks against a live stack to confirm that the system's critical paths work together. **Fault injection** deliberately introduces controlled failures—such as startup delays, HTTP `503` outages, and post-recovery crashes—to prove that alerting and state transitions behave as designed before any code reaches production.

This chapter examines how `server-health-check` implements deterministic fault injection and bounded smoke testing across [`test_support/delayed_server.py`](https://github.com/Attrivishal/server-health-check/blob/main/test_support/delayed_server.py), [`scripts/scenario_smoke.sh`](https://github.com/Attrivishal/server-health-check/blob/main/scripts/scenario_smoke.sh), [`compose.yaml`](https://github.com/Attrivishal/server-health-check/blob/main/compose.yaml), [`compose.public.yaml`](https://github.com/Attrivishal/server-health-check/blob/main/compose.public.yaml), and [`.github/workflows/tests.yml`](https://github.com/Attrivishal/server-health-check/blob/main/.github/workflows/tests.yml).

## Principles of Deterministic Fault Injection and Smoke Testing

Reliable end-to-end tests require five properties:

1. **Test isolation:** Smoke tests run against ephemeral containers (`slowweb`, `web`, `redis`, `postgres-integration`, or a `kind` cluster) rather than external third-party websites or shared production databases.
2. **Controlled failure modes:** Instead of hoping a network blip occurs, the test harness triggers exact failure states on demand.
3. **Bounded duration:** Every wait loop has a strict timeout (`30` or `45` seconds in `scenario_smoke.sh`, `60s` in `compose-smoke`, `120s` in `helm-kind-smoke`) so hung containers fail fast rather than stalling CI runners for hours.
4. **Evidence collection on failure:** When a bounded wait expires, scripts print `docker compose ps` and recent `monitor` logs before exiting non-zero.
5. **Automatic cleanup:** A `trap` on `EXIT` tears down containers and volumes (`docker compose down -v --remove-orphans`) so tests leave a clean environment.

## `slowweb` and `test_support/delayed_server.py`

In [`compose.yaml`](https://github.com/Attrivishal/server-health-check/blob/main/compose.yaml), the `slowweb` service runs `python /app/delayed_server.py` using `python:3.12-slim` with `./test_support` mounted read-only. [`test_support/delayed_server.py`](https://github.com/Attrivishal/server-health-check/blob/main/test_support/delayed_server.py) is a `ThreadingHTTPServer` listening on port `8081` (`PORT`) that simulates three distinct target behaviors:

- **Startup grace simulation (`STARTUP_DELAY_SECONDS`):** Until `time.monotonic() - SERVER_STARTED_AT >= STARTUP_DELAY_SECONDS`, `/healthz` and `/slow` return `503 Service is not ready`. Once elapsed, they return `200 OK`.
- **Permanent failure simulation (`NEVER_READY`):** When `NEVER_READY=true`, `service_is_ready()` returns `False` indefinitely unless overridden.
- **Latency injection (`RESPONSE_DELAY_SECONDS`):** Requests to `/slow` sleep for `RESPONSE_DELAY_SECONDS` (default `1.7` seconds in the script, overridden to `"0.2"` in `compose.yaml`) before returning `200 Delayed response OK`.
- **Runtime control plane (`POST /control`):** When `TEST_CONTROL_ENABLED=true`, `POST /control` accepts `{"ready": true | false | null}` (validated under `STATE_LOCK` with a `4096`-byte limit) to flip `READY_OVERRIDE` live without restarting the container. When `TEST_CONTROL_ENABLED=false` (the default), `POST /control` returns `403`, preventing unauthenticated tampering outside test runs.

## Tracing `scripts/scenario_smoke.sh`: `ready -> unhealthy -> recovered -> unhealthy`

[`scripts/scenario_smoke.sh`](https://github.com/Attrivishal/server-health-check/blob/main/scripts/scenario_smoke.sh) exercises the full six-state lifecycle against real Docker networking (`[CI-VERIFIED]` in `scenario-smoke`):

1. **Startup grace (`ready` within `30s`):** Launches `slowweb` and `monitor` with `SLOWWEB_NEVER_READY=false`, `SLOWWEB_STARTUP_DELAY_SECONDS=15`, and `TEST_CONTROL_ENABLED=true`. During the first 15 seconds, `slowweb` returns `503`, keeping `monitor` in `starting` (startup grace suppresses false `unhealthy` alerts). Once `slowweb` passes 15 seconds and returns `200`, `wait_for_log_event ready 30 0 slowweb` observes the JSONL `"event": "ready"` log line.
2. **Hard outage (`unhealthy` within `45s`):** Recreates `slowweb` and `monitor` with `SLOWWEB_NEVER_READY=true` and `SLOWWEB_STARTUP_DELAY_SECONDS=0`. After recording the current log line count (`baseline`), `wait_for_log_event unhealthy 45 "$baseline" slowweb` waits for consecutive failures to exhaust startup grace and emit `"event": "unhealthy"`.
3. **Recovery (`recovered` within `30s`):** Executes `docker compose exec -T monitor python -c ...` to send `POST http://slowweb:8081/control` with `{"ready": true}`. Because `monitor` already reached a healthy/unhealthy post-startup state, `wait_for_log_event recovered 30 "$baseline" slowweb` verifies the transition to `recovered`.
4. **Post-recovery outage (`unhealthy` within `45s`, no grace re-arm):** Sends `{"ready": false}` to `http://slowweb:8081/control`. Because `ever_healthy` is already `True`, startup grace is **never re-armed**—after the configured consecutive-failure threshold, `wait_for_log_event unhealthy 45 "$baseline" slowweb` confirms the target transitions back to `unhealthy`.

At exit, `trap 'restore_normal; docker compose down -v --remove-orphans ...' EXIT` restores default environment settings and removes containers and volumes.

## Docker Compose Smoke Tests, Public Overrides, Helm `kind`, and PostgreSQL Integration

Beyond `scenario_smoke.sh`, the repository runs three additional `[CI-VERIFIED]` smoke/integration gates in `.github/workflows/tests.yml`:

- **`compose-smoke`:** Runs `docker compose up -d --build`, polls `monitor` Docker health status for up to `60s` (`30` attempts × `2s`), and curls `http://127.0.0.1:9090/metrics` (`monitor_check_cycles_total`, `monitor_service_status`), `http://127.0.0.1:8088/health` (`"status":"ok"`), and `http://127.0.0.1:8088/api/status` (`"services"`), plus checks `monitor_started` and `service_check` in logs.
- **Public-target override ([`compose.public.yaml`](https://github.com/Attrivishal/server-health-check/blob/main/compose.public.yaml)):** Swaps `config/services.json` and `config/thresholds.json` for `services.public.json` and `thresholds.public.json` to monitor real public endpoints locally, rather than using external internet sites in CI smoke tests (which would introduce external flakiness).
- **`postgres-integration`:** Runs against a real `postgres:16-alpine` service container (and also available locally via `--profile postgres-integration` in `compose.yaml`), applies `migrations/001_init.sql`, and executes [`tests/test_postgres_integration.py`](https://github.com/Attrivishal/server-health-check/blob/main/tests/test_postgres_integration.py) to verify real SQL round-trips.
- **`helm-kind-smoke`:** Lints `deploy/helm/server-health-check`, loads the local Docker image into a `kind` Kubernetes cluster (`cluster_name: kind`), installs the chart with `--wait --timeout 120s`, port-forwards `svc/shc 18088:8088`, and verifies `/health`.

## What Smoke Tests Prove—and What They Do Not Prove

CI smoke tests prove that the Python monitor, Dockerfile, Compose stack, PostgreSQL 16 schema, and Helm chart work together on an ephemeral runner (`[CI-VERIFIED]`). They **do not** prove live AWS ECS/RDS deployment, real ALB HTTPS termination, or multi-AZ failover—those AWS components remain `[TERRAFORM SOURCE ONLY]` and `[NOT DEPLOYED]`.

## Production Incident: When Flaky Log Matching Masks a Real Regression

Suppose a developer edits `scenario_smoke.sh` and forgets to capture `baseline=$(docker compose logs --no-color monitor | wc -l)` before sending `{"ready": false}` in step 4. Because step 2 already logged an `"event": "unhealthy"` line earlier in the container's history, `wait_for_log_event` immediately matches the *old* line from step 2 and passes in 1 second—even if post-recovery outage detection is completely broken!

Using `tail -n +"$((baseline_lines + 1))"` in `wait_for_log_event` prevents stale log lines from satisfying later assertions, ensuring every state transition in `ready -> unhealthy -> recovered -> unhealthy` is genuinely observed after the fault is injected.

---

## 1. Chapter Summary
Deterministic fault injection and smoke testing validate end-to-end behavior across real containers and databases without relying on flaky external endpoints. `test_support/delayed_server.py` (`slowweb`) simulates startup delays, permanent `503` outages, and live `/control` state flips; `scripts/scenario_smoke.sh` proves `ready -> unhealthy -> recovered -> unhealthy` with baseline-sliced log assertions and bounded waits; and `tests.yml` adds `compose-smoke`, `postgres-integration`, and `helm-kind-smoke` (`[CI-VERIFIED]`), while live AWS deployment remains `[TERRAFORM SOURCE ONLY]` / `[NOT DEPLOYED]`.

## 2. Key Terms
- **Fault Injection:** Deliberately introducing controlled failures (delays, `503` responses, outages) to verify recovery and alerting logic.
- **Smoke Test:** Fast, bounded end-to-end check verifying that a built system boots and serves its core endpoints.
- **Bounded Wait:** A polling loop with a fixed maximum timeout that dumps diagnostics and fails cleanly if exceeded.
- **Log Baseline Slicing:** Counting existing log lines before injecting a new fault so assertions only match newly emitted events.

## 3. Architecture Decision
**Decision:** Isolate CI smoke tests against local `slowweb`, `web`, `redis`, `postgres:16-alpine`, and `kind` containers instead of external internet targets, and gate `slowweb`'s `/control` endpoint behind `TEST_CONTROL_ENABLED=true`.
**Why:** Eliminates external network flakiness in CI while ensuring test-control endpoints return `403` by default outside fault-injection runs.

## 4. Failure Model
- **`slowweb` never becomes ready within 30s:** `wait_for_log_event` times out, prints `docker compose ps` and the last 40 `monitor` log lines, exits `1`, and triggers `EXIT` cleanup.
- **Monitor `/health` or `/metrics` fails to bind:** `compose-smoke` fails either the 60s Docker `HEALTHCHECK` loop or the `curl -fsS` endpoint assertions.
- **`TEST_CONTROL_ENABLED` left `false`:** `POST /control` returns `403`, failing `scenario_smoke.sh` immediately on step 3.

## 5. Production Exercise
Run the full local Compose smoke and fault-injection scenario against your Docker daemon (requires Docker Compose v2):

```bash
bash scripts/scenario_smoke.sh
```

Observe the timestamped `ready`, `unhealthy`, `recovered`, and second `unhealthy` JSONL events printed by `wait_for_log_event`, followed by automatic teardown.

## 6. Interview Explanation
> *"To avoid flaky end-to-end tests against external websites, we built a controllable test target (`slowweb` in `test_support/delayed_server.py`) that supports startup delays, `NEVER_READY` outages, and a `TEST_CONTROL_ENABLED`-gated `/control` endpoint. Our `scripts/scenario_smoke.sh` script drives a real Docker Compose stack through `ready -> unhealthy -> recovered -> unhealthy`, slicing `monitor` JSONL logs from a pre-fault line baseline with bounded 30–45s waits. Alongside `compose-smoke`, `postgres-integration`, and `helm-kind-smoke`, this gives us CI-verified proof of the full state machine and persistence layers."*

## 7. Review Questions
1. Why does `scripts/scenario_smoke.sh` capture `baseline` line counts before waiting for `unhealthy` and `recovered`?
2. Why does `slowweb` return `403` on `POST /control` unless `TEST_CONTROL_ENABLED=true`?
3. Why does `compose.public.yaml` exist separately from `tests.yml`'s `compose-smoke` and `scenario-smoke` jobs?

## 8. Next Chapter Link
Next: **Chapter 31: Testing Strategy** (`31-testing-strategy.md`), where we examine the full 42-test suite across unit tests, state-machine edge cases, security/config validation, and PostgreSQL integration.

## 9. Sources and Evidence
- **Fault-injection server & scenario script:** [`test_support/delayed_server.py`](https://github.com/Attrivishal/server-health-check/blob/main/test_support/delayed_server.py), [`scripts/scenario_smoke.sh`](https://github.com/Attrivishal/server-health-check/blob/main/scripts/scenario_smoke.sh) `[IMPLEMENTED AND TESTED]` / `[CI-VERIFIED]`
- **Compose stack & public override:** [`compose.yaml`](https://github.com/Attrivishal/server-health-check/blob/main/compose.yaml), [`compose.public.yaml`](https://github.com/Attrivishal/server-health-check/blob/main/compose.public.yaml) `[IMPLEMENTED]`
- **CI smoke & integration jobs:** [`.github/workflows/tests.yml`](https://github.com/Attrivishal/server-health-check/blob/main/.github/workflows/tests.yml) (`compose-smoke`, `scenario-smoke`, `postgres-integration`, `helm-kind-smoke`), [`tests/test_postgres_integration.py`](https://github.com/Attrivishal/server-health-check/blob/main/tests/test_postgres_integration.py) `[CI-VERIFIED]`
- **AWS validation boundary:** Live AWS ECS/ALB/RDS deployment `[TERRAFORM SOURCE ONLY]` / `[NOT DEPLOYED]`.
