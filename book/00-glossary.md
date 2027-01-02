# Glossary of Technical Terms

This glossary defines key operational, application, observability, container, IaC, and DevSecOps terms used throughout the manuscript.

- **Alert Hysteresis:** Requiring multiple consecutive failures (`max_consecutive_failures`) before transitioning to `unhealthy`, suppressing single-packet transient noise.
- **Alert Outbox / DLQ:** A durable queue pattern (such as Amazon SQS with a Dead-Letter Queue) that decouples alert retries from probe loops (`[FUTURE IMPROVEMENT]`).
- **Availability:** The proportion of time or probes during which a service responds successfully within expected functional and latency bounds.
- **Backpressure:** Slowing or bounding upstream work when downstream storage or alert delivery saturates.
- **Blameless Postmortem:** A post-incident review examining system, tooling, and process gaps without blaming individual operators.
- **Bounded Wait:** A polling loop with a fixed maximum timeout that dumps diagnostics and fails cleanly if exceeded (used in `scripts/scenario_smoke.sh` and `.github/workflows/tests.yml`).
- **Burn Rate:** How fast a service consumes its error budget relative to a 30-day SLO window (`14.4x` critical fast burn and `6x` warning slow burn in `observability/prometheus/slo_rules.yml`).
- **Checkov:** Policy-as-code scanner evaluating Terraform files in `infra/aws/` and `infra/bootstrap/` (`--soft-fail` in `.github/workflows/tests.yml`).
- **CodeQL:** Semantic Static Application Security Testing (SAST) engine scanning `python` and `actions` in `.github/workflows/codeql.yml`.
- **Connection Pool (`psycopg_pool.ConnectionPool`):** A bounded set of reusable PostgreSQL connections (`min_size=1`, `max_size=4`, `timeout=5.0`) preventing per-check TCP/TLS handshake overhead.
- **Constant-Time Comparison (`hmac.compare_digest`):** String comparison taking uniform time regardless of where characters differ, preventing timing side-channel attacks on Basic Auth credentials.
- **DedicatedServer:** The `ThreadingHTTPServer` wrapper in `src/health_monitor.py` serving `/metrics` (`9090`) and `/`, `/health`, and `/api/status` (`8088`).
- **Deployment Circuit Breaker:** An ECS Fargate setting (`[TERRAFORM SOURCE ONLY]`) that automatically rolls back a failing deployment if new tasks fail health checks.
- **Error Budget:** The allowable fraction of failed probes under an SLO ($1 - 0.999 = 0.001$, or $0.1\%$ over 30 days).
- **Fail-Fast Startup:** Refusing to start when required production dependencies are missing or misconfigured (for example, `PostgresHistoryStore` rejecting silent SQLite fallback).
- **Fault Injection:** Deliberately introducing controlled failures (startup delays and `503` outages via `slowweb`) to verify state transitions.
- **Forward-Only Migration:** A schema change (`migrations/001_init.sql`) executed via `src/migrate.py` without an automated down-migration.
- **GitHub OIDC (`AssumeRoleWithWebIdentity`):** Keyless authentication allowing GitHub Actions to obtain short-lived AWS credentials without storing static `AWS_ACCESS_KEY_ID` secrets (`[TERRAFORM SOURCE ONLY]`).
- **Immutable Image Tag:** An ECR repository policy and `sha-<12>` tagging scheme ensuring deployed container tags cannot be overwritten silently.
- **JsonlLogger:** Structured UTC JSON Lines logger in `src/health_monitor.py` writing flushed events to `stdout` and `LOG_FILE`.
- **Metric Cardinality:** Total unique time series created by metric names multiplied by label combinations.
- **One-Hot Encoding (`monitor_service_status`):** Exposing six boolean gauges (`unknown`, `starting`, `healthy`, `degraded`, `suspect`, `unhealthy`) where exactly one equals `1` and five equal `0`.
- **Probe Freshness (`monitor_probe_freshness_seconds`):** Seconds elapsed since a target's last completed probe; values `> 30` for `30s` trigger `MonitorStale`.
- **Read-Only Root Filesystem:** Container hardening (`readOnlyRootFilesystem: true` in Helm and ECS Terraform) restricting writes to an explicit `/tmp` mount.
- **SARIF (Static Analysis Results Interchange Format):** Standardized JSON report format uploaded by Trivy container and Terraform scans in CI.
- **SBOM (Software Bill of Materials):** Machine-readable inventory of all packages and transitive dependencies inside a build artifact (`[FUTURE IMPROVEMENT]` for standalone export).
- **ServiceState & Six-State Lifecycle:** Per-target state machine tracking `starting`, `ready`, `degraded`, `suspect`, `unhealthy`, and `recovered`, with `ever_healthy` preventing startup grace from re-arming.
- **ShutdownController:** `threading.Event`-based coordinator handling `SIGTERM` and `SIGINT` for graceful server and database pool closure.
- **SLI / SLO:** Service Level Indicator (measured probe success and latency) and Service Level Objective (target reliability threshold, such as `99.9%`).
- **Split-Brain State:** Two uncoordinated monitor replicas maintaining conflicting `ServiceState` and firing duplicate alerts if `desired_count > 1` without partitioning.
- **Startup Grace (`startup_grace_seconds`):** One-time pre-`ever_healthy` window suppressing `unhealthy` transitions while a new target initializes.
- **TFLint:** AWS-aware Terraform linter configured via `infra/aws/.tflint.hcl`.
- **Trivy:** Vulnerability and IaC misconfiguration scanner enforcing `HIGH,CRITICAL` fail gates in `.github/workflows/tests.yml` and `.github/workflows/deploy-aws-oidc.yml`.
- **URL Sanitization (`_sanitize_target`):** Stripping embedded `user:pass@` credentials from target URLs before exposing them in logs, `/api/status`, or the Statuspage UI.
