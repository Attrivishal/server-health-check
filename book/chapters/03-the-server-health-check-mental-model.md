# Chapter 3: The Server Health Check Mental Model

Before diving into individual Python classes, SQL schemas, or Terraform resources, it helps to hold a single, clear picture of the entire system in your head. **Server Health Check** is easiest to understand as a pipeline with a steady heartbeat: every nine seconds, a central monitoring process reads its target list, tests each target concurrently, updates each service's state, and fans the results out to storage, logs, Prometheus metrics, webhook alerts, and a live web console. This chapter builds that end-to-end mental model.

## The Big Picture: Four Layers of the System

The repository separates responsibilities into four distinct layers:

1. **Core Monitor Runtime (`[IMPLEMENTED AND TESTED]`):** A Python 3.12 process (`src/health_monitor.py`) that loads configuration, executes concurrent HTTP and TCP probes, runs the six-state lifecycle engine, writes JSONL logs and database history, dispatches optional webhook alerts, and serves two dedicated HTTP ports (`:8088` for the Statuspage UI and `/api/status`, `:9090` for `/metrics`).
2. **Local Packaging & Observability (`[IMPLEMENTED AND TESTED]` / `[CI-VERIFIED]`):** A non-root Docker container (`Dockerfile`) orchestrated by Docker Compose (`compose.yaml`) alongside local test targets (`web`, `redis`, `slowweb`), an optional public-endpoint override (`compose.public.yaml`), and an optional `--profile observability` stack running Prometheus and Grafana.
3. **Kubernetes Portability (`[CI-VERIFIED]`):** A hardened Helm chart (`deploy/helm/server-health-check/`) verified in CI by deploying into an ephemeral `kind` cluster and curling `/health`.
4. **AWS Cloud Target (`[TERRAFORM SOURCE ONLY]` / `[NOT DEPLOYED]`):** Modular Terraform (`infra/bootstrap/` and `infra/aws/`) plus a manual GitHub Actions OIDC deployment workflow (`deploy-aws-oidc.yml`) describing how the same container would run on ECS Fargate behind an HTTPS ALB backed by private encrypted RDS PostgreSQL 16.

```text
+--------------------+        +---------------------------------------------------+
| config/            |        | src/health_monitor.py (Container UID 10001)       |
|  - services.json   |------->|  1. ThreadPoolExecutor: HTTP & TCP probes (2s)    |
|  - thresholds.json |        |  2. evaluate_result(): 6-state machine            |
+--------------------+        |  3. Fan-out: Metrics, DB, JSONL, Background Alert |
                              +----+---------------+----------------+-------------+
                                   |               |                |
               +-------------------+               |                +------------------+
               v                                   v                                   v
  +-------------------------+         +-------------------------+         +------------------------+
  | Persistence             |         | :8088 DedicatedServer   |         | :9090 DedicatedServer  |
  | - Local: SQLite         |         | - GET / (status_ui.py)  |         | - GET /metrics         |
  | - Cloud: Postgres 16    |         | - GET /api/status       |         | - GET /health          |
  |   (psycopg_pool)        |         | - GET /health           |         +-----------+------------+
  +-------------------------+         +-------------------------+                     |
                                                                                      v
  +-------------------------+         +-------------------------+         +------------------------+
  | Webhook Receiver        |<--------| Background Alert Pool   |         | Prometheus (:9091)     |
  | (Optional HTTP POST)    |         | (3 retries + cooldown)  |         | alerts.yml + slo_rules |
  +-------------------------+         +-------------------------+         +-----------+------------+
                                                                                      |
                                                                                      v
                                                                          +------------------------+
                                                                          | Grafana (:3000)        |
                                                                          | Provisioned Dashboard  |
                                                                          +------------------------+

Delivery & Cloud Targets:
  - Docker Compose: [IMPLEMENTED AND TESTED] / [CI-VERIFIED]
  - Helm + kind:    [CI-VERIFIED]
  - AWS Terraform:  [TERRAFORM SOURCE ONLY] / [NOT DEPLOYED]
```

## The Complete 9-Second Monitoring Cycle

