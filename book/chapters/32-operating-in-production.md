# Chapter 32: Operating the System in Production

Shipping code is only the beginning of reliability. In production, containers restart, disks or connection pools fill up, upstream DNS or TLS certificates expire, and alert webhooks fail during the exact outage they are meant to report. **Production operations** is the discipline of observing live telemetry, diagnosing root causes with repeatable runbooks, recovering safely without losing evidence, and learning from incidents through blameless postmortems.

This chapter brings together the runtime, observability, and deployment mechanisms of `server-health-check` into an operational playbook—distinguishing local/Docker Compose runtime operations (`[IMPLEMENTED]`) from source-only AWS ECS/ALB/RDS operations (`[TERRAFORM SOURCE ONLY]` / `[NOT DEPLOYED]`).

## Day-2 Observability Surfaces: `/health`, `/api/status`, `/metrics`, Grafana, and Statuspage

When an incident starts, operators rely on five complementary telemetry surfaces:

1. **`GET /health` (port `8088`):** Returns `{"status": "ok"}` when the `DedicatedServer` HTTP thread is alive. Used by Kubernetes liveness/readiness probes (`deploy/helm/server-health-check`) and planned for ALB target-group health checks (`[TERRAFORM SOURCE ONLY]` / `[NOT DEPLOYED]`). Notice that `/health` proves the web server responds, *not* that probe cycles are fresh—Docker and ECS use the `/tmp/monitor-heartbeat` file mtime check (`< 30s`) for monitor-loop liveness.
2. **`GET /api/status` & Statuspage `/` (port `8088`):** Returns sanitized service targets, current states (`starting`, `healthy`, `degraded`, `suspect`, `unhealthy`), p50/p95/p99/latest latency, uptime bars, and recent check/transition history from SQLite or PostgreSQL. The browser console (`src/status_ui.py`) polls `/api/status`, highlights active incidents, and displays a stale-telemetry banner if probes stop advancing.
3. **`GET /metrics` (port `9090`):** Exposes Prometheus time series including `monitor_check_cycles_total`, `monitor_service_status`, `monitor_probe_freshness_seconds`, `monitor_probe_latency_ms_{avg,p50,p95,p99}`, and `monitor_alerts_sent_total`.
4. **Grafana (`compose.yaml` `--profile observability`, port `3000`):** Visualizes historical trends across Prometheus scrape windows so operators can correlate latency spikes (`ServiceDegraded`) with outages (`ServiceUnhealthy`).
5. **Prometheus Alert Rules (`observability/prometheus/alerts.yml`):** Fires `MonitorStale` (`monitor_probe_freshness_seconds > 30` for `30s`), `ServiceUnhealthy` (`for: 15s`), `ServiceDegraded` (`for: 1m`), and `AlertDeliveryFailed` (`increase(monitor_alerts_sent_total{outcome="failed"}[5m]) > 0`).

## Incident Diagnosis Runbook: Triage by Symptom

Operators should follow a structured triage sequence rather than guessing:

| Symptom | First Check | Likely Root Cause | Immediate Action |
| --- | --- | --- | --- |
| `MonitorStale` firing or stale banner on `/` | `docker compose ps`, `/tmp/monitor-heartbeat`, `monitor` JSONL logs | Probe worker deadlock, DB pool exhaustion, or container OOM/restart loop | Inspect JSONL logs for DB/timeout errors; restart `monitor` if wedged; preserve logs first |
| `ServiceUnhealthy` on one target | Statuspage Inspector (`curl`/`nc` command), target logs | Target down, DNS failure, TLS cert expired, or firewall/SG block | Verify target directly from monitor network; check recent target deploy or DNS/TLS |
| `ServiceUnhealthy` on *all* targets | DNS resolver, egress network, or `monitor` host connectivity | Shared DNS outage, NAT/egress failure, or local network partition | Check `1.1.1.1:443` / internal DNS; do not restart targets blindly |
| `ServiceDegraded` firing | Grafana latency panel + `/api/status` p95/p99 | Target CPU/DB saturation or slow downstream dependency | Inspect target resource usage and `max_latency_ms` threshold |
| `AlertDeliveryFailed` firing | `monitor` JSONL logs for webhook HTTP status/exception | Webhook receiver down, rate-limited, or wrong `ALERT_WEBHOOK_URL` | Fix webhook endpoint; rely on Prometheus/Grafana until webhooks recover |
| Container fails startup (`exit 1`) | Container logs (`monitor` or ECS CloudWatch `/ecs/<name>`) | `PostgresHistoryStore` unreachable, schema missing (`_verify_schema`), or missing `STATUS_AUTH_*` | Verify DB reachability and run `python -m src.migrate` before starting app |

