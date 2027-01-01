# Resume & Interview Guide

> **Truthfulness note:** All verified metrics below come from **local synthetic
> fault-injection testing**—not production traffic, real uptime SLAs, live AWS
> deployments, or observed GitHub Actions passes.

## Project Summary

Built and validated **Server Health Check**, a containerized noise-resistant
synthetic health and SLO monitoring prototype with concurrent HTTP/TCP probes,
startup-grace and post-recovery state semantics, SQLite and pooled PostgreSQL
persistence modes, Prometheus/Grafana observability configs, graceful `SIGTERM`
shutdown, DevSecOps CI workflow definitions, and hardened AWS ECS/RDS/ALB
Terraform source (not deployed).

## Truthful Resume Bullets (Cloud / DevOps / SRE)

- Engineered a containerized Python 3.12 synthetic health-monitoring service with
  concurrent HTTP/TCP probes, a 6-state lifecycle (`unknown`, `starting`,
  `healthy`, `degraded`, `suspect`, `unhealthy`), non-blocking background webhook
  retries with exponential backoff and cooldown deduplication, and one-hot
  Prometheus metrics (`monitor_service_status{service,status}`).
- Implemented dual persistence with local SQLite and fail-fast pooled PostgreSQL
  (`psycopg_pool.ConnectionPool`, verified import in container build) plus an
  idempotent schema migration runner (`src/migrate.py`); added event-driven
  graceful `SIGTERM`/`SIGINT` shutdown (`0.6s` container stop locally).
- Automated bounded fault-injection verification (`scripts/scenario_smoke.sh`)
  exercising `ready -> unhealthy -> recovered -> post-recovery unhealthy`
  transitions alongside `41` Python unit/integration tests (`40` passing, `1`
  PostgreSQL integration test opt-in), Prometheus SLO recording & multi-window
  burn-rate alert rules (`99.9%` target), and provisioned Grafana dashboards.
- Authored modular AWS Terraform (`infra/aws/`, `infra/bootstrap/`) for a 2-AZ
  VPC, ALB (TLS 1.3 + HTTP→HTTPS redirect), ECS Fargate with deployment circuit
  breaker, private encrypted RDS PostgreSQL 16 (`manage_master_user_password`,
  `rds.force_ssl = 1`), KMS-encrypted S3 remote state, and GitHub OIDC deploy
  workflows (`deploy-aws-oidc.yml`), validated with `terraform validate`,
  `tflint`, and `trivy` (`0` HIGH/CRITICAL findings), plus a hardened Helm chart
  (`deploy/helm/server-health-check`).

## Interview Questions & Strong Answers

### 1. What is alert fatigue, and how does this project reduce it?
Naive monitors fire an alert on the first failed probe, flooding on-call teams
during deploys and transient blips. This monitor combines **startup grace**,
**consecutive-failure thresholds** (`suspect` before `unhealthy`), **explicit
state transitions**, and **alert cooldown deduplication** (`ALERT_COOLDOWN_SECONDS`).

### 2. Why distinguish startup grace from post-recovery outages?
On first boot, an app may legitimately need 15s to warm up. Once `ever_healthy`
is `true`, the app has proven it can serve traffic—so a later outage must NOT
restart the grace timer. It goes straight to normal failure counting (`suspect`
→ `unhealthy`).

### 3. How does `ready` differ from `recovered`?
`ready` fires once when a service transitions from never-healthy to healthy.
`recovered` fires when a previously healthy service returns from `suspect`,
`unhealthy`, or `degraded` back to `healthy` and resets `consecutive_failures`.

### 4. Why track probe freshness (`monitor_probe_freshness_seconds`)?
A silent monitor looks just like a green monitor if you only alert on failures.
Freshness exposes "how many seconds since the last check completed" so you can
detect a stuck thread or crashed monitor.

### 5. How is silent latency degradation separated from availability failure?
A `200 OK` that exceeds `max_latency_ms` succeeds at the protocol level and is
classified as `degraded` (not `unhealthy`). Timeouts and wrong HTTP codes are
availability failures that increment `consecutive_failures`.

### 6. Why add `psycopg_pool.ConnectionPool` instead of opening a connection per write?
Opening a new TCP/TLS/authenticated Postgres connection on every check adds
latency and risks exhausting DB connections as target counts grow. A bounded pool
(`min_size`/`max_size`) reuses connections safely with `with pool.connection()`
transaction handling and closes cleanly on shutdown.

### 7. Why is graceful shutdown important on ECS Fargate?
When ECS replaces a task, it sends `SIGTERM` before forcing `SIGKILL`. Using a
`threading.Event`-backed `ShutdownController` wakes the monitor immediately
(`0.6s` vs. waiting up to `9s`), finishes in-flight probes, stops HTTP servers,
drains the DB pool, and logs `monitor_stopped`.

### 8. How do you roll back a bad release safely?
Because ECR uses `image_tag_mutability = "IMMUTABLE"`, every build has a unique
tag (`sha-...` / `v*`). Rollback means pinning the previous verified immutable
image tag and checking database migration compatibility before reverting code.

### 9. What breaks first at scale, and what are the trade-offs?
- **Single-process thread pool & in-memory latency slices:** For thousands of
  targets, split probing across stateless workers with a queue and move
  percentile aggregation to Prometheus histograms/Mimir.
- **Best-effort webhooks:** Move alert dispatch to an SQS/SNS outbox with retry
  and dead-letter queues for durability.
- **Basic Auth on `/api/status`:** Replace with OIDC/SSO behind an identity-aware
  proxy or API gateway.
- **Kubernetes / Helm:** A hardened Helm chart (`deploy/helm/server-health-check`)
  and `kind` CI smoke-test job are included for container orchestration portability,
  while AWS ECS Fargate remains the primary cloud target.