Every cycle in `run_monitor()` ([`src/health_monitor.py`](https://github.com/Attrivishal/server-health-check/blob/main/src/health_monitor.py#L996-L1077)) follows the same deterministic sequence driven by `check_interval_seconds: 9` in [`config/thresholds.json`](https://github.com/Attrivishal/server-health-check/blob/main/config/thresholds.json):

1. **Record cycle start:** The loop captures `cycle_started = time.monotonic()`.
2. **Submit all probes in parallel:** Every configured service is submitted to a `ThreadPoolExecutor` (`check_service`) with `timeout_seconds: 2`.
3. **Collect and evaluate results:** As futures finish, each `CheckResult` is passed to `evaluate_result()`, producing an updated `ServiceState` and an optional transition event (`starting`, `ready`, `degraded`, `suspect`, `unhealthy`, or `recovered`).
4. **Fan out telemetry and persistence:** Each check updates in-memory `Metrics`, writes a row to `HistoryStore` (SQLite) or `PostgresHistoryStore` (PostgreSQL), and appends a JSON line via `JsonlLogger`.
5. **Dispatch transition alerts asynchronously:** If a transition is `unhealthy`, `ready`, or `recovered` and `ALERT_WEBHOOK_URL` is configured, `dispatch_alert()` submits webhook delivery to a separate background thread pool so retries never stall the 9-second loop.
6. **Update liveness and wait:** `metrics.record_cycle()` increments `monitor_check_cycles_total`, `update_heartbeat()` touches `/tmp/monitor-heartbeat` (checked by Docker `HEALTHCHECK`), and `shutdown.wait(max(0.0, 9.0 - elapsed))` sleeps until the next cycle—waking immediately if `SIGTERM` or `SIGINT` arrives.

## Tracing One HTTP Probe End to End (`web`)

Follow the `web` service defined in [`config/services.json`](https://github.com/Attrivishal/server-health-check/blob/main/config/services.json#L3-L10):

1. **Configuration:** `load_configuration()` parses `name: "web"`, `type: "http"`, `url: "http://web:80/"`, `expected_status: 200`, `max_latency_ms: 1500`, and `startup_grace_seconds: 15`.
2. **Probe Execution:** `check_service()` issues an HTTP `GET` to `http://web:80/` with a 2-second timeout. Nginx replies `HTTP 200` in ~`3 ms`, returning `CheckResult(ok=True, latency_ms=3.0, detail="HTTP 200; expected 200")`.
3. **State Evaluation:** On the first success, `evaluate_result()` sets `ever_healthy=True`, `consecutive_failures=0`, `status="healthy"`, and emits transition `"ready"`.
4. **Persistence:** `history.record_check()` and `history.record_transition()` insert rows into SQLite (`checks` and `transitions` tables) or PostgreSQL (`migrations/001_init.sql`).
5. **Metrics:** `metrics.record_check()` updates `monitor_checks_total{service="web",status="healthy"}`, sets `monitor_service_status{service="web",status="healthy"}` to `1` (and the other 5 statuses to `0`), updates `monitor_probe_freshness_seconds`, and appends latency to the rolling window. Prometheus scrapes `:9090/metrics` every `5s` (`observability/prometheus/prometheus.yml`).
6. **API & Statuspage UI:** When an operator opens `:8088/`, the browser loads `src/status_ui.py` and polls `GET /api/status` every `5s`. `DedicatedServer` returns live `services["web"]` state, sanitized target (`http://web:80/`), `thresholds`, and recent `history`, which the browser renders as a green tick bar, latency budget bar, and `healthy` badge.

## Tracing One TCP Probe End to End (`redis`)

Now trace the `redis` service in [`config/services.json`](https://github.com/Attrivishal/server-health-check/blob/main/config/services.json#L11-L18):

1. **Configuration:** `name: "redis"`, `type: "tcp"`, `host: "redis"`, `port: 6379`, `max_latency_ms: 500`, `startup_grace_seconds: 15`.
2. **Probe Execution:** Instead of HTTP, `check_service()` calls `socket.create_connection(("redis", 6379), timeout=2.0)`. Once the TCP three-way handshake succeeds, the socket closes immediately and returns `CheckResult(ok=True, latency_ms=1.5, detail="TCP connection established to redis:6379")`.
3. **State, Storage, Metrics, UI:** From `evaluate_result()` onward, the TCP probe follows the **exact same pipeline** as `web`—updating `ServiceState`, writing to SQLite/PostgreSQL (`checks` table), exporting `monitor_service_status{service="redis",...}` on `:9090/metrics`, and appearing in `/api/status` with a `TCP` tag and `nc -zv redis 6379` diagnostic command in the UI.

## Runtime vs. Kubernetes vs. AWS vs. Future Scale

| Layer | Role in This Repository | Status |
|---|---|---|
| **Python Monitor + Compose** | Core probing, state machine, SQLite/Postgres, Prometheus/Grafana, Status UI | `[IMPLEMENTED AND TESTED]` / `[CI-VERIFIED]` |
| **Helm Chart (`deploy/helm/`)** | Portable Kubernetes Deployment, Service, ConfigMap, security contexts | `[CI-VERIFIED]` (linted & deployed to `kind` in CI) |
| **AWS Terraform (`infra/`)** | 2-AZ VPC, TLS 1.3 ALB, private ECS Fargate, encrypted RDS PG16, KMS S3 + OIDC | `[TERRAFORM SOURCE ONLY]` / `[NOT DEPLOYED]` |
| **10,000+ Target Sharding / SQS** | Worker partitioning, SQS/DLQ alert outbox, enterprise OIDC/SSO | `[FUTURE IMPROVEMENT]` |

## Production Scenario: Watching a Fault Ripple Through Every Layer

Suppose `slowweb` begins returning `HTTP 503` after previously being healthy. In cycle 1, `check_service()` receives `503` (`ok=False`); because `ever_healthy` is already `true`, `evaluate_result()` skips startup grace and moves `slowweb` to `suspect` (`consecutive_failures=1`). Nine seconds later in cycle 2, `503` occurs again: `consecutive_failures` reaches `2` (`max_consecutive_failures`), transitioning `slowweb` to `unhealthy`. Within milliseconds, SQLite/PostgreSQL records the `unhealthy` transition, `dispatch_alert()` posts a webhook in the background, `:9090/metrics` flips `monitor_service_status{service="slowweb",status="unhealthy"}` to `1`, and the browser polling `:8088/api/status` surfaces the red **Active Incidents & Diagnostics** panel with a copyable `curl` command.

---

## 1. Chapter Summary
**Server Health Check** follows a clean fan-out architecture: configuration enters `run_monitor()`, concurrent HTTP and TCP probes feed `evaluate_result()`, and every outcome updates in-memory Prometheus metrics, SQLite/PostgreSQL history, JSONL logs, background webhook alerts, and the `/api/status` Statuspage UI. Docker Compose and Helm/`kind` verify the runtime and Kubernetes packaging, while AWS Terraform remains `[TERRAFORM SOURCE ONLY]` and `[NOT DEPLOYED]`.

## 2. Key Terms
- **Probe Cycle:** One complete iteration of submitting all target checks, evaluating states, recording outputs, and waiting the remaining interval.
- **DedicatedServer:** The stdlib HTTP server class in `src/health_monitor.py` serving `:8088` (UI/API) and `:9090` (`/metrics`).
- **Fan-Out:** Distributing one probe result to multiple independent outputs (metrics, database, logs, alerts).
- **Source-Only Infrastructure:** Terraform and OIDC deployment definitions validated statically (`fmt`, `validate`, `tflint`, `trivy`, `checkov`) without live cloud execution.

## 3. Architecture Decision
**Decision:** Run probing, state evaluation, metrics exposition, and `/api/status` inside a single lightweight container with two dedicated ports (`8088` and `9090`), while decoupling durable history into SQLite or PostgreSQL.
**Why:** Separates operator UI traffic (`8088`) from Prometheus scraping (`9090`) so each can have independent Basic Auth, while keeping local operation simple and cloud storage durable.

## 4. Failure Model
- **Target failure:** Captured by `check_service()` and smoothed by `evaluate_result()` (`suspect` → `unhealthy`).
- **Webhook failure:** Retried in a separate `ThreadPoolExecutor` so slow webhooks do not delay the 9-second probe loop.
- **Cloud DB failure:** `PostgresHistoryStore` fails startup fast rather than silently falling back to SQLite.

## 5. Production Exercise
Trace `slowweb` in [`config/services.json`](https://github.com/Attrivishal/server-health-check/blob/main/config/services.json#L19-L26) and [`scripts/scenario_smoke.sh`](https://github.com/Attrivishal/server-health-check/blob/main/scripts/scenario_smoke.sh):
1. Read `scripts/scenario_smoke.sh` (L34–L50) and list the exact 4 events the script waits for (`ready` → `unhealthy` → `recovered` → `unhealthy`).
2. Run `bash scripts/scenario_smoke.sh` locally (requires Docker) and observe each JSONL event printed to stdout.

## 6. Interview Explanation
> *"The monitor runs a 9-second loop that dispatches HTTP and TCP checks concurrently via `ThreadPoolExecutor`, evaluates each result through a 6-state machine with one-time startup grace, and fans outcomes out to SQLite or pooled PostgreSQL, JSONL logs, background webhook retries, Prometheus `/metrics` on port 9090, and a live Statuspage UI on `/api/status` port 8088. Docker Compose and Helm/`kind` are verified in CI, while AWS ECS/RDS/ALB Terraform is source-only and not yet live-deployed."*

## 7. Review Questions
1. Why does `run_monitor()` use two separate `DedicatedServer` ports (`8088` and `9090`)?
2. At what exact point in the 9-second cycle do HTTP (`web`) and TCP (`redis`) probes begin using the same downstream code path?
3. Which parts of the repository are `[CI-VERIFIED]` versus `[TERRAFORM SOURCE ONLY]`?

## 8. Next Chapter Link
Next: **Chapter 4: Python as the Runtime** (`04-python-as-the-runtime.md`), where we examine why Python 3.12 and its standard library were chosen, how configuration and environment variables are parsed, and how the container runs as non-root `UID 10001`.

## 9. Sources and Evidence
- **Core loop, probes, state, metrics, API, and shutdown:** [`src/health_monitor.py`](https://github.com/Attrivishal/server-health-check/blob/main/src/health_monitor.py) (`load_configuration`, `check_service`, `evaluate_result`, `Metrics`, `HistoryStore`, `PostgresHistoryStore`, `DedicatedServer`, `dispatch_alert`, `run_monitor`) `[IMPLEMENTED AND TESTED]`
- **Operator console:** [`src/status_ui.py`](https://github.com/Attrivishal/server-health-check/blob/main/src/status_ui.py) `[IMPLEMENTED AND TESTED]`
- **Configs & Compose:** [`config/services.json`](https://github.com/Attrivishal/server-health-check/blob/main/config/services.json), [`config/thresholds.json`](https://github.com/Attrivishal/server-health-check/blob/main/config/thresholds.json), [`compose.yaml`](https://github.com/Attrivishal/server-health-check/blob/main/compose.yaml), [`compose.public.yaml`](https://github.com/Attrivishal/server-health-check/blob/main/compose.public.yaml) `[IMPLEMENTED AND TESTED]`
- **Fault-injection & CI evidence:** [`scripts/scenario_smoke.sh`](https://github.com/Attrivishal/server-health-check/blob/main/scripts/scenario_smoke.sh), [`.github/workflows/tests.yml`](https://github.com/Attrivishal/server-health-check/blob/main/.github/workflows/tests.yml) (run `53267281225`) `[CI-VERIFIED]`
- **Kubernetes chart:** [`deploy/helm/server-health-check/`](https://github.com/Attrivishal/server-health-check/tree/main/deploy/helm/server-health-check) `[CI-VERIFIED]` (via `helm-kind-smoke`)
- **AWS infrastructure:** [`infra/aws/`](https://github.com/Attrivishal/server-health-check/tree/main/infra/aws), [`infra/bootstrap/`](https://github.com/Attrivishal/server-health-check/tree/main/infra/bootstrap), [`.github/workflows/deploy-aws-oidc.yml`](https://github.com/Attrivishal/server-health-check/blob/main/.github/workflows/deploy-aws-oidc.yml) `[TERRAFORM SOURCE ONLY]` / `[NOT DEPLOYED]`
- **Not verified:** Live AWS execution, `promtool test rules` on `slo_rules.yml`, and visual Grafana browser screenshots.