## Container Lifecycle, PostgreSQL Pools, and AWS Failure Modes

- **Docker & ECS restarts:** When `monitor` receives `SIGTERM`, `ShutdownController` stops the probe loop, closes both HTTP servers (`8088`, `9090`), and closes the SQLite or `psycopg_pool.ConnectionPool` (`min_size=1`, `max_size=4`). If `monitor` crashes or restarts (`restart: unless-stopped` in Compose; `deployment_circuit_breaker` in ECS `[TERRAFORM SOURCE ONLY]`), in-memory `ServiceState` resets to `starting` (re-arming startup grace), while persisted check/transition history survives in the `monitor-data` volume or PostgreSQL.
- **PostgreSQL pool exhaustion & RDS health (`[TERRAFORM SOURCE ONLY]` / `[NOT DEPLOYED]`):** Because `PostgresHistoryStore` bounds connections (`max_size=4`, `timeout=5.0`), a stalled RDS instance or security-group mismatch causes pool timeouts and DB write errors, failing fast at startup if `_verify_schema` cannot reach PostgreSQL.
- **ALB, DNS, and TLS failures (`[TERRAFORM SOURCE ONLY]` / `[NOT DEPLOYED]`):** In `infra/aws/`, the ALB terminates HTTPS (`TLS 1.3`) and forwards to private ECS tasks. Expired ACM certificates, misconfigured Route53/DNS records, or failing `/health` target checks return `502`/`503` at the edge even while ECS containers run locally.
- **Rollback & migration limits:** Rolling back application code is fast—redeploy the previous immutable `sha-<12>` container image (or let ECS's circuit breaker roll back automatically `[TERRAFORM SOURCE ONLY]`). Rolling back **database schemas** is *not* automatic: `migrations/001_init.sql` is forward-only (`CREATE TABLE IF NOT EXISTS`). Destructive schema changes in future migrations require backward-compatible expand-and-contract steps and pre-change RDS/SQLite backups.

## Evidence Preservation and Blameless Postmortems

During an outage, operators are tempted to run `docker compose down -v` or force-recreate containers immediately—which **destroys** container logs and SQLite volumes before root cause is captured. Always capture evidence *first*:

1. Save `docker compose ps` and `docker compose logs --no-color monitor > incident-monitor.log` (or export CloudWatch Logs `/ecs/<name>` in AWS `[TERRAFORM SOURCE ONLY]`).
2. Snapshot `/api/status` JSON and Prometheus `/metrics` output.
3. Restore service stability (restart, scale, or roll back to the previous `sha-*` image).
4. Hold a **blameless postmortem** focused on system gaps—timeline, detection latency, missing alerts, runbook gaps, and concrete action items—rather than blaming individual operators.

## Production Incident: Silent `MonitorStale` During a Webhook Outage

At 02:14 UTC, `monitor` loses connectivity to PostgreSQL during an unannounced maintenance window. Because `PostgresHistoryStore` writes block up to `timeout=5.0` seconds per worker, probe cycles slow down and `monitor_probe_freshness_seconds` climbs past `30` seconds.

1. **Detection:** Prometheus fires `MonitorStale` (`severity: critical`). Meanwhile, `AlertDeliveryFailed` also fires because the external webhook receiver is experiencing an unrelated TLS certificate expiry.
2. **Response:** The on-call operator checks `monitor` JSONL logs (`docker compose logs --no-color monitor` locally, or CloudWatch `/ecs/<name>` in AWS `[TERRAFORM SOURCE ONLY]`), spots `PoolTimeout` errors, and preserves the logs before restarting `monitor` once PostgreSQL maintenance finishes.
3. **Postmortem action:** Add a second independent alert channel (Prometheus Alertmanager / PagerDuty `[FUTURE IMPROVEMENT]`) so a single broken webhook never blinds outage notifications.

---

## 1. Chapter Summary
Operating `server-health-check` in production requires combining `/health`, `/api/status`, `/metrics`, Grafana, Prometheus alerts (`MonitorStale`, `ServiceUnhealthy`, `ServiceDegraded`, `AlertDeliveryFailed`), and JSONL logs into disciplined triage runbooks. Operators preserve evidence before restarting containers, roll back immutable `sha-*` images rather than relying on destructive schema rollbacks, and conduct blameless postmortems. Local Compose/runtime operations are `[IMPLEMENTED]`, while AWS ALB/ECS/RDS/CloudWatch operations remain `[TERRAFORM SOURCE ONLY]` and `[NOT DEPLOYED]`.

## 2. Key Terms
- **Runbook:** A step-by-step operational procedure mapping a specific alert or symptom to diagnostic checks and safe remediation.
- **Evidence Preservation:** Capturing logs, metrics, and status snapshots *before* restarting or destroying failing containers.
- **Forward-Only Migration:** A schema change (`001_init.sql`) without an automated down-migration, requiring backups and backward-compatible rollouts.
- **Blameless Postmortem:** A post-incident review examining system, tooling, and process failures without punishing individuals.

## 3. Architecture Decision
**Decision:** Separate `/health` (HTTP server liveness) from `/tmp/monitor-heartbeat` (probe-loop freshness) and enforce fail-fast startup when PostgreSQL or `STATUS_AUTH_*` is misconfigured.
**Why:** Prevents silent zombie monitors that answer `/health` with `200 OK` while the background probe loop is deadlocked, and surfaces DB/auth misconfigurations immediately on boot.

## 4. Failure Model
- **Probe loop stalls while HTTP server stays up:** `/health` stays `200`, but `/tmp/monitor-heartbeat` ages past `30s` (triggering Docker/ECS container restart) and `MonitorStale` fires.
- **PostgreSQL unreachable at startup:** `PostgresHistoryStore` fails fast (`exit 1`) rather than silently falling back to ephemeral SQLite.
- **Image deploy breaks runtime:** Immutable `sha-<12>` tags allow instant rollback to the prior image; ECS `deployment_circuit_breaker` automates rollback in AWS (`[TERRAFORM SOURCE ONLY]`).

## 5. Production Exercise
Run this read-only diagnostic bundle against a running local Compose stack (`docker compose up -d`) to practice evidence preservation before any restart:

```bash
docker compose ps && curl -fsS http://127.0.0.1:8088/health && curl -fsS http://127.0.0.1:9090/metrics | grep -E 'monitor_check_cycles_total|monitor_probe_freshness_seconds' && docker compose logs --no-color --tail=20 monitor
```

## 6. Interview Explanation
> *"In production, we separate web-server liveness (`/health`) from probe-loop freshness (`/tmp/monitor-heartbeat` and `monitor_probe_freshness_seconds` driving `MonitorStale`). During an incident, we preserve evidence first—capturing JSONL logs, `/api/status`, and `/metrics`—then diagnose whether the fault is a single target (`ServiceUnhealthy`/`ServiceDegraded`), monitor/DB saturation (`PostgresHistoryStore` pool timeouts), or alert delivery (`AlertDeliveryFailed`). Application rollbacks use immutable `sha-*` images with ECS circuit breakers, while database schemas stay forward-only."*

## 7. Review Questions
1. Why is `/health` returning `200 OK` insufficient on its own to prove the monitor is actively probing targets?
2. Why should an operator capture `docker compose logs` and `/api/status` *before* running `docker compose down -v` during an outage?
3. Why can an application container image be rolled back cleanly to a previous `sha-*` tag, whereas a database schema migration cannot always be rolled back automatically?

## 8. Next Chapter Link
Next: **Chapter 33: Scaling Beyond Ten Services** (`33-scaling-beyond-ten-services.md`), where we analyze bottlenecks at 100, 1,000, and 10,000 targets—covering thread pools, database write amplification, Prometheus cardinality, and horizontal sharding.

## 9. Sources and Evidence
- **Runtime endpoints, heartbeat, & shutdown:** [`src/health_monitor.py`](https://github.com/Attrivishal/server-health-check/blob/main/src/health_monitor.py), [`src/status_ui.py`](https://github.com/Attrivishal/server-health-check/blob/main/src/status_ui.py) `[IMPLEMENTED]`
- **Prometheus alert rules & Compose stack:** [`observability/prometheus/alerts.yml`](https://github.com/Attrivishal/server-health-check/blob/main/observability/prometheus/alerts.yml), [`compose.yaml`](https://github.com/Attrivishal/server-health-check/blob/main/compose.yaml) `[IMPLEMENTED]`
- **Forward-only schema migration:** [`migrations/001_init.sql`](https://github.com/Attrivishal/server-health-check/blob/main/migrations/001_init.sql), [`src/migrate.py`](https://github.com/Attrivishal/server-health-check/blob/main/src/migrate.py) `[IMPLEMENTED AND TESTED]`
- **ECS task health check, circuit breaker, CloudWatch, ALB, RDS:** [`infra/aws/ecs.tf`](https://github.com/Attrivishal/server-health-check/blob/main/infra/aws/ecs.tf), [`.github/workflows/deploy-aws-oidc.yml`](https://github.com/Attrivishal/server-health-check/blob/main/.github/workflows/deploy-aws-oidc.yml) `[TERRAFORM SOURCE ONLY]` / `[NOT DEPLOYED]`
- **Future alerting redundancy:** Alertmanager / multi-channel paging `[FUTURE IMPROVEMENT]`.
