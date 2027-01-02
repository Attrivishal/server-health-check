# Server Health Check: From First Principles to Production

**Subtitle:** Building, Hardening, Observing, and Deploying a Noise-Resistant Synthetic Monitoring Platform with Python, Docker, Kubernetes, Prometheus, Terraform, and AWS

**Repository:** `https://github.com/Attrivishal/server-health-check` (branch: `main`)  
**Manuscript Status:** Compiled internal draft — not published.

---

## Target Reader

Early-career developers, computer science students, and junior-to-mid Cloud, DevOps, and SRE engineers who understand basic programming concepts (variables, loops, functions, and basic networking) and want to understand how a complete, production-minded monitoring system is engineered—from raw TCP sockets and state machines to containers, SLO burn-rate alerting, Infrastructure as Code (IaC), and DevSecOps.

## Book Premise

This book uses the `Attrivishal/server-health-check` (`main` branch) repository as a transparent, inspectable engineering case study to teach reliability engineering from first principles. It traces how concurrent HTTP and TCP probes, a six-state lifecycle with one-time startup grace, fail-fast PostgreSQL connection pooling, Prometheus 99.9% SLO burn-rate alerts, hardened Docker and Helm packaging, a 13-job DevSecOps CI pipeline, and source-only AWS Terraform fit together—while strictly separating locally and CI-verified behavior from undeployed cloud infrastructure and future scale-out proposals.

## Scope

### What This Book Covers
1. Operational foundations (availability, latency, alert fatigue, monitor freshness, and SLIs/SLOs/error budgets).
2. Application runtime in Python 3.12 (`src/health_monitor.py`, `src/status_ui.py`, `src/migrate.py`).
3. Persistence in SQLite and pooled PostgreSQL 16 (`migrations/001_init.sql`).
4. Application, container, supply-chain, and cloud security (`hmac.compare_digest`, URL sanitization, Trivy, CodeQL, Checkov, TFLint, and IAM OIDC).
5. Observability via Prometheus, PromQL, SLO burn-rate rules, Grafana, JSONL logs, and the Statuspage UI.
6. Containerization and orchestration via Docker, Docker Compose, Helm, and `kind`.
7. AWS reference architecture (`infra/bootstrap/` and `infra/aws/`), Terraform IaC, and GitHub Actions CI/CD.
8. System limits, scaling toward 10,000+ targets, production incident runbooks, interview explanations, and portfolio presentation.

### What This Book Does Not Claim
- Live AWS deployment (`terraform apply`), live ALB HTTPS endpoints, live RDS operations, or live AWS cost invoices.
- Live production traffic or real customer SLA/SLO compliance.
- Unverified `promtool test rules` execution or browser-verified Grafana panel screenshots.

## Evidence-Status Legend

Every major technical claim in this book uses explicit evidence labels grounded in the repository source code and CI logs:

| Label | Meaning |
| --- | --- |
| `[IMPLEMENTED]` | Present in repository source code or configuration files. |
| `[IMPLEMENTED AND TESTED]` | Present in source code and verified by unit tests or local smoke execution. |
| `[CI-VERIFIED]` | Verified by a passing GitHub Actions job on `main` (e.g., `CI and DevSecOps` run `53267281225`, `CodeQL SAST` run `53267281188`). |
| `[DOCUMENTED]` | Recorded in repository documentation (`README.md`, `SECURITY.md`, `docs/*`) but not necessarily executed live. |
| `[TERRAFORM SOURCE ONLY]` | Defined in `infra/bootstrap/`, `infra/aws/`, or `.github/workflows/deploy-aws-oidc.yml` as source code only. |
| `[NOT DEPLOYED]` | Not deployed or executed against a live AWS account. |
| `[FUTURE IMPROVEMENT]` | Proposed architectural evolution not yet implemented in the repository. |
| `[REQUIRES VERIFICATION]` | Claim requiring external or additional verification (e.g., `promtool test rules`, Grafana browser check, or GitHub repository settings). |
| `[AMBIGUOUS]` | Evidence exists in older documentation or baselines but conflicts with current source code. |

## Verification and Publication Limitations

1. **Primary versus secondary sources:** Repository source files (`src/`, `tests/`, `infra/`, `deploy/`, `observability/`, `.github/workflows/`) are the primary authority. Secondary summaries (`Server-Health-Check-Engineering-Guide.pdf`, `TESTING_SCENARIOS.md`, `APPLY_TO_REPOSITORY.md`) are never treated as proof when they conflict with source code.
2. **AWS deployment boundary:** All AWS resources (`VPC`, `ALB`, `ECS Fargate`, `RDS PostgreSQL`, `ECR`, `Secrets Manager`, `S3/KMS` bootstrap, and `GitHub OIDC` workflows) remain `[TERRAFORM SOURCE ONLY]` and `[NOT DEPLOYED]`.
3. **Draft status:** This compiled manuscript (`book/complete-manuscript.md`) is an internal technical draft and has not been published.

---

**Navigation:** [Table of Contents](./00-table-of-contents.md) · [Glossary](./00-glossary.md) · [Appendix A: Verification Status](./appendices/verification-status.md) · [Appendix B: Sources and Evidence](./appendices/sources-and-evidence.md)


---

# Verified Table of Contents (35 Chapters)

> **Note:** Every chapter is mapped to its prerequisites, primary repository files, verification risks, and whether it covers implemented behavior, source-only infrastructure, or future proposals. Chapters will be written one at a time in Phase 3 after outline approval.

| # | Chapter Title | Filename | Description | Prerequisites | Primary Repository Files | Verification Risk | Scope Type |
|---|---|---|---|---|---|---|---|
| 1 | The Operational Problem | `01-the-operational-problem.md` | Downtime, latency, alert fatigue, monitor freshness, and why naive uptime checks fail (conceptual only). | None | `README.md` (problem framing) | Overstating production SLA claims | Conceptual |
| 2 | Monitoring Fundamentals | `02-monitoring-fundamentals.md` | Availability, reachability, HTTP, TCP, DNS, TLS, percentiles, error budgets, SLIs/SLOs/SLAs, hysteresis. | Ch. 1 | `README.md`, `observability/prometheus/slo_rules.yml` | Confusing SLI targets with live SLAs | Conceptual |
| 3 | The Project Mental Model | `03-the-server-health-check-mental-model.md` | End-to-end 9-second loop, HTTP/TCP targets, state calculation, persistence, metrics, UI, and cloud targets. | Ch. 1–2 | `src/health_monitor.py`, `config/services.json`, `config/thresholds.json` | Treating Terraform targets as live | Implemented + Source-Only |
| 4 | Python Runtime & Configuration | `04-python-as-the-runtime.md` | Python 3.12, stdlib-first design, avoiding FastAPI/Requests, env vars, config parsing, UID 10001. | Ch. 3 | `src/health_monitor.py`, `requirements.txt`, `Dockerfile` | Assuming zero third-party deps (`psycopg` is used for PG) | Implemented & Tested |
| 5 | HTTP Monitoring | `05-http-monitoring.md` | DNS, TCP/TLS handshake, `urllib.request`, status codes, timeouts, slow responses, HTTP 200 limits. | Ch. 2, 4 | `src/health_monitor.py` (`check_service`), `config/services.json`, `config/services.public.json` | Claiming body-content assertions (status code only) | Implemented & Tested |
| 6 | TCP Monitoring | `06-tcp-monitoring.md` | Sockets, ports, 3-way handshake, `socket.create_connection`, Redis/DNS TCP checks, socket vs. app health. | Ch. 2, 4 | `src/health_monitor.py` (`check_service`), `config/services.json` | Claiming Redis `PING` is sent (connect-only) | Implemented & Tested |
| 7 | Threading & Concurrent Probing | `07-concurrent-probe-execution.md` | I/O vs. CPU-bound work, `ThreadPoolExecutor` probe & alert pools, thread safety, retries, backoff. | Ch. 4–6 | `src/health_monitor.py` (`AlertManager`, `dispatch_alert`, `run_monitor`), `tests/test_monitor.py` | Overstating webhook durability (best-effort only) | Implemented & Tested |
| 8 | State Transitions & Startup Grace | `08-the-six-state-lifecycle.md` | `evaluate_result`, 6 states, `ever_healthy`, `ready`/`recovered`, hysteresis, why grace never re-arms. | Ch. 3, 7 | `src/health_monitor.py` (`ServiceState`, `evaluate_result`), `tests/test_monitor.py` | Confusing simulated monotonic tests with live Docker timing | Implemented & Tested |
| 9 | Graceful Shutdown & Process Lifecycle | `09-graceful-shutdown-and-process-lifecycle.md` | `SIGTERM`/`SIGINT`/`SIGKILL`, `ShutdownController` (`threading.Event`), HTTP/DB pool drain, `0.6s` stop. | Ch. 4, 7–8 | `src/health_monitor.py` (`ShutdownController`, `DedicatedServer`, `run_monitor`) | Claiming `0.6s` stop without noting `2s` probe bound | Implemented & Tested |
| 10 | SQLite & Local Persistence | `10-sqlite-and-local-persistence.md` | SQL basics, `sqlite3`, `HistoryStore`, retention pruning, locks, Docker volumes, SQLite vs. Postgres/Redis. | Ch. 3–4 | `src/health_monitor.py` (`HistoryStore`), `compose.yaml` | Confusing container volume persistence with HA storage | Implemented & Tested |
| 11 | PostgreSQL & Connection Pooling | `11-postgresql-and-connection-pooling.md` | `psycopg`, `psycopg_pool.ConnectionPool`, fail-fast cloud mode, no SQLite fallback, `resolve_database_url`. | Ch. 10 | `src/health_monitor.py` (`PostgresHistoryStore`, `create_history_store`), `tests/test_postgres_integration.py` | Claiming Postgres test runs without opt-in env vars | Implemented & CI-Verified |
| 12 | Schema Migrations | `12-schema-migrations.md` | `src/migrate.py`, `migrations/001_init.sql`, idempotent DDL, one-off ECS migration task, rollback risks. | Ch. 11 | `src/migrate.py`, `migrations/001_init.sql`, `infra/aws/ecs.tf` | Claiming ECS migration task ran on live AWS | Implemented + Source-Only |
| 13 | Application & Supply-Chain Security | `13-app-and-supply-chain-security.md` | Basic Auth (`hmac.compare_digest`), `_sanitize_target`, secrets, Trivy, CodeQL, Ruff, Dependabot, `SECURITY.md`. | Ch. 4, 11 | `src/health_monitor.py`, `SECURITY.md`, `docs/threat-model.md`, `.github/workflows/*` | Overstating Basic Auth as enterprise SSO | Implemented & CI-Verified |
| 14 | Prometheus Metrics | `14-prometheus-metrics.md` | Pull vs. push, counters/gauges, cardinality, one-hot `monitor_service_status`, `monitor_probe_freshness_seconds`. | Ch. 3, 8 | `src/health_monitor.py` (`Metrics`), `observability/prometheus/prometheus.yml` | Claiming Prometheus histogram buckets exist (uses rolling slices) | Implemented & Tested |
| 15 | PromQL & Alert Rules | `15-promql-and-alert-rules.md` | `rate()`, `increase()`, `sum()`, `alerts.yml` (`MonitorStale`, `ServiceUnhealthy`, `ServiceDegraded`, `AlertDeliveryFailed`). | Ch. 14 | `observability/prometheus/alerts.yml`, `observability/prometheus/prometheus.yml` | Claiming Alertmanager is deployed (not in Compose) | Implemented (`promtool` unverified) |
| 16 | SLO & Burn-Rate Alerts | `16-slo-and-burn-rate-alerts.md` | 99.9% SLO, 0.1% error budget, 5m/30m/1h/6h recording rules, 14.4x/6x burn-rate alerts. | Ch. 2, 15 | `observability/prometheus/slo_rules.yml` | `slo_rules.yml` not unit-tested with `promtool test rules` | Implemented (untested rules) |
| 17 | Grafana Visualization | `17-grafana.md` | Datasource & dashboard provisioning, JSON panels, `GRAFANA_ADMIN_PASSWORD`, Grafana vs. Status UI. | Ch. 14–15 | `observability/grafana/provisioning/*`, `observability/README.md`, `compose.yaml` | Claiming visual Grafana browser screenshot verification | Implemented (`compose` config CI-verified) |
| 18 | Statuspage Operator Console | `18-statuspage-operator-console.md` | Vanilla HTML/CSS/JS, `fetch('/api/status')`, incidents, uptime/budget bars, `<dialog>` inspector, CSV export, XSS safety. | Ch. 3, 5, 13 | `src/status_ui.py`, `src/health_monitor.py`, `docs/images/status-dashboard.png` | Confusing client-side CSV/notifications with backend features | Implemented & Tested |
| 19 | Structured Logs & Incident Evidence | `19-structured-logs-and-incident-evidence.md` | `JsonlLogger`, stdout vs. `/var/log/server-health-check/monitor.jsonl`, CloudWatch Logs, correlation, rotation limits. | Ch. 4, 9 | `src/health_monitor.py` (`JsonlLogger`), `scripts/scenario_smoke.sh`, `evidence/` | Claiming automated log rotation is implemented locally | Implemented & Tested |
| 20 | Docker Fundamentals | `20-docker-fundamentals.md` | Images, layers, `Dockerfile`, `python:3.12-slim`, `apt-get upgrade`, pinned `requirements.txt`, `UID 10001`, `HEALTHCHECK`. | Ch. 4, 9, 13 | `Dockerfile`, `.dockerignore`, `requirements.txt` | Claiming `readonlyRootFilesystem` in Docker Compose (it is in ECS/Helm) | Implemented & CI-Verified |
| 21 | Docker Compose & Fault Injection | `21-docker-compose.md` | `web`, `redis`, `slowweb`, `monitor`, profiles (`observability`), `compose.public.yaml`, `scenario_smoke.sh`. | Ch. 20 | `compose.yaml`, `compose.public.yaml`, `test_support/delayed_server.py`, `scripts/scenario_smoke.sh` | Mistaking synthetic `slowweb` tests for live production SLAs | Implemented & CI-Verified |
| 22 | Kubernetes Fundamentals | `22-kubernetes-fundamentals.md` | Cluster, control plane, Pod, Deployment, Service, ConfigMap, kubelet, DNS, reconciliation vs. Compose. | Ch. 20–21 | `deploy/helm/server-health-check/templates/*` | Assuming K8s is the primary AWS target (ECS is primary) | Conceptual + CI-Verified |
| 23 | Helm & the Repository Chart | `23-helm-and-the-repository-chart.md` | `Chart.yaml`, `values.yaml`, security contexts (`runAsNonRoot`, `readOnlyRootFilesystem`, `drop ALL`), `kind` CI smoke test. | Ch. 22 | `deploy/helm/server-health-check/*`, `.github/workflows/tests.yml` | Claiming production EKS deployment | CI-Verified (`helm` + `kind`) |
| 24 | AWS Networking | `24-aws-networking.md` | Accounts, regions, 2-AZ VPC, CIDR, public/private subnets, IGW, optional NAT Gateway, VPC endpoints, security groups. | Ch. 6, 13 | `infra/aws/network.tf`, `infra/aws/security.tf`, `docs/aws-architecture.md` | Treating VPC source as live AWS network | Terraform Source Only |
| 25 | AWS Architecture | `25-aws-architecture.md` | ALB (TLS 1.3 + redirect), ECS Fargate (circuit breaker), RDS PG16 (`force_ssl`, managed password), ECR, Secrets Manager, CloudWatch/SNS/Budgets. | Ch. 11–12, 24 | `infra/aws/*.tf`, `docs/aws-architecture.md`, `docs/production-requirements.md` | Claiming live AWS deployment or tested RDS restore | Terraform Source Only / Not Deployed |
| 26 | GitHub OIDC & AWS Identity | `26-aws-identity-and-github-oidc.md` | IAM roles, trust policies, `github-plan` vs. `github-deploy`, root ARN rejection, `deploy-aws-oidc.yml`. | Ch. 13, 25 | `infra/bootstrap/main.tf`, `.github/workflows/deploy-aws-oidc.yml`, `docs/aws-account-admin-handoff.md` | Claiming OIDC deploy workflow ran live against AWS | Terraform Source Only / Not Executed |
| 27 | Terraform & State Bootstrap | `27-terraform-and-state-bootstrap.md` | Declarative IaC, `infra/bootstrap/` (KMS S3 + versioning + TLS policy), `use_lockfile = true` vs. DynamoDB, `fmt`/`validate`/TFLint/Checkov/Trivy. | Ch. 24–26 | `infra/bootstrap/*`, `infra/aws/*`, `docs/deployment.md`, `.github/workflows/tests.yml` | Claiming `terraform plan` ran in CI (skipped without OIDC vars) | Terraform Source Only + CI Static Checks |
| 28 | CI/CD Pipeline | `28-cicd-pipeline.md` | GitHub Actions `tests.yml` (13 jobs), service containers, Compose/kind smoke, gated `terraform-plan`, `deploy-aws-oidc.yml`. | Ch. 21, 23, 27 | `.github/workflows/tests.yml`, `.github/workflows/deploy-aws-oidc.yml` | Claiming `deploy-aws-oidc.yml` executed live | CI-Verified (`tests.yml`) |
| 29 | DevSecOps & Supply-Chain Security | `29-devsecops.md` | Trivy container/IaC SARIF, CodeQL SAST, TFLint, Checkov, Dependabot, immutable ECR tags, branch/PR security. | Ch. 14, 28 | `.github/workflows/tests.yml`, `.github/workflows/codeql.yml`, `.github/dependabot.yml`, `SECURITY.md` | Assuming static scans catch runtime logic bugs | CI-Verified |
| 30 | Fault Injection and Smoke Testing | `30-fault-injection-and-smoke-testing.md` | Controlled failures, `slowweb`, `scenario_smoke.sh`, `ready -> unhealthy -> recovered -> unhealthy`, Compose & `kind` smoke. | Ch. 20–23 | `test_support/delayed_server.py`, `scripts/scenario_smoke.sh`, `compose.yaml` | Mistaking local smoke tests for live AWS proof | Implemented & CI-Verified |
| 31 | Testing Strategy | `31-testing-strategy.md` | 42-test suite, `test_monitor.py`, `test_postgres_integration.py`, mock seams, loopback servers, coverage, bounded waits. | Ch. 28–30 | `tests/test_monitor.py`, `tests/test_postgres_integration.py`, `.github/workflows/tests.yml` | Claiming `TESTING_SCENARIOS.md`'s old 32-test count | Implemented & CI-Verified |
| 32 | Operating the System in Production | `32-operating-in-production.md` | `/health`, `/api/status`, `/metrics`, Grafana, Statuspage, runbooks, evidence preservation, rollbacks, postmortems. | Ch. 12, 15–19, 25 | `src/health_monitor.py`, `observability/prometheus/alerts.yml`, `infra/aws/ecs.tf` | Claiming AWS CloudWatch/ECS runbooks ran live | Implemented + Source-Only |
| 33 | Scaling Beyond Ten Services | `33-scaling-beyond-ten-services.md` | Single-process limits, `ThreadPoolExecutor`, DB pool, split-brain replicas, Redis/PG state, SQS/DLQ, Mimir/Thanos, multi-region. | Ch. 7–11, 25 | `src/health_monitor.py`, `compose.yaml`, `infra/aws/ecs.tf` | Presenting future scale-out designs as implemented | Implemented Limits + Future Proposals |
| 34 | Architecture Review and Trade-Offs | `34-architecture-review-and-trade-offs.md` | Full-system trade-offs and verification ledger across Python, DB, observability, Docker, Helm, Terraform, OIDC, CI/CD. | Ch. 1–33 | Entire repository | Omitting evidence gaps | Comprehensive Review |
| 35 | Capstone: Building and Presenting the Project | `35-capstone-building-and-presenting.md` | End-to-end build, verification playbook, honest AWS scope, presentation outline, incident narrative, review checklist. | Ch. 1–34 | Entire repository | Overclaiming live AWS deployment | Capstone Guide |


---

# Chapter 1: The Operational Problem

When a software service stops working, users rarely see an internal error log or a neat diagnostic screen. They see a spinning browser tab, a failed payment button, or an application screen that freezes until they close it. For the engineering team responsible for keeping that service online, the gap between the moment a failure begins and the moment an operator learns about it determines how severe the outage becomes. This chapter examines the operational problem of server health monitoring from first principles—before any programming language, container runtime, or cloud platform enters the picture.

## Why "The Process Is Running" Is Never Enough

A common mistake in early operations is assuming that if a server process has not crashed, the service is healthy. In reality, a running process can be completely unable to serve users. It may be stuck waiting on a locked database table, starved of memory, deadlocked across internal threads, or still loading configuration files twenty seconds after a restart. From the operating system's perspective, the process is alive; from the user's perspective, the service is broken.

Reliable monitoring therefore starts by observing a service from the outside, the way a client or upstream caller experiences it. Instead of trusting internal assumptions, a monitor sends real probes on a steady schedule and asks two distinct questions: *Can the service be reached and respond correctly?* and *Did it respond fast enough to be usable?*

## Availability, Downtime, and Latency

**Availability** is the proportion of time—or proportion of requests—in which a service successfully performs its intended function. When a service refuses connections, times out, or returns an unexpected error response, it is experiencing **downtime**. Downtime is obvious: pages fail to load, automated jobs abort, and revenue-generating workflows halt immediately.

**Latency** is the elapsed time between sending a request and receiving a complete response. Unlike total downtime, high latency is deceptive because requests still technically succeed. An endpoint that answers with a success code in 2,400 milliseconds instead of its normal 40 milliseconds looks "green" to a naive uptime checker. Yet for users, multi-second delays cause browser timeouts, retry storms from impatient clients, and cascading slowdowns across every downstream system waiting for that response. A trustworthy monitor must therefore treat **availability failure** and **latency degradation** as separate operational signals.

## False Positives, False Negatives, and Alert Fatigue

Every alerting system walks a narrow line between two opposite errors:

| Error Type | What Happens | Operational Consequence |
|---|---|---|
| **False Positive** | The monitor fires an outage alert even though the service is only warming up or experienced a single transient network blip. | Engineers are woken up unnecessarily; trust in alerts erodes. |
| **False Negative** | The service is genuinely broken or severely degraded, but the monitor stays silent or reports healthy. | Users discover the outage before the engineering team does. |

When false positives happen repeatedly, teams develop **alert fatigue**. On-call engineers begin muting channels, ignoring pages, or assuming every alert will resolve itself. Once alert fatigue sets in, a genuine critical outage gets treated with the same skepticism as routine noise, sharply increasing the time required to diagnose and recover.

## Monitoring Intervals, Startup Grace, and Hysteresis

Three timing concepts govern how a monitor balances speed against noise:

1. **Monitoring interval:** How often the monitor checks each target. A shorter interval (for example, checking every few seconds rather than every ten minutes) detects outages faster, but places slightly more load on targets and leaves less margin if a single check hangs.
2. **Startup grace period:** Newly started services often need several seconds to initialize memory, load data, or open connections. Failing checks during this initial warm-up window are expected, not an outage. Suppressing failure alerts during startup grace prevents false positives on every deployment—*provided* that once a service proves it can serve traffic, startup grace is never applied again to later outages.
3. **Failure thresholds and cooldowns (hysteresis):** Requiring multiple consecutive failures before declaring a service unhealthy prevents a single dropped packet from paging an engineer. Likewise, enforcing a cooldown window after sending an alert prevents the same ongoing outage from spamming dozens of duplicate notifications.

## Monitor Freshness: Watching the Watcher

A monitoring system introduces one subtle risk of its own: **the monitor itself can fail**. If the monitoring loop freezes, loses network access, or crashes silently, every dashboard that only displays the *last known* status will continue showing green indefinitely. That produces the worst possible false negative—a blind monitor masquerading as a healthy system.

To make monitoring trustworthy, the system must also expose **monitor freshness**: how recently a full check cycle actually completed. Operators need to know both whether target services are healthy and whether the monitor's own observations are current.

## Production Scenario: The Deployment That Cried Wolf

Consider an e-commerce checkout service during a routine midday release. Each new instance takes 14 seconds to warm up before accepting traffic. Without a startup grace period, the monitor checks the new instance at second 3, receives a connection-refused error, and immediately pages the on-call engineer. By second 15, the service is healthy, so the engineer closes the alert as noise.

Two hours later, a bad database query causes the checkout service to hang for 2,200 milliseconds on every request before returning a success code. A naive monitor that only checks for crashes or error codes reports 100% availability while customers abandon their carts. A well-designed monitor, by contrast, suppresses the 14-second bootup noise, separates the later 2,200-millisecond slowdown as **latency degradation**, requires sustained failures before paging as **unhealthy**, and tracks **monitor freshness** so operators know the telemetry is live.

---

## 1. Chapter Summary
Effective server monitoring requires observing services from the outside on a predictable interval while separating **availability** (whether a service answers) from **performance** (how fast it answers). Naive monitors create **false positives** during deployments—causing **alert fatigue**—and **false negatives** when slow responses still return success codes or when the monitor itself stalls. Combining **startup grace** (used only before first health), **consecutive-failure thresholds**, **cooldown deduplication**, and **monitor freshness** produces actionable, trustworthy operational signals.

## 2. Key Terms
- **Availability:** The ability of a service to respond successfully to requests when needed.
- **Downtime:** A period during which a service fails to respond or returns failure responses.
- **Latency:** The time elapsed from sending a request to receiving the response.
- **False Positive:** An alert fired when no real user-facing outage exists.
- **False Negative:** A real outage or severe degradation that fails to trigger an alert.
- **Alert Fatigue:** Operator desensitization caused by frequent noisy or non-actionable alerts.
- **Monitoring Interval:** The fixed time target between consecutive check cycles.
- **Startup Grace:** An initial warm-up window during which failed probes do not count as an outage.
- **Monitor Freshness:** A measurement of how recently the monitor itself completed a check.

## 3. Architecture Decision
**Decision:** Separate availability failures from latency degradation, and apply startup grace strictly once before a service's first healthy check.
**Why:** Treating slow responses identically to total outages causes unnecessary emergency pages, while re-arming startup grace after recovery would blind the monitor during real post-recovery crashes.

## 4. Failure Model
- **Transient single blip:** Absorbed by requiring multiple consecutive failures before declaring an outage.
- **Slow response above target:** Classified as degraded performance rather than complete unavailability.
- **Monitor stall or crash:** Detected through stale monitor freshness rather than mistaken for healthy targets.

## 5. Production Exercise
Take any web application or API you use and write down four numbers on paper before looking at any code:
1. What **monitoring interval** (in seconds) would detect an outage fast enough for users?
2. What **startup grace** (in seconds) does the app need when restarting from cold?
3. What **latency threshold** (in milliseconds) separates normal speed from degraded user experience?
4. How many **consecutive failures** should happen before waking an on-call engineer at 3:00 AM?

Explain in two sentences why changing your failure threshold from `1` to `2` trades detection speed for fewer false positives.

## 6. Interview Explanation
> *"Naive uptime monitoring fails in two ways: it causes alert fatigue by paging during normal startup warm-ups, and it misses silent latency degradation when an endpoint still returns a success code slowly. A reliable monitor separates availability from latency, applies startup grace only until first health, requires consecutive failures with alert cooldowns, and tracks its own probe freshness so a frozen monitor cannot look green."*

## 7. Review Questions
1. Why can a service returning a success code still represent a severe user-facing incident?
2. What is the operational danger of re-applying a startup grace period after a service has already been healthy and recovered once?
3. Why must a monitoring system expose its own freshness in addition to target statuses?

## 8. Next Chapter Link
Next: **Chapter 2: Monitoring Fundamentals** (`02-monitoring-fundamentals.md`), where we define reachability, HTTP, TCP, DNS, TLS, percentiles, error budgets, and SLIs/SLOs/SLAs.

## 9. Sources and Evidence
- **Problem framing & design rationale:** [`README.md`](https://github.com/Attrivishal/server-health-check/blob/main/README.md) (`Why This Project Exists`, `Key Engineering Decisions & Trade-offs`) `[DOCUMENTED]`
- **Core state, latency, startup grace, and freshness implementation:** [`src/health_monitor.py`](https://github.com/Attrivishal/server-health-check/blob/main/src/health_monitor.py) (`check_service`, `evaluate_result`, `Metrics.render`, `AlertManager`, `run_monitor`) `[IMPLEMENTED AND TESTED]`
- **Threshold and grace configuration schema:** [`config/services.json`](https://github.com/Attrivishal/server-health-check/blob/main/config/services.json), [`config/thresholds.json`](https://github.com/Attrivishal/server-health-check/blob/main/config/thresholds.json) `[IMPLEMENTED AND TESTED]`
- **Unit & fault-injection verification:** [`tests/test_monitor.py`](https://github.com/Attrivishal/server-health-check/blob/main/tests/test_monitor.py) (`41` unit tests), [`scripts/scenario_smoke.sh`](https://github.com/Attrivishal/server-health-check/blob/main/scripts/scenario_smoke.sh), [`.github/workflows/tests.yml`](https://github.com/Attrivishal/server-health-check/blob/main/.github/workflows/tests.yml) (run `53267281225`) `[CI-VERIFIED]`
- **Cloud infrastructure status:** [`infra/aws/`](https://github.com/Attrivishal/server-health-check/tree/main/infra/aws) and [`infra/bootstrap/`](https://github.com/Attrivishal/server-health-check/tree/main/infra/bootstrap) are `[TERRAFORM SOURCE ONLY]` and `[NOT DEPLOYED]` (no live AWS resources or real production SLA/uptime claims exist).
- **Not verified:** Real production traffic SLAs, live Alertmanager routing, and live AWS deployment behavior remain unverified.


---

# Chapter 2: Monitoring Fundamentals

Before examining Python code, containers, or cloud infrastructure, an engineer needs a shared vocabulary for how networked services are tested and measured. Terms like *reachability*, *availability*, *p95 latency*, *liveness*, and *error budget* are often used loosely in casual conversation, yet each describes a distinct layer of system behavior. This chapter builds those fundamentals from first principles and connects each concept directly to how **Server Health Check** operates.

## Reachability Versus Availability

**Reachability** means that network packets can travel from a client to a server's IP address and port and receive a response—for example, completing a TCP connection. **Availability** is stronger: it means the service is not only reachable on the network, but is actually functioning correctly from the user's perspective. A web server that accepts a network connection and immediately returns `HTTP 500 Internal Server Error` is *reachable*, yet it is *unavailable*.

In this repository, [`config/services.json`](https://github.com/Attrivishal/server-health-check/blob/main/config/services.json) exercises both levels: TCP targets such as `redis:6379` test port reachability, while HTTP targets such as `http://web:80/` test application-level availability against an expected status code (`200`).

## The Network Layers Behind Every Probe: DNS, TCP, TLS, and HTTP

When a monitor checks a URL such as `https://www.githubstatus.com/api/v2/status.json` (configured in [`config/services.public.json`](https://github.com/Attrivishal/server-health-check/blob/main/config/services.public.json)), four sequential steps occur beneath the surface:

1. **DNS (Domain Name System):** Translates the human-readable hostname (`www.githubstatus.com`) into an IP address. If DNS fails or stalls, the check fails before any packet reaches the target server.
2. **TCP (Transmission Control Protocol):** Establishes a reliable byte-stream connection to a specific port (`443` for HTTPS, `80` for HTTP, `6379` for Redis) using a three-way handshake (`SYN`, `SYN-ACK`, `ACK`).
3. **TLS (Transport Layer Security):** For `https://` targets, encrypts the connection and verifies the server's certificate before any HTTP data is sent.
4. **HTTP (Hypertext Transfer Protocol):** Sends a `GET` request and receives a response containing a **status code** (`200` OK, `404` Not Found, `503` Service Unavailable) and optional headers and body.

In `Server Health Check`, `check_service()` in [`src/health_monitor.py`](https://github.com/Attrivishal/server-health-check/blob/main/src/health_monitor.py#L569-L596) runs all four steps for `http` services and only step 2 (plus DNS if a hostname is used) for `tcp` services.

## Latency, Uptime, and Percentiles

**Uptime** measures the percentage of time or probes during which a service was available. **Latency** measures how long a single probe took, recorded in milliseconds using a monotonic clock.

Because latency varies across requests, relying only on an **average** is misleading: one `3,000 ms` outlier among nine `20 ms` responses produces a `318 ms` average that hides the painful spike. Engineers therefore use **percentiles**:
- **`p50` (median):** Half of all probes were faster than this value, and half were slower.
- **`p95`:** 95% of probes were faster than this value; only the slowest 5% were slower.
- **`p99`:** 99% of probes were faster than this value, exposing rare tail-latency spikes.

`Metrics` in [`src/health_monitor.py`](https://github.com/Attrivishal/server-health-check/blob/main/src/health_monitor.py#L140-L176) computes `avg`, `p50`, `p95`, and `p99` across a rolling window of recent probe latencies per service, while [`src/status_ui.py`](https://github.com/Attrivishal/server-health-check/blob/main/src/status_ui.py) surfaces `latest`, `p95`, `max`, and `Uptime %` in the operator console.

## Active, Passive, Synthetic, and Black-Box Monitoring

Monitoring strategies fall into two broad families:
- **Passive monitoring** observes real user traffic as it passes through a load balancer or application server. It reflects real user load, but sees nothing when traffic is low (such as 3:00 AM).
- **Active (synthetic) monitoring** generates scheduled test probes on purpose, whether real users are present or not.
- **Black-box monitoring** tests a service strictly from the outside—inspecting network ports and HTTP responses without reading internal code or memory state.

**Server Health Check** is an **active, synthetic, black-box monitor**. It generates its own probes every `9` seconds ([`config/thresholds.json`](https://github.com/Attrivishal/server-health-check/blob/main/config/thresholds.json)) and evaluates targets externally.

## Health Checks: Liveness Versus Readiness

Modern container platforms distinguish two operational questions:
- **Liveness:** *"Is this process still alive and unblocked, or should the platform kill and restart it?"* In this repository, `/health` (`{"status":"ok"}`) and the Docker `HEALTHCHECK` on `/tmp/monitor-heartbeat` ([`Dockerfile`](https://github.com/Attrivishal/server-health-check/blob/main/Dockerfile#L25-L26)) answer liveness.
- **Readiness:** *"Is this service warmed up and ready to receive traffic?"* During startup, a service may be *live* (process running) while not yet *ready*. The monitor's `ready` transition event and `startup_grace_seconds` model this exact distinction.

## Timing, Retries, Hysteresis, and Startup Grace

Four timing controls prevent **false positives** (noisy alerts) and **false negatives** (missed outages):
- **Monitoring interval (`check_interval_seconds: 9`):** Sets how frequently probes run.
- **Timeout (`timeout_seconds: 2`):** Bounds how long a hung socket or HTTP request may block before being declared failed.
- **Startup grace (`startup_grace_seconds: 15`):** Absorbs expected boot failures before a service's first healthy check (`ever_healthy == false`).
- **Alert hysteresis (`max_consecutive_failures: 2` and `ALERT_COOLDOWN_SECONDS: 300`):** Requires two consecutive failures (`suspect` → `unhealthy`) before alerting, and suppresses duplicate webhook pages during the cooldown window. Meanwhile, `AlertManager` retries transient webhook failures (`5xx` or network errors) up to 3 times with exponential backoff while stopping immediately on client `4xx` errors.

## SLIs, SLOs, SLAs, and Error Budgets

| Concept | Definition | Example in This Repository |
|---|---|---|
| **SLI (Service-Level Indicator)** | A quantitative measurement of service behavior. | Proportion of `healthy` or `degraded` probes out of total probes (`monitor_checks_total`). |
| **SLO (Service-Level Objective)** | The internal reliability target for an SLI over time. | `99.9%` availability target in [`observability/prometheus/slo_rules.yml`](https://github.com/Attrivishal/server-health-check/blob/main/observability/prometheus/slo_rules.yml) `[IMPLEMENTED]`. |
| **Error Budget** | The allowed unreliability (`100% - SLO`). | `0.1%` allowed failure budget (~43.2 minutes over 30 days) for a `99.9%` SLO. |
| **SLA (Service-Level Agreement)** | A formal business contract with external consequences if missed. | Not claimed by this repository (portfolio/synthetic prototype only). |

## Production Scenario: When Latency Hides Inside HTTP 200

During a peak traffic window, a public API target in `config/services.public.json` (`httpbin-slow`, configured to delay 2 seconds against a `1500 ms` target) consistently returns `HTTP 200`. A naive monitor checking only TCP reachability or HTTP `200` marks it healthy. However, synthetic black-box probing measures `latency_ms` at `~2,080 ms`—well above `max_latency_ms: 1500`. The monitor flags the service as `degraded`, records `p95` latency above `2,000 ms`, and illuminates the latency budget bar at `100%` in red without falsely paging engineers for total downtime.

---

## 1. Chapter Summary
Monitoring combines **reachability** (DNS/TCP/TLS) with **availability** (valid HTTP responses) and **performance** (latency percentiles such as `p50`, `p95`, `p99`). **Server Health Check** acts as an active, synthetic, black-box monitor that balances detection speed against **false positives** and **false negatives** using intervals, timeouts, startup grace, consecutive-failure hysteresis, and webhook retries, while modeling reliability targets through SLIs, SLOs, and error budgets.

## 2. Key Terms
- **Reachability:** Network-level ability to connect to a host and port.
- **Availability:** Application-level ability to return valid responses.
- **DNS / TCP / TLS / HTTP:** Name resolution, transport connection, encryption, and application request/response layers.
- **Percentiles (`p50`, `p95`, `p99`):** Thresholds below which 50%, 95%, or 99% of latency samples fall.
- **Synthetic / Black-Box Monitoring:** Scheduled external probing without relying on internal app instrumentation.
- **Liveness vs. Readiness:** Whether a process is alive versus whether it is ready to serve requests.
- **Alert Hysteresis:** Requiring sustained failures and cooldowns so alerts do not flap.
- **SLI / SLO / Error Budget:** Measured indicator, target objective, and allowable failure margin (`100% - SLO`).

## 3. Architecture Decision
**Decision:** Perform active black-box HTTP and TCP probing from outside the target services on a 9-second interval with a 2-second timeout and 2-failure hysteresis.
**Why:** Black-box probing works against any HTTP or TCP target (such as third-party APIs, Nginx, or Redis) without modifying target code, while hysteresis prevents transient blips from paging operators.

## 4. Failure Model
- **DNS/TCP failure:** Probe fails immediately or at the `2s` socket timeout, incrementing `consecutive_failures` (after startup grace).
- **HTTP `5xx` or wrong status code:** Treated as an availability failure (`ok=False`).
- **HTTP `200` exceeding `max_latency_ms`:** Treated as `degraded` performance rather than `unhealthy` downtime.

## 5. Production Exercise
Inspect [`config/services.public.json`](https://github.com/Attrivishal/server-health-check/blob/main/config/services.public.json) and compare `httpbin-ok` (`max_latency_ms: 2000`) with `httpbin-slow` (`max_latency_ms: 1500`).
1. Run `docker compose -f compose.yaml -f compose.public.yaml up -d` for 30 seconds, then inspect `curl -fsS http://127.0.0.1:8088/api/status`.
2. Observe why `httpbin-slow` enters `degraded` while `cloudflare-dns-tcp` (`1.1.1.1:443`) stays `healthy`, then run `docker compose -f compose.yaml -f compose.public.yaml down -v`.

## 6. Interview Explanation
> *"Reachability only proves a TCP port is open, whereas availability proves the application returns a valid response. In Server Health Check, we run active synthetic black-box probes over HTTP and TCP every 9 seconds, track p50/p95/p99 latency separately from availability, and use startup grace plus consecutive-failure hysteresis to eliminate false positives while measuring SLI/SLO error budgets."*

## 7. Review Questions
1. Why is an average latency metric dangerous compared to `p95` or `p99`?
2. What is the difference between a TCP check succeeding on port `6379` and Redis actually being ready to serve queries?
3. If an SLO is `99.9%` over 30 days, what is the error budget percentage, and why does `slo_rules.yml` use it?

## 8. Next Chapter Link
Next: **Chapter 3: The Server Health Check Mental Model** (`03-the-server-health-check-mental-model.md`), where we map the entire repository runtime and cloud architecture end to end.

## 9. Sources and Evidence
- **HTTP/TCP probing, latency, percentiles, and retries:** [`src/health_monitor.py`](https://github.com/Attrivishal/server-health-check/blob/main/src/health_monitor.py) (`check_service`, `Metrics`, `AlertManager`, `DedicatedServer`) `[IMPLEMENTED AND TESTED]`
- **Target & threshold configs:** [`config/services.json`](https://github.com/Attrivishal/server-health-check/blob/main/config/services.json), [`config/services.public.json`](https://github.com/Attrivishal/server-health-check/blob/main/config/services.public.json), [`config/thresholds.json`](https://github.com/Attrivishal/server-health-check/blob/main/config/thresholds.json) `[IMPLEMENTED AND TESTED]`
- **99.9% SLO recording & burn-rate rules:** [`observability/prometheus/slo_rules.yml`](https://github.com/Attrivishal/server-health-check/blob/main/observability/prometheus/slo_rules.yml) `[IMPLEMENTED]` (not unit-tested with `promtool test rules`)
- **Container liveness healthcheck:** [`Dockerfile`](https://github.com/Attrivishal/server-health-check/blob/main/Dockerfile#L25-L26) `[CI-VERIFIED]`
- **Tests & CI:** [`tests/test_monitor.py`](https://github.com/Attrivishal/server-health-check/blob/main/tests/test_monitor.py) (`41` unit tests), [`.github/workflows/tests.yml`](https://github.com/Attrivishal/server-health-check/blob/main/.github/workflows/tests.yml) (run `53267281225`) `[CI-VERIFIED]`
- **Cloud infrastructure status:** [`infra/aws/`](https://github.com/Attrivishal/server-health-check/tree/main/infra/aws) and [`infra/bootstrap/`](https://github.com/Attrivishal/server-health-check/tree/main/infra/bootstrap) are `[TERRAFORM SOURCE ONLY]` and `[NOT DEPLOYED]`.
- **Not verified:** Live production SLAs, `promtool test rules` evaluation of `slo_rules.yml`, and live AWS deployment behavior.


---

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


---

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


---

# Chapter 5: HTTP Monitoring

In the previous chapter, we saw how Python 3.12 runs the monitoring process using its standard library. Now we zoom in on the first of the two probe types executed inside that process: **HTTP monitoring**. When an operator configures an HTTP target such as `https://www.githubstatus.com/api/v2/status.json`, a single `urlopen()` call triggers a chain of network protocols—DNS, TCP, TLS, and HTTP—before a single status code is ever compared. Understanding each link in that chain explains why HTTP monitoring is far richer than checking an open port, and why `HTTP 200` alone still has limits.

## From URL to Response: The Four Network Steps

When `check_service()` in [`src/health_monitor.py`](https://github.com/Attrivishal/server-health-check/blob/main/src/health_monitor.py#L569-L596) probes an `http` service, four distinct events happen in sequence:

1. **DNS resolution:** If the URL uses a hostname (such as `web` in Docker Compose or `example.com` on the internet), the operating system queries DNS to resolve that name to an IP address. If DNS fails or times out, the HTTP probe fails immediately before any connection to the server is attempted.
2. **TCP connection establishment:** The client opens a socket to the resolved IP and port (`80` for `http://`, `443` for `https://`, or an explicit port like `:8081`) using a three-way handshake.
3. **TLS negotiation (for `https://`):** Before any HTTP data travels, the client and server negotiate encryption keys and the server presents its **TLS certificate**. Python's `urllib.request.urlopen()` verifies that certificate against the container's trusted Certificate Authority (CA) store, proving two things: the server is actually who the hostname claims it is, and traffic cannot be read or tampered with in transit. If a certificate is expired, self-signed, or mismatched to the hostname, verification fails and the probe records an error.
4. **HTTP request and response:** The client sends a `GET` request with headers (including `User-Agent: server-health-check/1.0`) and waits for the server's **status line**, **response headers**, and **response body**.

## HTTP Status Code Families and `HTTPError`

HTTP responses are grouped into five status-code families:
- **`1xx` (Informational):** Protocol-level interim responses.
- **`2xx` (Success):** The request succeeded (for example, `200 OK`).
- **`3xx` (Redirection):** The resource moved to another URL (for example, `301` or `302`). By default, `urllib.request.urlopen()` follows `3xx` redirects automatically and reports the final destination's status code.
- **`4xx` (Client Error):** Bad request, unauthorized, or missing resource (`401`, `403`, `404`).
- **`5xx` (Server Error):** The server failed to fulfill a valid request (`500`, `502`, `503`).

Inside `check_service()`, `urlopen()` raises `HTTPError` whenever a server returns `4xx` or `5xx`. The monitor catches `HTTPError` specifically so it can read `exc.code` and compare it cleanly against `service.expected_status`:

```python
request = Request(service.url or "", headers={"User-Agent": "server-health-check/1.0"})
try:
    with urlopen(request, timeout=timeout_seconds) as response:
        actual_status = response.status
except HTTPError as exc:
    actual_status = exc.code
ok = actual_status == service.expected_status
```

Notice what this implementation does **not** do: it does **not** inspect response headers (such as `Content-Type`) or read and assert JSON/HTML keywords inside the response body. It validates the HTTP status code only.

## Connection Timeouts, Read Timeouts, and Response Timing

A hung server is worse than a server that immediately returns `503`, because a hung socket can tie up a worker thread indefinitely. Passing `timeout=timeout_seconds` (`2.0` seconds in [`config/thresholds.json`](https://github.com/Attrivishal/server-health-check/blob/main/config/thresholds.json)) applies a socket-level timeout to both **connection establishment** (waiting for TCP/TLS handshake) and **socket reads** (waiting for the server to send bytes back). If either phase stalls past 2 seconds, Python raises `TimeoutError` or `URLError`, and `check_service()` records `ok=False`.

Response timing is captured using `time.monotonic()` before the request starts and immediately after the response status is received, then converted to milliseconds (`latency_ms`). Even when `ok` is `True`, if `latency_ms > service.max_latency_ms`, `check_service()` appends `"; latency exceeded ... ms target"` to `detail`, allowing `evaluate_result()` to classify the probe as **`degraded`** rather than `healthy`.

## Why `HTTP 200` Does Not Guarantee Application Health

Returning `HTTP 200` proves the web server accepted the request and emitted a success status code—it proves **reachability and basic HTTP availability**. However, it does not prove deep application health in two common cases:
1. **Silent latency degradation:** An endpoint that returns `HTTP 200` in `2,200 ms` against a `1,500 ms` target is failing its performance goal even though its status code is `200`.
2. **Shallow `/health` or soft errors:** An application that returns `HTTP 200` with a body saying `"database disconnected"` will still pass a status-code-only check. Detecting that requires deeper application-level or content-matching probes.

## Configured HTTP Targets and Target Sanitization

In [`config/services.json`](https://github.com/Attrivishal/server-health-check/blob/main/config/services.json), the default Compose stack defines two HTTP targets: `web` (`http://web:80/`, `expected_status: 200`, `max_latency_ms: 1500`) and `slowweb` (`http://slowweb:8081/slow`, `expected_status: 200`, `max_latency_ms: 1500`). In [`config/services.public.json`](https://github.com/Attrivishal/server-health-check/blob/main/config/services.public.json), six real public HTTPS targets are configured (`github-status`, `cloudflare-status`, `discord-status`, `example-com`, `httpbin-ok`, and `httpbin-slow`).

Because URLs can occasionally contain embedded credentials (such as `https://user:secret@api.example.com/health`), `DedicatedServer` never exposes raw URLs on `/api/status`. Instead, `_sanitize_target()` ([`src/health_monitor.py`](https://github.com/Attrivishal/server-health-check/blob/main/src/health_monitor.py#L779-L786)) parses the URL with `urlsplit()` and rebuilds it without `username` or `password`—behavior explicitly verified by `test_status_api_exposes_sanitized_targets_and_thresholds` in `tests/test_monitor.py`.

## Tracing One HTTP Probe End to End (`httpbin-slow`)

Trace `httpbin-slow` (`https://httpbin.org/delay/2`, `max_latency_ms: 1500`) when running `compose.public.yaml`:
1. `check_service()` resolves `httpbin.org`, completes TCP + TLS on port `443`, sends `GET /delay/2`, and receives `HTTP 200` after ~`2,050 ms` (`ok=True`, `latency_ms=2050.0`).
2. `evaluate_result()` sees `ok=True` and `latency_ms > 1500`, so it sets `status="degraded"` and `ever_healthy=True`.
3. `history.record_check()` saves the `degraded` row to SQLite (or PostgreSQL).
4. `metrics.record_check()` sets `monitor_service_status{service="httpbin-slow",status="degraded"}` to `1` on `:9090/metrics`.
5. `/api/status` returns `status: "degraded"`, `target: "https://httpbin.org/delay/2"`, and `max_latency_ms: 1500`.
6. The Statuspage UI (`src/status_ui.py`) turns the top banner amber (*Partial Performance Degradation*), lists `httpbin-slow` under **Active Incidents & Diagnostics**, and shows `100% of 1500ms` on its latency budget bar.

## Comparing HTTP, TCP, and Application-Level Checks

| Check Type | What It Tests | What It Misses |
|---|---|---|
| **TCP Check** | Port open & 3-way handshake succeeds. | Cannot tell if the server returns HTTP `500` or invalid TLS. |
| **HTTP Status Check (This Repo)** | DNS, TCP, TLS, HTTP status code, and latency. | Does not parse JSON/HTML body contents or run DB queries. |
| **Deep Application Check** | Parses response body or verifies downstream DB/cache queries. | Higher complexity and tighter coupling to app internals. |

## Production Scenario: Expired TLS Certificate vs. Slow Upstream

An external partner API switches to a new TLS certificate that omits the API's subdomain, causing certificate verification to fail inside `urlopen()`. Even though the partner's server is up and returning `HTTP 200` to clients that skip verification, `check_service()` fails immediately during TLS negotiation (`URLError`), increments `consecutive_failures` through `suspect` to `unhealthy`, and alerts operators before customers experience browser security warnings. Notice also that `check_service()` does **not** retry failed probes inside a single cycle—instead, `max_consecutive_failures: 2` across consecutive 9-second cycles prevents a single transient network blip from causing a false positive.

---

## 1. Chapter Summary
An **HTTP probe** exercises DNS, TCP, optional TLS certificate verification, and HTTP request/response handling within a strict `2s` socket timeout. In `Server Health Check`, `check_service()` measures latency with `time.monotonic()`, handles `HTTPError` cleanly to compare status codes against `expected_status`, classifies slow `200` responses as `degraded`, and sanitizes embedded URL credentials via `_sanitize_target()` before exposing targets on `/api/status`.

## 2. Key Terms
- **DNS Resolution:** Translating a hostname into an IP address.
- **TLS Verification:** Validating server identity and encrypting traffic in transit.
- **`HTTPError`:** Exception raised by `urllib.request.urlopen()` for `4xx`/`5xx` HTTP responses.
- **Socket Timeout:** Maximum wait allowed for connection establishment and response reads (`2.0s`).
- **Redirect Following:** Automatic client traversal of `3xx` responses to the final destination.
- **Target Sanitization:** Stripping embedded `username:password` credentials from URLs before API display.

## 3. Architecture Decision
**Decision:** Validate HTTP status codes and response latency without reading or asserting response bodies, and let `max_consecutive_failures` handle probe retries across cycles rather than retrying inside `check_service()`.
**Why:** Keeps probing generic across any HTTP endpoint, avoids storing or parsing arbitrary payloads, and prevents per-probe retries from stretching the 9-second cycle.

## 4. Failure Model
- **DNS, TCP, TLS, or timeout failure:** Caught in `check_service()`, returning `CheckResult(ok=False)` so the monitor never crashes.
- **Wrong status code (`4xx`/`5xx`):** Caught via `HTTPError`, compared to `expected_status`, and counted toward `consecutive_failures`.
- **Slow `200` (`> max_latency_ms`):** Classified as `degraded` rather than `unhealthy`.

## 5. Production Exercise
Inspect `test_http_check_accepts_expected_status` in [`tests/test_monitor.py`](https://github.com/Attrivishal/server-health-check/blob/main/tests/test_monitor.py) and run it directly:

```bash
python3 -m unittest tests.test_monitor.NetworkCheckTests.test_http_check_accepts_expected_status -v
```

Then trace how `test_status_api_exposes_sanitized_targets_and_thresholds` verifies that `supersecret` is stripped from `https://user:supersecret@api.example.com:8443/health`.

## 6. Interview Explanation
> *"An HTTP check tests DNS, TCP, TLS verification, and the HTTP response within a strict 2-second timeout. In Server Health Check, we catch `HTTPError` to compare status codes against `expected_status`, measure latency monotonically to flag slow `200`s as `degraded`, sanitize URL credentials before serving `/api/status`, and use cross-cycle failure thresholds instead of per-probe retries."*

## 7. Review Questions
1. Why does `check_service()` catch `HTTPError` instead of letting it fall into the general `(OSError, URLError, TimeoutError)` handler?
2. What does TLS certificate verification prove, and what happens if a server's certificate is expired?
3. If an application returns `HTTP 200` in `2,200 ms` against a `1,500 ms` limit, why is it marked `degraded` instead of `unhealthy`?

## 8. Next Chapter Link
Next: **Chapter 6: TCP Monitoring** (`06-tcp-monitoring.md`), where we examine sockets, ports, the TCP three-way handshake, Redis and public DNS TCP checks, and what TCP reachability does and does not prove.

## 9. Sources and Evidence
- **HTTP probing & URL sanitization:** [`src/health_monitor.py`](https://github.com/Attrivishal/server-health-check/blob/main/src/health_monitor.py) (`check_service` L569–L596, `_sanitize_target` L779–L786) `[IMPLEMENTED AND TESTED]`
- **HTTP configurations:** [`config/services.json`](https://github.com/Attrivishal/server-health-check/blob/main/config/services.json), [`config/services.public.json`](https://github.com/Attrivishal/server-health-check/blob/main/config/services.public.json), [`config/thresholds.json`](https://github.com/Attrivishal/server-health-check/blob/main/config/thresholds.json) `[IMPLEMENTED AND TESTED]`
- **Unit tests:** [`tests/test_monitor.py`](https://github.com/Attrivishal/server-health-check/blob/main/tests/test_monitor.py) (`test_http_check_accepts_expected_status`, `test_status_api_exposes_sanitized_targets_and_thresholds`) `[IMPLEMENTED AND TESTED]` / `[CI-VERIFIED]`
- **Cloud infrastructure status:** [`infra/aws/`](https://github.com/Attrivishal/server-health-check/tree/main/infra/aws) and [`infra/bootstrap/`](https://github.com/Attrivishal/server-health-check/tree/main/infra/bootstrap) are `[TERRAFORM SOURCE ONLY]` and `[NOT DEPLOYED]`.
- **Not verified:** Body-content assertions (not implemented) and live AWS ALB HTTPS traffic (not deployed).


---

# Chapter 6: TCP Monitoring

Not every critical service speaks HTTP. Databases such as PostgreSQL, caches such as Redis, message brokers, and raw TLS listeners communicate over lower-level network protocols. To monitor whether those services are reachable without embedding client drivers for every database on earth, **Server Health Check** uses **TCP monitoring**. This chapter explains IP addresses, ports, sockets, and the TCP three-way handshake from first principles, traces how `socket.create_connection()` works in this repository, and draws a sharp boundary between port reachability and true application readiness.

## IP Addresses, Hostnames, Ports, and Sockets

Every machine on a network has an **IP address** (such as `1.1.1.1` or an internal Docker IP) that identifies *which machine* to reach. Because humans prefer names over numbers, **hostnames** (such as `redis` inside Docker Compose) are translated to IP addresses via **DNS resolution**.

A single server can run many programs at once, so **ports** (`1` through `65535`) identify *which program* on that machine should receive the traffic—for example, `6379` for Redis, `5432` for PostgreSQL, or `443` for HTTPS/TLS. A **socket** is the operating-system endpoint (a combination of IP address, port, and protocol) that a program opens to send and receive bytes over the network.

## The TCP Three-Way Handshake and `socket.create_connection`

**TCP (Transmission Control Protocol)** establishes a reliable connection before any application bytes move. It does this through a **three-way handshake**:
1. **SYN:** The monitor sends a synchronize packet to the target host and port.
2. **SYN-ACK:** If a process is listening and no firewall blocks the packet, the target's operating system replies with synchronize-acknowledge.
3. **ACK:** The monitor replies with acknowledge, completing the connection.

Inside `check_service()` in [`src/health_monitor.py`](https://github.com/Attrivishal/server-health-check/blob/main/src/health_monitor.py#L581-L587), TCP probing uses Python's standard-library `socket.create_connection()`:

```python
with socket.create_connection(
    (service.host or "", service.port or 0),
    timeout=timeout_seconds,
):
    pass
ok = True
detail = f"TCP connection established to {service.host}:{service.port}"
```

`socket.create_connection()` resolves the hostname (if it is not already an IP literal like `1.1.1.1`), attempts the TCP handshake within `timeout_seconds` (`2.0` seconds), and—because of the `with` block—immediately closes the socket as soon as the handshake succeeds.

## Connection Refused vs. Connection Timeout

When a TCP probe fails, *how* it fails tells an engineer two very different things:
- **Connection Refused (`ConnectionRefusedError`):** The target machine is reachable on the network, but no process is listening on that port (for example, Redis crashed). The target's kernel immediately sends back a TCP `RST` (reset) packet, so the probe fails in roughly `1 ms`.
- **Connection Timeout (`TimeoutError`):** No `SYN-ACK` and no `RST` ever came back—packets were silently dropped by a firewall, security group, or dead host. The monitor waits the full `2.0` seconds before failing.

## What TCP Reachability Proves—and What It Does Not

A successful TCP handshake proves four concrete facts:
1. DNS (if a hostname was used) resolved to an IP address.
2. Network routing and firewalls/security groups allowed packets to flow in both directions.
3. The target host is powered on and its network stack is responding.
4. A process is bound to and listening on that port.

However, TCP reachability **does not prove application readiness or health**. Consider Redis (`redis:6379` in `config/services.json`), a database on port `5432`, or a public TLS endpoint (`1.1.1.1:443` in `config/services.public.json`):
- **Redis:** The kernel can accept TCP connections while Redis is still loading a large snapshot into memory (`LOADING`), out of memory, or rejecting client authentication.
- **Databases (PostgreSQL):** A database port can accept TCP handshakes even when the database is rejecting queries due to `max_connections` exhaustion or recovery mode.
- **Why not pretend?** A generic TCP monitor should never claim that `TCP connection established` means Redis or PostgreSQL queries succeed. Being honest about that boundary prevents **false negatives** where an operator assumes a database is healthy merely because port `5432` or `6379` is open.

## Tracing One TCP Probe End to End (`redis`)

Trace the `redis` target in [`config/services.json`](https://github.com/Attrivishal/server-health-check/blob/main/config/services.json#L11-L18):
1. **Configuration:** `load_configuration()` reads `name: "redis"`, `type: "tcp"`, `host: "redis"`, `port: 6379`, `max_latency_ms: 500`, `startup_grace_seconds: 15`.
2. **Probe Execution:** `check_service()` times `socket.create_connection(("redis", 6379), timeout=2.0)` with `time.monotonic()`. On success in `1.4 ms`, it returns `CheckResult(ok=True, latency_ms=1.4, detail="TCP connection established to redis:6379")`. (If handshake latency exceeded `500 ms`, it would append a latency warning.)
3. **State Evaluation:** `evaluate_result()` sets `status="healthy"` (or `"degraded"` if `> 500 ms`) and emits `"ready"` on first success.
4. **Persistence:** `history.record_check()` and `history.record_transition()` write rows to SQLite or PostgreSQL (`checks` and `transitions` tables).
5. **Metrics:** `metrics.record_check()` sets `monitor_service_status{service="redis",status="healthy"}` to `1` on `:9090/metrics` and records latency samples.
6. **API & Statuspage UI:** `/api/status` exposes `type: "tcp"`, `target: "redis:6379"`, and `max_latency_ms: 500`. The browser UI (`src/status_ui.py`) displays a `TCP` tag, latency budget bar (`% of 500ms`), and a copyable `nc -zv redis 6379` probe command in the incident/inspector views.

## Comparing TCP, HTTP, and Protocol-Level Checks

| Aspect | TCP Check (This Repo) | HTTP Check (This Repo) | Protocol-Level Check (Not Used for Targets) |
|---|---|---|---|
| **What runs** | 3-way TCP handshake | DNS + TCP + TLS + HTTP `GET` | App command (`PING`, `SELECT 1`) |
| **Targets** | `redis:6379`, `1.1.1.1:443`, `8.8.8.8:443` | `web:80`, `slowweb`, `github-status` | Redis/SQL clients |
| **Proves** | Host/port reachable & listening | HTTP server responds with expected code | Engine executes commands |
| **Risk** | False negative if app rejects queries | False negative if body has soft error | Requires per-protocol credentials & drivers |

## Production Scenario: Firewall Drop vs. Crashed Redis

Suppose an operator misconfigures a firewall rule blocking port `6379` to the Redis container. `check_service()` attempts `socket.create_connection(("redis", 6379), timeout=2.0)`, receives no reply, and blocks for the full `2.0s` timeout before failing with `TimeoutError`. Contrast that with Redis crashing inside a reachable container: the kernel immediately sends `RST`, and `check_service()` fails in `1 ms` with `ConnectionRefusedError`. In both cases, `ThreadPoolExecutor` isolates the check so `web` and `slowweb` are still probed on schedule, and two consecutive failures move `redis` through `suspect` to `unhealthy`.

---

## 1. Chapter Summary
**TCP monitoring** verifies network reachability and listening ports by completing a three-way handshake (`SYN`, `SYN-ACK`, `ACK`) via `socket.create_connection()` within a strict `2s` timeout, measuring handshake latency with `time.monotonic()`. While fast and protocol-agnostic for targets such as `redis:6379` and `1.1.1.1:443`, TCP reachability proves only that a port is open—never that Redis or a database can successfully execute queries.

## 2. Key Terms
- **Socket:** An OS communication endpoint combining an IP address, port, and transport protocol.
- **Port:** A numeric address (`1–65535`) identifying a specific listening service on a host.
- **Three-Way Handshake:** The `SYN` → `SYN-ACK` → `ACK` packet exchange that opens a TCP connection.
- **Connection Refused:** Immediate failure (`RST`) when a host is reachable but no process listens on the port.
- **Connection Timeout:** Delayed failure when packets are dropped and no response arrives before the deadline.

## 3. Architecture Decision
**Decision:** Support raw `socket.create_connection()` TCP probes alongside HTTP probes without embedding Redis (`PING`) or database client protocols into `check_service()`.
**Why:** Keeps the monitor lightweight and credential-free for arbitrary TCP services while honestly documenting that TCP checks verify port reachability rather than application semantics.

## 4. Failure Model
- **Port closed (`ConnectionRefusedError`):** Fails in milliseconds; increments `consecutive_failures` after grace.
- **Packets dropped (`TimeoutError`):** Fails at `timeout_seconds` (`2.0s`) without blocking other parallel probes.
- **Slow handshake (`> max_latency_ms`):** Marks `ok=True` with `status="degraded"`.

## 5. Production Exercise
Run the two TCP unit tests in [`tests/test_monitor.py`](https://github.com/Attrivishal/server-health-check/blob/main/tests/test_monitor.py):

```bash
python3 -m unittest tests.test_monitor.NetworkCheckTests.test_tcp_check_connects_to_listening_socket tests.test_monitor.NetworkCheckTests.test_tcp_check_reports_connection_refused -v
```

Observe how the first test binds an ephemeral local TCP socket and succeeds, while the second binds and closes a socket to obtain an unused port and verifies `check_service()` returns `ok=False` with a non-empty error detail.

## 6. Interview Explanation
> *"A TCP check completes a three-way handshake using `socket.create_connection()` with a 2-second timeout and closes the socket immediately. It proves DNS, network routing, firewall rules, and a listening port—distinguishing instant `ConnectionRefusedError` from silent `TimeoutError` drops—but it intentionally does not claim application-level health like Redis `PING` or SQL query execution."*

## 7. Review Questions
1. What is the operational difference between a TCP `ConnectionRefusedError` and a `TimeoutError`?
2. Why does a successful TCP connection to `redis:6379` not prove Redis is ready to serve writes?
3. In `config/services.public.json`, what does probing `1.1.1.1:443` and `8.8.8.8:443` test?

## 8. Next Chapter Link
Next: **Chapter 7: Concurrent Probe Execution** (`07-concurrent-probe-execution.md`), where we examine I/O-bound concurrency, `ThreadPoolExecutor` probe and alert pools, thread safety, retries, and exponential backoff.

## 9. Sources and Evidence
- **TCP probing & target sanitization:** [`src/health_monitor.py`](https://github.com/Attrivishal/server-health-check/blob/main/src/health_monitor.py) (`check_service` L581–L596, `_sanitize_target` L779–L786) `[IMPLEMENTED AND TESTED]`
- **TCP configurations:** [`config/services.json`](https://github.com/Attrivishal/server-health-check/blob/main/config/services.json#L11-L18) (`redis:6379`), [`config/services.public.json`](https://github.com/Attrivishal/server-health-check/blob/main/config/services.public.json#L51-L65) (`1.1.1.1:443`, `8.8.8.8:443`) `[IMPLEMENTED AND TESTED]`
- **TCP unit tests:** [`tests/test_monitor.py`](https://github.com/Attrivishal/server-health-check/blob/main/tests/test_monitor.py) (`test_tcp_check_connects_to_listening_socket`, `test_tcp_check_reports_connection_refused`) `[IMPLEMENTED AND TESTED]` / `[CI-VERIFIED]`
- **Scope limitation note:** [`README.md`](https://github.com/Attrivishal/server-health-check/blob/main/README.md) (`Current Limitations & Out of Scope`: TCP checks validate socket connection only, no Redis auth/command checks) `[DOCUMENTED]`
- **Cloud infrastructure status:** [`infra/aws/`](https://github.com/Attrivishal/server-health-check/tree/main/infra/aws) and [`infra/bootstrap/`](https://github.com/Attrivishal/server-health-check/tree/main/infra/bootstrap) are `[TERRAFORM SOURCE ONLY]` and `[NOT DEPLOYED]`.
- **Not verified:** Live AWS RDS port `5432` security-group traffic (not deployed) and Redis protocol `PING` checks (not implemented).


---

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


---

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


---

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


---

# Chapter 10: SQLite and Local Persistence

In Chapter 9, we saw that restarting the monitor process wipes out in-memory `ServiceState` and `Metrics`. If all probe results lived only in RAM, an operator inspecting `/api/status` after a container restart—or investigating an outage from two hours ago—would see an empty timeline. To preserve probe checks and state transitions across restarts and queries, the monitor needs **durable persistence**. This chapter introduces relational storage from first principles and examines how **SQLite** and `HistoryStore` power local persistence in **Server Health Check**.

## Persistence Fundamentals: Tables, SQL, Transactions, and Locks

**Durable storage** writes data to disk so it survives process exits and restarts. A **relational database** organizes data into **tables** (similar to spreadsheets) made of typed **columns** and individual **rows**. Programs interact with those tables using **SQL (Structured Query Language)**—for example, `INSERT` to add rows, `SELECT` to read them, and `DELETE` to remove old records.

To prevent half-written data if a crash occurs mid-operation, databases group changes into **transactions**. A transaction guarantees *all-or-nothing* execution: either every statement succeeds and is saved permanently (**commit**), or any failure cancels the entire batch (**rollback**). When multiple threads try to write at the same time, **database locks** coordinate access so concurrent writes do not corrupt the file.

## SQLite and `sqlite3` Architecture

**SQLite** is an embedded relational database engine built directly into Python's standard library (`sqlite3`). Unlike PostgreSQL or MySQL, SQLite has **no separate server process** and requires no network port or password: the entire database lives in a single file on disk (such as `/var/lib/server-health-check/history.sqlite3` in [`compose.yaml`](https://github.com/Attrivishal/server-health-check/blob/main/compose.yaml#L68)).

Because SQLite runs inside the application process, it is zero-configuration and fast for single-node local workloads. However, SQLite allows only **one writer at a time** at the file level—making it ideal for a local single-container monitor, but unsuitable for multi-instance cloud clusters.

## Inside `HistoryStore` (`src/health_monitor.py`)

`HistoryStore` ([`src/health_monitor.py`](https://github.com/Attrivishal/server-health-check/blob/main/src/health_monitor.py#L176-L242)) manages two SQLite tables created on initialization:
- **`checks`:** Stores every probe result (`id`, `timestamp`, `service`, `status`, `latency_ms`, `consecutive_failures`, `detail`).
- **`transitions`:** Stores state-change events (`id`, `timestamp`, `service`, `event`, `status`, `detail`).

```python
def record_check(self, service: str, status: str, latency: float, failures: int, detail: str) -> None:
    with self._lock, closing(sqlite3.connect(self.path)) as conn, conn:
        conn.execute(
            "INSERT INTO checks(timestamp,service,status,latency_ms,consecutive_failures,detail) VALUES(?,?,?,?,?,?)",
            (utc_now(), service, status, latency, failures, detail),
        )
```

Notice three important implementation details:
1. **Parameterized SQL (`?` placeholders):** Prevents SQL injection even if `detail` contains arbitrary error text.
2. **`self._lock` (`threading.Lock`):** Serializes writes and reads across the probe loop thread and `DedicatedServer` HTTP threads (`recent()`), preventing SQLite `database is locked` errors.
3. **Short-lived committed connections:** `with closing(sqlite3.connect(self.path)) as conn, conn:` opens the connection, commits on clean exit (or rolls back on error), and closes the handle immediately—so `HistoryStore.close()` is a simple no-op.

## Tracing a Probe Check, Transition, and Retention Pruning

1. **Probe check:** After `evaluate_result()` finishes, `run_monitor()` calls `history.record_check(...)`, inserting a UTC ISO-8601 row into `checks`.
2. **Transition:** When `transition` is non-`None` (`ready`, `unhealthy`, `recovered`, etc.), `history.record_transition(...)` inserts a row into `transitions`.
3. **Retention & `HISTORY_RETENTION_DAYS`:** By default, `HISTORY_RETENTION_DAYS` is `30` (validated between `1` and `3650` in `run_monitor()`). When `create_history_store()` initializes `HistoryStore`, it immediately runs `store.prune()`, deleting rows older than `30` days (`retention_days * 86400` seconds) from both `checks` and `transitions` so the local SQLite file does not grow unboundedly.
4. **Querying for `/api/status`:** `DedicatedServer` calls `history.recent(limit=100)`, returning the newest `checks` and `transitions` ordered by `id DESC`.

## Container Filesystems vs. Docker Volumes

Inside a container, files written to the container's writable layer (such as `/tmp/server-health-history.sqlite3` if `DATABASE_PATH` is left at its standalone default) **disappear forever** when the container is removed or recreated. In [`compose.yaml`](https://github.com/Attrivishal/server-health-check/blob/main/compose.yaml#L58-L68), `monitor` mounts a **named Docker volume** (`monitor-data:/var/lib/server-health-check`) and sets `DATABASE_PATH: /var/lib/server-health-check/history.sqlite3`. That volume survives `docker compose restart` and container recreation—until someone runs `docker compose down -v`, which explicitly deletes volumes.

## Comparing SQLite, PostgreSQL, and Redis

| Feature | SQLite (`HistoryStore`) | PostgreSQL (`PostgresHistoryStore`) | Redis (Target in `compose.yaml`) |
|---|---|---|---|
| **Architecture** | Embedded single-file DB | Client-server relational DB | In-memory key-value store |
| **Concurrency** | Single writer (`_lock`) | Multi-writer connection pool | Single-threaded event loop |
| **Role in This Repo** | Local/default history | Cloud persistence (`DATABASE_URL`) | Monitored TCP target (`:6379`) |
| **Multi-Container Cloud?** | No (local disk only) | Yes (shared RDS instance) | Optional future lock/queue (`[FUTURE IMPROVEMENT]`) |

## Scale Limitations, Write Failures, and Backup Concepts

- **Write failures:** If the disk fills up or permissions fail, `sqlite3.connect` / `execute` raises `sqlite3.Error`, rolling back the uncommitted transaction.
- **Pruning timing:** `prune()` runs on startup in `create_history_store()`, not on a background timer during long-running uptimes.
- **Backups:** Because SQLite is a single file, backing it up safely requires copying it while no write lock is held (or using SQLite's backup API) rather than copying raw bytes mid-transaction.
- **Cloud scale limit:** Containerized cloud tasks (like ECS Fargate, which is `[TERRAFORM SOURCE ONLY]` / `[NOT DEPLOYED]`) have ephemeral disks—making SQLite unsuitable for cloud persistence, which is why Chapter 11 introduces PostgreSQL.

## Production Scenario: Recreating the Container Without Losing History

An operator upgrades the monitor image and runs `docker compose up -d --build monitor`. Docker stops the old container, removes it, and starts a new container using the existing `monitor-data` volume. During startup, `create_history_store()` opens `/var/lib/server-health-check/history.sqlite3`, runs `prune()` to clear records older than 30 days, and immediately serves the last 100 checks and transitions on `:8088/api/status`. Had the operator stored the database inside `/tmp` without a volume, every historical incident record would have vanished.

---

## 1. Chapter Summary
**SQLite** provides zero-configuration local persistence in `HistoryStore` (`src/health_monitor.py`) via two tables—`checks` and `transitions`—protected by `threading.Lock` and committed per write. `HISTORY_RETENTION_DAYS` (default `30`) bounds disk growth via `store.prune()` on startup, and Docker Compose persists the file across container recreations using the named `monitor-data` volume.

## 2. Key Terms
- **SQLite (`sqlite3`):** An embedded, file-based relational database with no separate server process.
- **Transaction:** An atomic unit of SQL work that either commits completely or rolls back on failure.
- **Retention Pruning (`prune()`):** Deleting historical records older than `HISTORY_RETENTION_DAYS` (`30`).
- **Named Volume (`monitor-data`):** Docker-managed persistent storage that survives container replacement.

## 3. Architecture Decision
**Decision:** Use SQLite (`HistoryStore`) with a `threading.Lock` and parameterized `?` queries as the local/default persistence backend, mounted on a named Docker volume.
**Why:** Gives developers and CI zero-setup durable history without running a separate database server locally, while keeping cloud PostgreSQL optional when `DATABASE_URL` is provided.

## 4. Failure Model
- **Concurrent thread writes:** Serialized by `self._lock` in `HistoryStore` to avoid `database is locked` errors.
- **Container deleted without volume:** Local SQLite file is lost unless mounted on `monitor-data`.
- **`down -v` or disk corruption:** Destroys local history; multi-host HA requires PostgreSQL.

## 5. Production Exercise
Run the SQLite persistence unit test in [`tests/test_monitor.py`](https://github.com/Attrivishal/server-health-check/blob/main/tests/test_monitor.py):

```bash
python3 -m unittest tests.test_monitor.FoundationTests.test_history_persists_checks_and_transitions -v
```

Inspect `HistoryStore` (`src/health_monitor.py` L176–L242) and trace how `recent()` limits results between `1` and `1000` rows ordered by `id DESC`.

## 6. Interview Explanation
> *"For local operation, `HistoryStore` uses Python's `sqlite3` to persist `checks` and `transitions` in a single file mounted on a Docker named volume (`monitor-data`), with `threading.Lock` serializing concurrent threads and parameterized SQL preventing injection. On startup, `prune()` enforces a 30-day `HISTORY_RETENTION_DAYS` window. Because SQLite is single-writer and local to one host's disk, cloud deployments switch to fail-fast PostgreSQL instead."*

## 7. Review Questions
1. Why does `HistoryStore` wrap every `sqlite3.connect()` call with `self._lock`?
2. What happens to `history.sqlite3` when you run `docker compose up -d --force-recreate monitor` versus `docker compose down -v`?
3. When does `store.prune()` execute in `src/health_monitor.py`?

## 8. Next Chapter Link
Next: **Chapter 11: PostgreSQL and Connection Pooling** (`11-postgresql-and-connection-pooling.md`), where we examine `PostgresHistoryStore`, `psycopg_pool.ConnectionPool`, fail-fast startup, and why silent fallback to SQLite is forbidden in cloud mode.

## 9. Sources and Evidence
- **SQLite `HistoryStore` & `create_history_store`:** [`src/health_monitor.py`](https://github.com/Attrivishal/server-health-check/blob/main/src/health_monitor.py) (`HistoryStore` L176–L242, `create_history_store` L375–L392, `HISTORY_RETENTION_DAYS` L937–L939) `[IMPLEMENTED AND TESTED]`
- **Docker volume & path config:** [`compose.yaml`](https://github.com/Attrivishal/server-health-check/blob/main/compose.yaml#L58-L68) (`monitor-data`, `DATABASE_PATH`) `[IMPLEMENTED AND TESTED]` / `[CI-VERIFIED]`
- **SQLite persistence test:** [`tests/test_monitor.py`](https://github.com/Attrivishal/server-health-check/blob/main/tests/test_monitor.py) (`test_history_persists_checks_and_transitions`) `[IMPLEMENTED AND TESTED]` / `[CI-VERIFIED]`
- **Cloud infrastructure status:** [`infra/aws/`](https://github.com/Attrivishal/server-health-check/tree/main/infra/aws) and [`infra/bootstrap/`](https://github.com/Attrivishal/server-health-check/tree/main/infra/bootstrap) are `[TERRAFORM SOURCE ONLY]` and `[NOT DEPLOYED]`.
- **Not verified:** Live high-concurrency SQLite write contention beyond single-container Compose testing, and automated runtime backup/restore of SQLite files.


---

# Chapter 11: PostgreSQL and Connection Pooling

SQLite works well on a single developer machine, but it breaks down the moment an application moves into cloud containers. In cloud platforms such as Amazon ECS, containers run on ephemeral filesystems that vanish on every deployment and cannot easily be shared across tasks. Cloud deployments require a **client-server relational database** running over the network. In **Server Health Check**, that role is filled by **PostgreSQL 16** paired with `psycopg_pool.ConnectionPool`. This chapter explains PostgreSQL, connection pooling, fail-fast startup, SSL enforcement, and how `PostgresHistoryStore` operates.

## PostgreSQL from First Principles

**PostgreSQL** is a full client-server relational database management system. Unlike SQLite (which reads a local file), PostgreSQL runs as a dedicated server listening on TCP port `5432`. Inside a PostgreSQL server live **databases** (such as `healthcheck`), **schemas** (default `public`), **tables** (`checks` and `transitions` defined in [`migrations/001_init.sql`](https://github.com/Attrivishal/server-health-check/blob/main/migrations/001_init.sql)), and **indexes** (`checks_timestamp_idx` and `transitions_timestamp_idx`, which speed up time-range queries).

Every client interaction with PostgreSQL requires three steps before a single SQL statement can execute:
1. **TCP connection:** Establish a three-way handshake to port `5432`.
2. **TLS encryption:** Negotiate encrypted transport when SSL is required.
3. **Authentication:** Verify username and password credentials before opening a session.

Once connected, queries run inside **transactions**—committing atomically when `with self._pool.connection() as conn:` exits cleanly, or rolling back automatically if an exception occurs.

## Why `psycopg` and `psycopg_pool.ConnectionPool` Are Used

Opening a brand-new TCP connection, negotiating TLS, and authenticating to PostgreSQL every 9 seconds for every monitored service wastes CPU, adds network latency, and risks hitting PostgreSQL's connection limit (**connection exhaustion**). Instead, `requirements.txt` pins `psycopg[binary]==3.3.11` (the modern PostgreSQL driver for Python) and `psycopg-pool==3.3.4`.

A **connection pool** keeps a small set of already-authenticated database connections open and hands them out temporarily to threads that need to run SQL. In `PostgresHistoryStore` ([`src/health_monitor.py`](https://github.com/Attrivishal/server-health-check/blob/main/src/health_monitor.py#L243-L279)), the pool is strictly **bounded**:

```python
self._pool = pool_factory(
    conninfo=database_url,
    min_size=1,
    max_size=4,
    timeout=timeout,  # default 5.0 seconds
    open=True,
)
```

Keeping `min_size=1` and `max_size=4` ensures at least one warm connection is ready while guaranteeing that a single monitor container never opens more than four simultaneous PostgreSQL sessions. When `run_monitor()` shuts down, `history.close()` calls `self._pool.close()`, cleanly closing all pooled connections.

## Database URL Resolution (`DATABASE_URL` and `DB_HOST`)

`resolve_database_url()` ([`src/health_monitor.py`](https://github.com/Attrivishal/server-health-check/blob/main/src/health_monitor.py#L353-L368)) supports two ways to configure PostgreSQL:
1. **Direct `DATABASE_URL`:** Used in local Docker Compose (`compose.yaml` `postgres-integration` profile) and GitHub Actions CI (`tests.yml`), e.g., `postgresql://healthcheck:...@127.0.0.1:5432/healthcheck`.
2. **Component `DB_*` variables (`DB_HOST`, `DB_PORT`, `DB_NAME`, `DB_USER`, `DB_PASSWORD`, `DB_SSLMODE`):** Used in the AWS ECS task definition (`infra/aws/ecs.tf`), where AWS injects the DB password from Secrets Manager and `resolve_database_url()` safely URL-encodes credentials (`quote_plus`) and appends `?sslmode=require` by default.

## Fail-Fast Startup and No Silent SQLite Fallback

When `create_history_store()` ([`src/health_monitor.py`](https://github.com/Attrivishal/server-health-check/blob/main/src/health_monitor.py#L371-L392)) sees a non-empty `database_url`, it enforces two strict safety rules:
1. **Cloud authentication required:** Both `STATUS_AUTH_USER` and `STATUS_AUTH_PASSWORD` must be non-empty, or startup raises `ValueError` immediately.
2. **Schema verification (`_verify_schema`):** `PostgresHistoryStore` queries `information_schema.tables` to confirm both `checks` and `transitions` exist. If either table is missing, it closes the pool and raises `RuntimeError` rather than starting.

Why does the monitor **never silently fall back to SQLite** when PostgreSQL fails? In a cloud container, silent fallback would hide a broken database connection while writing all incident history to an ephemeral container disk that disappears on the next restart—causing silent data loss.

## Tracing `PostgresHistoryStore` Writes, Retention, and RDS Concepts

When `record_check()` or `record_transition()` runs, it borrows a connection via `with self._pool.connection() as conn, conn.cursor() as cur:`, executes parameterized `%s` SQL (preventing SQL injection), commits, and returns the connection to the pool. Note an important difference from Chapter 10: `PostgresHistoryStore.prune()` is currently a no-op (`return None`), meaning automated 30-day pruning is implemented for SQLite only (`[IMPLEMENTED]` in `HistoryStore`, not in `PostgresHistoryStore`).

In the repository's AWS Terraform (`[TERRAFORM SOURCE ONLY]` / `[NOT DEPLOYED]`), [`infra/aws/rds.tf`](https://github.com/Attrivishal/server-health-check/blob/main/infra/aws/rds.tf) configures Amazon RDS PostgreSQL 16 with:
- **`manage_master_user_password = true`:** AWS Secrets Manager generates and rotates the master password so no DB password is stored in Terraform state.
- **`rds.force_ssl = 1`:** Enforces encrypted TLS connections via DB parameter group, matching `DB_SSLMODE=require`.
- **`storage_encrypted = true` & `backup_retention_period = 7`:** Enables encryption at rest and automated 7-day RDS backups (though live RDS snapshot restore has **not** been executed).

## Pool Saturation, Write Failures, and SQLite vs. PostgreSQL vs. Redis

If PostgreSQL becomes unreachable or stalls longer than `timeout=5.0` seconds, `self._pool.connection()` raises a pool timeout exception rather than blocking forever or spawning unlimited connections. Compare the three storage technologies in this repository:
- **SQLite (`HistoryStore`):** Single local file, auto-pruned (`30` days), ideal for local single-container runs.
- **PostgreSQL (`PostgresHistoryStore`):** Shared client-server RDBMS with bounded `psycopg_pool`, TLS, and durable cloud storage.
- **Redis (`compose.yaml`):** In-memory store currently used only as a monitored TCP target (`:6379`), not as history storage.

## Production Scenario: Database Outage and Pool Saturation

During a maintenance window, a PostgreSQL instance restarts and stops accepting connections on port `5432` for 20 seconds. Inside a running `PostgresHistoryStore`, `record_check()` attempts to borrow a healthy connection from `self._pool`; after `timeout=5.0` seconds, `psycopg_pool` raises a timeout error instead of hanging the process or leaking connections. If the monitor itself starts up while PostgreSQL is still offline—or before `migrations/001_init.sql` has been applied—`PostgresHistoryStore.__init__()` fails fast at startup and exits, allowing ECS or Docker to surface the database problem immediately rather than silently dropping cloud telemetry into SQLite.

---

## 1. Chapter Summary
**PostgreSQL 16** provides durable, multi-connection cloud persistence through `PostgresHistoryStore` (`src/health_monitor.py`). Using `psycopg` and a bounded `psycopg_pool.ConnectionPool` (`min_size=1`, `max_size=4`, `timeout=5.0`), the monitor reuses authenticated TLS connections across 9-second probe cycles, resolves `DATABASE_URL` or `DB_*` environment variables (`sslmode=require`), verifies schema presence on startup, and fails fast without ever falling back silently to SQLite.

## 2. Key Terms
- **`psycopg` / `psycopg_pool`:** Modern Python PostgreSQL driver and bounded connection pool.
- **Connection Pool Saturation:** When all `max_size` (`4`) connections are busy longer than `timeout` (`5.0s`).
- **Fail-Fast Startup:** Exiting immediately at boot when required DB connectivity, schema, or auth is missing.
- **SSL Enforcement (`sslmode=require` / `rds.force_ssl`):** Requiring encrypted TLS connections between client and database.

## 3. Architecture Decision
**Decision:** Use a bounded `psycopg_pool.ConnectionPool(min_size=1, max_size=4)` and fail startup immediately if PostgreSQL or its schema is unavailable, with zero fallback to SQLite.
**Why:** Reuses expensive TCP/TLS/auth sessions across probe cycles, caps RDS connection pressure, and guarantees cloud telemetry is never silently lost in container-local SQLite files.

## 4. Failure Model
- **Missing `checks`/`transitions` tables:** `_verify_schema()` closes the pool and raises `RuntimeError`.
- **Missing `STATUS_AUTH_*` in cloud mode:** `create_history_store()` raises `ValueError` before opening servers.
- **Database stall (`> 5.0s`):** Pool checkout times out instead of hanging threads indefinitely.

## 5. Production Exercise
Run the mocked PostgreSQL pool and fail-fast unit tests in [`tests/test_monitor.py`](https://github.com/Attrivishal/server-health-check/blob/main/tests/test_monitor.py) and inspect the CI-only integration test in [`tests/test_postgres_integration.py`](https://github.com/Attrivishal/server-health-check/blob/main/tests/test_postgres_integration.py):

```bash
python3 -m unittest tests.test_monitor.ReliabilityAndShutdownTests.test_create_history_store_never_falls_back_to_sqlite tests.test_monitor.ReliabilityAndShutdownTests.test_postgres_store_missing_schema_fails_fast_and_closes_pool tests.test_monitor.ReliabilityAndShutdownTests.test_postgres_store_uses_pool_factory_and_closes_cleanly -v
```

You can also run the full live PostgreSQL 16 integration profile locally with Docker via `docker compose --profile postgres-integration up --abort-on-container-exit --exit-code-from postgres-integration-test`.

## 6. Interview Explanation
> *"In cloud mode, `PostgresHistoryStore` uses `psycopg_pool.ConnectionPool` bounded to 1–4 connections so we reuse TCP/TLS sessions across 9-second probe cycles instead of reconnecting on every write. On startup, `create_history_store()` requires Basic Auth credentials, verifies `checks` and `transitions` tables exist, and fails fast—never silently falling back to SQLite where ephemeral container disks would lose incident history."*

## 7. Review Questions
1. Why does `PostgresHistoryStore` use `psycopg_pool.ConnectionPool` with `max_size=4` instead of opening a new connection per `record_check()`?
2. What three checks must pass in `create_history_store()` and `PostgresHistoryStore` before cloud mode starts?
3. Why is silent fallback from PostgreSQL to SQLite dangerous in a containerized cloud environment?

## 8. Next Chapter Link
Next: **Chapter 12: Schema Migrations** (`12-schema-migrations.md`), where we examine `migrations/001_init.sql`, `src/migrate.py`, idempotent DDL, and why migrations run in a separate one-off ECS task before deployment.

## 9. Sources and Evidence
- **`PostgresHistoryStore`, `resolve_database_url`, `create_history_store`:** [`src/health_monitor.py`](https://github.com/Attrivishal/server-health-check/blob/main/src/health_monitor.py#L243-L392) `[IMPLEMENTED AND TESTED]`
- **Pinned PostgreSQL packages:** [`requirements.txt`](https://github.com/Attrivishal/server-health-check/blob/main/requirements.txt) (`psycopg[binary]==3.3.11`, `psycopg-pool==3.3.4`) `[IMPLEMENTED AND TESTED]`
- **PostgreSQL unit & CI integration tests:** [`tests/test_monitor.py`](https://github.com/Attrivishal/server-health-check/blob/main/tests/test_monitor.py), [`tests/test_postgres_integration.py`](https://github.com/Attrivishal/server-health-check/blob/main/tests/test_postgres_integration.py), [`.github/workflows/tests.yml`](https://github.com/Attrivishal/server-health-check/blob/main/.github/workflows/tests.yml) (`postgres-integration` job, run `53267281225`) `[CI-VERIFIED]`
- **AWS RDS & Secrets Manager configuration:** [`infra/aws/rds.tf`](https://github.com/Attrivishal/server-health-check/blob/main/infra/aws/rds.tf), [`infra/aws/ecs.tf`](https://github.com/Attrivishal/server-health-check/blob/main/infra/aws/ecs.tf) `[TERRAFORM SOURCE ONLY]` / `[NOT DEPLOYED]`
- **Not verified:** Live AWS RDS `manage_master_user_password` rotation, live `rds.force_ssl=1` handshakes, and live RDS snapshot backup/restore execution.


---

# Chapter 12: Schema Migrations

In Chapter 11, we saw that `PostgresHistoryStore` refuses to start if the `checks` and `transitions` tables are missing from PostgreSQL. Unlike SQLite—where `HistoryStore` creates tables locally on a single file—a shared cloud database cannot rely on application containers casually altering tables every time they boot. **Schema migrations** solve this by turning database structure changes into versioned, repeatable, and controlled steps. This chapter explains schema migrations from first principles and traces `migrations/001_init.sql`, `src/migrate.py`, and the repository's one-off migration workflow.

## Schemas, DDL, DML, and Idempotent Migrations

SQL statements fall into two main categories:
- **DML (Data Manipulation Language):** Reads or modifies rows inside existing tables (`SELECT`, `INSERT`, `UPDATE`, `DELETE`). The monitor runs DML on every 9-second probe cycle.
- **DDL (Data Definition Language):** Creates or changes the structure (*schema*) of the database itself (`CREATE TABLE`, `CREATE INDEX`, `ALTER TABLE`, `DROP TABLE`).

A **migration** is a versioned DDL script—such as [`migrations/001_init.sql`](https://github.com/Attrivishal/server-health-check/blob/main/migrations/001_init.sql)—that moves a database from one known structural state to the next. Because deployment pipelines may re-run a step after a network blip, good migrations are **idempotent**: running the same script twice produces the exact same final schema without crashing. In `001_init.sql`, every statement uses `IF NOT EXISTS`:

```sql
CREATE TABLE IF NOT EXISTS checks (
    id BIGSERIAL PRIMARY KEY,
    timestamp TIMESTAMPTZ NOT NULL,
    service TEXT NOT NULL,
    status TEXT NOT NULL,
    latency_ms DOUBLE PRECISION NOT NULL,
    consecutive_failures INTEGER NOT NULL,
    detail TEXT NOT NULL
);
CREATE INDEX IF NOT EXISTS checks_timestamp_idx ON checks(timestamp);
```

Along with `transitions` and `transitions_timestamp_idx`, `001_init.sql` can be executed safely on an empty database or an already-migrated database without error.

## Inside `src/migrate.py` and Transaction Behavior

[`src/migrate.py`](https://github.com/Attrivishal/server-health-check/blob/main/src/migrate.py#L1-L49) is a dedicated, 49-line Python entry point (`python -m src.migrate`) designed to apply `migrations/001_init.sql` and exit cleanly:
1. `main()` resolves the database connection string via `resolve_database_url()` (supporting either `DATABASE_URL` or `DB_HOST`/`DB_PASSWORD` with `sslmode=require`) and locates `MIGRATION_FILE` (defaulting to `/app/migrations/001_init.sql`, copied into the container in `Dockerfile`).
2. `run_migrations()` checks that `database_url` is non-empty and the SQL file exists, raising `ValueError` immediately if either is missing.
3. It opens a `psycopg` connection (`with connect(database_url) as conn:`), runs `conn.execute(sql)`, and calls `conn.commit()`.

Because PostgreSQL supports **transactional DDL**, if any statement inside `001_init.sql` fails (for instance, due to a syntax error or permission denial), `conn.commit()` is never reached and PostgreSQL rolls back the entire migration cleanly—leaving no half-applied schema.

## Migration Ordering: One-Off Task vs. Application-Start Migrations

| Strategy | How It Works | Why This Repository Chose One-Off Migrations |
|---|---|---|
| **Auto-migrate inside app startup** | Every monitor container runs `CREATE/ALTER TABLE` when booting. | Dangerous at scale: multiple replicas race on DDL locks, and app runtime needs elevated schema-altering privileges. |
| **Separate migration step (`src/migrate.py`)** | A dedicated task runs `python -m src.migrate` and exits `0` *before* the app deploys. | **Chosen:** Eliminates race conditions, separates schema changes from traffic serving, and fails the deploy before broken containers roll out. |

In this repository, migrations run before tests or service updates in all three environments:
- **Docker Compose (`postgres-integration` profile, `[CI-VERIFIED]` / `[IMPLEMENTED]`):** Mounts `./migrations:/docker-entrypoint-initdb.d:ro` so Postgres initializes tables before `postgres-integration-test` runs.
- **GitHub Actions CI (`postgres-integration` job, `[CI-VERIFIED]`):** Applies `migrations/001_init.sql` to `postgres:16-alpine` before executing `tests/test_postgres_integration.py`.
- **AWS ECS (`[TERRAFORM SOURCE ONLY]` / `[NOT DEPLOYED]`):** [`infra/aws/ecs.tf`](https://github.com/Attrivishal/server-health-check/blob/main/infra/aws/ecs.tf#L27-L61) defines a dedicated `aws_ecs_task_definition.migrate` (`command = ["python", "-m", "src.migrate"]`, `readonlyRootFilesystem = true`, `drop = ["ALL"]`), and [`.github/workflows/deploy-aws-oidc.yml`](https://github.com/Attrivishal/server-health-check/blob/main/.github/workflows/deploy-aws-oidc.yml#L117-L139) runs `aws ecs run-task`, waits for `tasks-stopped`, and aborts the deployment if `exitCode != 0`.

## Schema Evolution, Backward Compatibility, and Rollback Limitations

This repository uses **forward-only migrations** (`001_init.sql` is the single initial schema). In real production systems, evolving a schema safely requires **backward compatibility**:
- **Safe (additive) change:** Adding a nullable column (`002_add_notes.sql`) allows old running monitor containers and new containers to coexist during a rolling deployment.
- **Unsafe (breaking) change:** Renaming or dropping a column breaks old code immediately and makes rolling back the application impossible without restoring a backup.

For that reason, production teams always take a **database snapshot/backup before destructive schema changes** (`[DOCUMENTED]` in `docs/production-requirements.md`, though RDS backup/restore has **not** been executed live on AWS).

## Production Scenario: A Failed Migration Blocks a Bad Rollout

Suppose an engineer adds a new SQL migration with a typo and triggers `deploy-aws-oidc.yml` (`[TERRAFORM SOURCE ONLY]` / `[NOT DEPLOYED]`). The workflow builds and scans the image, pushes it to ECR, and launches the one-off `migrate` ECS task. Inside `src/migrate.py`, PostgreSQL rejects the invalid SQL, rolls back the transaction, and exits with a non-zero exit code. Because the workflow checks `EXIT_CODE != "0"`, it aborts immediately **before** updating the running ECS service—leaving the healthy previous version of the monitor serving traffic untouched.

---

## 1. Chapter Summary
**Schema migrations** apply versioned, idempotent DDL (`migrations/001_init.sql` using `CREATE TABLE IF NOT EXISTS` and `CREATE INDEX IF NOT EXISTS`) inside a PostgreSQL transaction via [`src/migrate.py`](https://github.com/Attrivishal/server-health-check/blob/main/src/migrate.py). By running migrations in a dedicated step or one-off ECS task *before* updating the application service, deployments avoid DDL race conditions and block broken rollouts before live traffic is affected.

## 2. Key Terms
- **DDL vs. DML:** Structural database commands (`CREATE`, `ALTER`) versus row-level data commands (`SELECT`, `INSERT`).
- **Idempotent Migration:** A migration script that can be run multiple times safely without errors (`IF NOT EXISTS`).
- **Forward-Only Migration:** Advancing schemas through new numbered files (`001_...`, `002_...`) rather than relying on destructive rollbacks.
- **Transactional DDL:** PostgreSQL's ability to roll back failed schema changes atomically.

## 3. Architecture Decision
**Decision:** Isolate PostgreSQL schema initialization into a standalone `src/migrate.py` runner (invoked before tests in CI and as a one-off `migrate` ECS task in `deploy-aws-oidc.yml`) rather than running `CREATE TABLE` inside `PostgresHistoryStore.__init__()`.
**Why:** Prevents concurrent startup race conditions across replicas, enforces clean separation between schema management and app runtime, and stops failed migrations before new app containers roll out.

## 4. Failure Model
- **Missing `DATABASE_URL` / `DB_HOST`:** `run_migrations()` raises `ValueError` and exits non-zero.
- **Invalid SQL or unreachable DB:** PostgreSQL rolls back the transaction; `deploy-aws-oidc.yml` aborts before touching the ECS service.
- **Migration skipped before app start:** `PostgresHistoryStore._verify_schema()` detects missing tables and fails fast.

## 5. Production Exercise
Run the migration unit test in [`tests/test_monitor.py`](https://github.com/Attrivishal/server-health-check/blob/main/tests/test_monitor.py) and inspect [`migrations/001_init.sql`](https://github.com/Attrivishal/server-health-check/blob/main/migrations/001_init.sql):

```bash
python3 -m unittest tests.test_monitor.NetworkCheckTests.test_migrate_requires_database_url_and_executes_sql -v
```

Observe how `run_migrations()` rejects an empty `DATABASE_URL` with `ValueError` and executes + commits the SQL file when given a valid connector.

## 6. Interview Explanation
> *"We keep PostgreSQL schema changes in idempotent, versioned SQL files (`migrations/001_init.sql`) executed by a dedicated `src/migrate.py` runner before the application deploys—not inside app startup. Because PostgreSQL supports transactional DDL, a failed migration rolls back cleanly and exits non-zero, halting the ECS deployment before the running service is replaced."*

## 7. Review Questions
1. Why does `migrations/001_init.sql` use `CREATE TABLE IF NOT EXISTS` and `CREATE INDEX IF NOT EXISTS`?
2. Why is running migrations inside a one-off ECS task safer than running `CREATE TABLE` inside `PostgresHistoryStore.__init__()`?
3. Why can't you always simply roll back application code after a destructive database migration (like `DROP COLUMN`)?

## 8. Next Chapter Link
Next: **Chapter 13: Application & Supply-Chain Security** (`13-app-and-supply-chain-security.md`), where we examine HTTP Basic Auth (`hmac.compare_digest`), URL sanitization, Secrets Manager, Trivy, CodeQL, Checkov, and `SECURITY.md`.

## 9. Sources and Evidence
- **Migration runner & SQL schema:** [`src/migrate.py`](https://github.com/Attrivishal/server-health-check/blob/main/src/migrate.py) (`run_migrations`, `main`), [`migrations/001_init.sql`](https://github.com/Attrivishal/server-health-check/blob/main/migrations/001_init.sql) `[IMPLEMENTED AND TESTED]`
- **Migration & Postgres CI tests:** [`tests/test_monitor.py`](https://github.com/Attrivishal/server-health-check/blob/main/tests/test_monitor.py) (`test_migrate_requires_database_url_and_executes_sql`), [`tests/test_postgres_integration.py`](https://github.com/Attrivishal/server-health-check/blob/main/tests/test_postgres_integration.py), [`.github/workflows/tests.yml`](https://github.com/Attrivishal/server-health-check/blob/main/.github/workflows/tests.yml) (`postgres-integration`, run `53267281225`) `[CI-VERIFIED]`
- **ECS migration task & OIDC deploy step:** [`infra/aws/ecs.tf`](https://github.com/Attrivishal/server-health-check/blob/main/infra/aws/ecs.tf#L27-L61), [`.github/workflows/deploy-aws-oidc.yml`](https://github.com/Attrivishal/server-health-check/blob/main/.github/workflows/deploy-aws-oidc.yml#L117-L139) `[TERRAFORM SOURCE ONLY]` / `[NOT DEPLOYED]`
- **Not verified:** Live AWS ECS `run-task` execution of `src.migrate` against Amazon RDS, and live RDS backup/restore prior to schema changes.


---

# Chapter 13: Application and Supply-Chain Security

A monitoring system sits at a privileged vantage point: it knows every critical endpoint in your organization, holds database credentials, and exposes live operational status. If an attacker compromises the monitor or its delivery pipeline, they gain reconnaissance into your infrastructure—or worse, a foothold inside your private network. This chapter explains security from first principles and examines every protective layer in **Server Health Check**, from constant-time password checks in Python to container hardening, supply-chain scanning, and source-only cloud IAM boundaries.

## Security Foundations: CIA, Identity, and Least Privilege

Security rests on three core properties: **Confidentiality** (only authorized parties can read data), **Integrity** (data and code cannot be tampered with), and **Availability** (authorized users can reach the service). Two distinct mechanisms enforce access:
- **Authentication:** Verifying *who* is making a request (for example, checking a username and password or an OIDC token).
- **Authorization:** Deciding *what* an authenticated identity is allowed to do (for example, `github-plan` can only read AWS state, whereas `github-deploy` can update ECS).

Across every layer, **least privilege** means granting each process, container, user, and CI job only the minimum permissions required to do its job—nothing more.

## Application Security in `src/health_monitor.py`

### HTTP Basic Authentication and `hmac.compare_digest`
`DedicatedServer` ([`src/health_monitor.py`](https://github.com/Attrivishal/server-health-check/blob/main/src/health_monitor.py#L813-L855)) serves `/health`, `/metrics`, `/`, and `/api/status`. The `/health` endpoint remains unauthenticated so Docker, Kubernetes, and load balancers can probe liveness. When `STATUS_AUTH_USER` or `METRICS_AUTH_USER` is set—and *mandatorily* whenever cloud `DATABASE_URL` mode is enabled—all other paths require **HTTP Basic Authentication**.

In `_authorized()` (L813–L830), the server decodes the `Authorization: Basic ...` header and verifies the credentials using **`hmac.compare_digest(provided, expected)`** rather than `provided == expected`:
- **Why constant-time comparison matters:** A standard `==` comparison stops at the first mismatched byte, taking slightly fewer nanoseconds for wrong prefixes than right prefixes. An attacker measuring thousands of response times (**timing side-channel attack**) can guess passwords byte by byte. `hmac.compare_digest()` takes the same amount of time regardless of where characters differ.

### Limitations of Basic Auth vs. Enterprise SSO
Basic Authentication is simple and requires zero external identity servers, making it suitable for local or single-operator prototypes. However, it has real limitations: static shared passwords have no MFA, no automatic short-lived token expiration, and no per-user audit trail or role-based access control. In enterprise production, Basic Auth should be replaced by **OIDC / SSO** (such as Amazon Cognito, Okta, or an Identity-Aware Proxy at the load balancer `[FUTURE IMPROVEMENT]`).

### URL Credential Sanitization and Secret Handling
Because monitoring configs might accidentally include URLs like `https://user:secret@api.example.com/health`, `_sanitize_target()` ([L779–L786](https://github.com/Attrivishal/server-health-check/blob/main/src/health_monitor.py#L779-L786)) parses HTTP URLs with `urlsplit()` and strips `username` and `password` before returning `/api/status`. Secrets (`.env`, `*.tfvars`, `*.tfstate*`) are excluded in `.gitignore` and passed via environment variables or AWS Secrets Manager rather than committed to source control.

## Container, Kubernetes, and AWS Security Boundaries

| Layer | Security Controls in This Repository | Status |
|---|---|---|
| **Docker & Compose** | Non-root `USER 10001:10001`, `apt-get upgrade -y`, `128.0.0.1` host port binding, `TEST_CONTROL_ENABLED=false` default | `[IMPLEMENTED AND TESTED]` / `[CI-VERIFIED]` |
| **Kubernetes Helm Chart** | `runAsNonRoot: true`, `runAsUser: 10001`, `readOnlyRootFilesystem: true`, `capabilities.drop: ["ALL"]`, writable `/tmp` `emptyDir` | `[CI-VERIFIED]` (via `helm-kind-smoke`) |
| **AWS Infrastructure** | Private subnets for ECS & RDS, chained Security Groups (`ALB → ECS → RDS:5432`), TLS 1.3 ALB + HTTP→HTTPS redirect, KMS-encrypted S3 state, `rds.force_ssl=1`, `manage_master_user_password=true`, Secrets Manager, OIDC roles refusing `:root` | `[TERRAFORM SOURCE ONLY]` / `[NOT DEPLOYED]` |

Notice the difference between **application security** (code-level checks like `hmac.compare_digest` and `_sanitize_target`) and **infrastructure security** (network segmentation, read-only root filesystems, dropped Linux capabilities, and IAM boundaries). Both are necessary: if an attacker bypasses a web check, a non-root, read-only container in a private subnet limits the blast radius.

## Software Supply-Chain Security & DevSecOps CI

Modern breaches often target **dependencies and CI pipelines** rather than application code directly (**supply-chain attacks**). This repository defends its build and IaC pipeline through multiple `[CI-VERIFIED]` gates in [`.github/workflows/tests.yml`](https://github.com/Attrivishal/server-health-check/blob/main/.github/workflows/tests.yml), [`codeql.yml`](https://github.com/Attrivishal/server-health-check/blob/main/.github/workflows/codeql.yml), [`.github/dependabot.yml`](https://github.com/Attrivishal/server-health-check/blob/main/.github/dependabot.yml), and [`SECURITY.md`](https://github.com/Attrivishal/server-health-check/blob/main/SECURITY.md):
- **Pinned runtime dependencies:** `requirements.txt` pins exact `psycopg` and `psycopg-pool` versions.
- **Trivy (Container & Terraform):** Scans both the built Docker image and `infra/aws` for `HIGH,CRITICAL` CVEs and misconfigurations, uploading **SARIF** reports and failing CI on unfixed/misconfigured findings.
- **CodeQL SAST & Ruff:** Static analysis scans Python and GitHub Actions workflows for injection, unsafe permissions, and lint defects.
- **TFLint & Checkov:** Validate Terraform against AWS rulesets and policy-as-code checks.
- **Dependabot & `SECURITY.md`:** Weekly automated dependency PRs plus private vulnerability reporting via GitHub Security Advisories.
- **Immutable ECR tags (`[TERRAFORM SOURCE ONLY]`):** Prevents overwriting an existing image tag (`sha-*`) in production.

## Production Scenario: Leaked URL Password & Vulnerable Base Image

Suppose an engineer temporarily configures a health check URL containing an API password (`https://svc:prodpass123@internal.api/health`) and pushes a Docker build containing an unpatched OpenSSL vulnerability in `python:3.12-slim`. Two defenses catch both risks automatically: `_sanitize_target()` strips `svc:prodpass123@` from `/api/status` so operators viewing the dashboard never see the credential, while `trivy-container-scan` in GitHub Actions detects the `HIGH` CVE during CI (`apt-get upgrade -y` patches OS packages at build time, and Trivy blocks any remaining unpatched `HIGH,CRITICAL` image from passing).

---

## 1. Chapter Summary
Security in **Server Health Check** spans application code (`hmac.compare_digest` Basic Auth, `_sanitize_target`, fail-fast cloud auth), hardened containers (`UID 10001`, `readOnlyRootFilesystem`, dropped Linux capabilities), `[TERRAFORM SOURCE ONLY]` AWS boundaries (private subnets, chained Security Groups, TLS 1.3, Secrets Manager, KMS S3 state, keyless OIDC), and `[CI-VERIFIED]` supply-chain gates (pinned `requirements.txt`, Trivy SARIF, CodeQL, Ruff, TFLint, Checkov, Dependabot, `SECURITY.md`).

## 2. Key Terms
- **Authentication vs. Authorization:** Verifying identity versus enforcing what that identity may access.
- **`hmac.compare_digest`:** Constant-time string/byte comparison that prevents timing side-channel attacks.
- **Target Sanitization:** Removing embedded credentials from URLs before exposing them via `/api/status`.
- **SARIF:** Standard Static Analysis Results Interchange Format uploaded by Trivy/CodeQL to GitHub Security.
- **Least Privilege:** Restricting users, containers, security groups, and IAM roles to the minimum required permissions.

## 3. Architecture Decision
**Decision:** Combine stdlib constant-time Basic Auth and URL sanitization at the app layer with non-root/read-only container isolation and automated CI security scanning (Trivy, CodeQL, Checkov, TFLint).
**Why:** Protects local and CI-verified workloads with zero external auth dependencies while clearly documenting that enterprise deployments require OIDC/SSO (`[FUTURE IMPROVEMENT]`).

## 4. Failure Model
- **Missing `STATUS_AUTH_*` in cloud mode:** `create_history_store()` refuses to start (`ValueError`).
- **Invalid Basic Auth header:** `DedicatedServer` returns `HTTP 401` with `WWW-Authenticate`.
- **`HIGH` or `CRITICAL` CVE / IaC misconfiguration:** `trivy-container-scan` and `trivy-terraform-scan` exit `1` and fail CI.

## 5. Production Exercise
Run the Basic Auth and URL sanitization unit tests in [`tests/test_monitor.py`](https://github.com/Attrivishal/server-health-check/blob/main/tests/test_monitor.py), and run Ruff lint locally:

```bash
python3 -m unittest tests.test_monitor.FoundationTests.test_status_basic_auth_accepts_and_rejects_credentials tests.test_monitor.NetworkCheckTests.test_status_api_exposes_sanitized_targets_and_thresholds -v && ruff check --no-cache --config pyproject.toml src tests
```

Notice how `/health` remains accessible without credentials while `/api/status` enforces Basic Auth and strips `supersecret`.

## 6. Interview Explanation
> *"We apply defense in depth: the Python app uses `hmac.compare_digest` for constant-time Basic Auth, enforces auth in cloud mode, and strips embedded URL credentials in `_sanitize_target()`. Containers run as non-root UID 10001 with `readOnlyRootFilesystem` and dropped capabilities in Helm/ECS, and our CI pipeline enforces Ruff, CodeQL SAST, Trivy image/Terraform SARIF gates, TFLint, and Checkov—while documenting that Basic Auth should be replaced by OIDC/SSO for enterprise multi-user access."*

## 7. Review Questions
1. Why does `_authorized()` use `hmac.compare_digest()` instead of Python's `==` operator?
2. Why does `/health` bypass Basic Authentication on `DedicatedServer` while `/api/status` and `/metrics` enforce it?
3. What is the difference between what Trivy scans and what CodeQL scans in this repository?

## 8. Next Chapter Link
Next: **Chapter 14: Prometheus Metrics** (`14-prometheus-metrics.md`), where we examine pull-based metrics, counters, gauges, one-hot status encoding, and `monitor_probe_freshness_seconds`.

## 9. Sources and Evidence
- **App auth, sanitization & threat model:** [`src/health_monitor.py`](https://github.com/Attrivishal/server-health-check/blob/main/src/health_monitor.py) (`_sanitize_target` L779–L786, `DedicatedServer._authorized` L813–L830), [`docs/threat-model.md`](https://github.com/Attrivishal/server-health-check/blob/main/docs/threat-model.md) `[IMPLEMENTED AND TESTED]`
- **Container & Helm security:** [`Dockerfile`](https://github.com/Attrivishal/server-health-check/blob/main/Dockerfile#L23), [`deploy/helm/server-health-check/values.yaml`](https://github.com/Attrivishal/server-health-check/blob/main/deploy/helm/server-health-check/values.yaml) `[CI-VERIFIED]`
- **DevSecOps CI & SAST:** [`.github/workflows/tests.yml`](https://github.com/Attrivishal/server-health-check/blob/main/.github/workflows/tests.yml) (run `53267281225`), [`.github/workflows/codeql.yml`](https://github.com/Attrivishal/server-health-check/blob/main/.github/workflows/codeql.yml) (run `53267281188`), [`.github/dependabot.yml`](https://github.com/Attrivishal/server-health-check/blob/main/.github/dependabot.yml), [`SECURITY.md`](https://github.com/Attrivishal/server-health-check/blob/main/SECURITY.md) `[CI-VERIFIED]`
- **AWS security architecture:** [`infra/aws/`](https://github.com/Attrivishal/server-health-check/tree/main/infra/aws), [`infra/bootstrap/`](https://github.com/Attrivishal/server-health-check/tree/main/infra/bootstrap), [`.github/workflows/deploy-aws-oidc.yml`](https://github.com/Attrivishal/server-health-check/blob/main/.github/workflows/deploy-aws-oidc.yml) `[TERRAFORM SOURCE ONLY]` / `[NOT DEPLOYED]`
- **Not verified:** Enterprise OIDC/SSO integration (`[FUTURE IMPROVEMENT]`) and live AWS IAM/Secrets Manager/KMS enforcement (`[NOT DEPLOYED]`).


---

# Chapter 14: Prometheus Metrics

Logs and SQLite/PostgreSQL tables tell you *what happened at a specific moment*. When you want to draw a graph of latency over the last hour, count failure rates per second, or trigger an alert when a monitor freezes, you need **time-series metrics**. This chapter explains metrics from first principles, contrasts pull-based Prometheus scraping with push models, examines every metric emitted by `Metrics` in [`src/health_monitor.py`](https://github.com/Attrivishal/server-health-check/blob/main/src/health_monitor.py#L88-L175), and clarifies an important naming discrepancy between documentation and source code.

## Metrics, Time Series, Labels, and Pull vs. Push

A **metric** is a numeric measurement tracked over time. Each individual measurement at a timestamp is a **sample**, and a stream of samples identified by a metric name plus key-value **labels** (such as `service="web"` and `status="healthy"`) forms a **time series**.

Monitoring systems collect metrics in two ways:
- **Push-based:** The application actively sends metrics to a collector. If the collector is overloaded or unreachable, the application must queue or drop metrics.
- **Pull-based (Prometheus):** The application simply exposes an HTTP text endpoint (`/metrics` on port `9090`), and **Prometheus** scrapes (`GET`) that **scrape target** on a fixed **scrape interval** (`scrape_interval: 5s` in [`observability/prometheus/prometheus.yml`](https://github.com/Attrivishal/server-health-check/blob/main/observability/prometheus/prometheus.yml#L2)). Pull-based scraping automatically reveals if a target is down (`up == 0`) without the target needing to know Prometheus's address.

## Metric Types: Counters, Gauges, and Histograms

Prometheus defines core metric types with distinct mathematical rules:
- **Counter:** A cumulative number that only goes up (or resets to `0` when the process restarts), such as `monitor_check_cycles_total` or `monitor_checks_total`. You never chart a raw counter directly for rate; you apply `rate()` or `increase()` in PromQL.
- **Gauge:** A value that can go up or down at any moment, such as `monitor_uptime_seconds`, `monitor_consecutive_failures`, or `monitor_probe_freshness_seconds`.
- **Histogram:** Counts observations into cumulative buckets (`_bucket`) so Prometheus can compute percentiles across multiple servers. Notably, `Server Health Check` does **not** emit Prometheus histogram buckets; instead, `Metrics.render()` computes `avg`, `p50`, `p95`, and `p99` gauges in Python across a rolling window of the last `100` latency samples per service (`self.latencies[service][-100:]`).

## Label Cardinality and High-Cardinality Risks

Every unique combination of label values creates a separate time series in Prometheus's memory. **Cardinality** is the number of unique time series. Using bounded labels like `service` (3–8 targets) and `status` (6 statuses) produces low cardinality (`8 * 6 = 48` series). By contrast, putting unbounded values like `detail` error strings, URLs with query IDs, or timestamps into labels would explode cardinality and crash Prometheus with out-of-memory errors.

## One-Hot Encoding and the Metrics Contract

Inside `Metrics.render()` ([`src/health_monitor.py`](https://github.com/Attrivishal/server-health-check/blob/main/src/health_monitor.py#L121-L175)), `monitor_service_status` uses **one-hot encoding**:

```python
for service, active_status in sorted(self.current_status.items()):
    for candidate in SERVICE_STATUSES:
        value = 1 if candidate == active_status else 0
        lines.append(
            f'monitor_service_status{{service="{service}",status="{candidate}"}} {value}'
        )
```

Instead of encoding `healthy=1, unhealthy=2`, each service emits six `0`/`1` gauges—one per possible status. This makes PromQL queries (`monitor_service_status{status="unhealthy"} == 1` or `sum(monitor_service_status{status="healthy"})`) readable without magic integers.

### Complete Verified Metric Inventory (`src/health_monitor.py` L132–L175)
- `monitor_uptime_seconds` (gauge): Process uptime since startup.
- `monitor_check_cycles_total` (counter): Completed 9-second probe cycles.
- `monitor_checks_total{service,status}`: Total probes per service and resulting status.
- `monitor_service_status{service,status}` (gauge): One-hot active status (`1` or `0`).
- `monitor_consecutive_failures{service}`: Current consecutive failure count. *(Source-of-truth note: Some external project briefs refer to `monitor_service_failures_total`, which does **not** exist in `src/health_monitor.py`; the implemented metric is `monitor_consecutive_failures`.)*
- `monitor_probe_latency_ms_{avg,p50,p95,p99}{service}`: Rolling 100-sample latency statistics.
- `monitor_probe_freshness_seconds{service}`: Seconds elapsed since the service's last completed check.
- `monitor_state_transitions_total{service,event}`: Transition event counts (`starting`, `ready`, `degraded`, `suspect`, `unhealthy`, `recovered`).
- `monitor_alerts_sent_total{service,event,outcome}`: Background webhook delivery outcomes (`sent` or `failed`).

## Tracing a Probe Into `/metrics` and Monitoring the Monitor

1. `check_service()` finishes checking `web` (`healthy`, `3.1 ms`, `0` failures).
2. `run_monitor()` calls `metrics.record_check("web", "healthy", 0, 3.1)`, acquiring `self._lock` (`threading.Lock`) so concurrent HTTP scrapes never read half-updated state.
3. Every `5s`, Prometheus hits `http://monitor:9090/metrics`, triggering `DedicatedServer` to call `metrics.render()`.
4. **Monitoring the monitor:** If the probe loop deadlocks while `:9090` is still answering scrapes, `monitor_probe_freshness_seconds{service="web"}` climbs every 5 seconds (`5s`, `10s`, `35s`...)—exposing the frozen monitor immediately.

## Valid vs. Misleading PromQL Concepts

- **Misleading:** Averaging `monitor_probe_latency_ms_p95` across multiple monitor instances in PromQL (`avg(monitor_probe_latency_ms_p95)`) is mathematically invalid (you cannot average percentiles); for single-monitor setups it is fine, whereas multi-instance setups require true Prometheus histograms (`[FUTURE IMPROVEMENT]`).
- **Valid:** `sum(monitor_service_status{status="unhealthy"})` accurately counts currently unhealthy services thanks to one-hot encoding.

## Production Scenario: When `:9090` Answers Scrapes While Probing Is Frozen

Suppose a blocking bug freezes the probe loop inside `run_monitor()`, while `DedicatedServer` on `:9090` keeps serving HTTP `/metrics`. Prometheus's built-in `up` metric stays `1` because `:9090` still responds! However, `monitor_check_cycles_total` stops incrementing and `monitor_probe_freshness_seconds` rises past `30` seconds—proving why a dedicated freshness gauge is essential to avoid silent false negatives.

---

## 1. Chapter Summary
**Prometheus** pulls plain-text time-series metrics from `:9090/metrics` every `5` seconds (`observability/prometheus/prometheus.yml`). `Metrics` in `src/health_monitor.py` uses `threading.Lock` to safely record counters, one-hot `monitor_service_status` gauges, rolling 100-sample latency statistics, `monitor_consecutive_failures`, `monitor_alerts_sent_total`, and `monitor_probe_freshness_seconds`—which detects a stalled probe loop even when `:9090` stays reachable.

## 2. Key Terms
- **Time Series:** A stream of timestamped numeric samples identified by metric name and label pairs.
- **Pull-Based Scraping:** Prometheus fetching `/metrics` on a fixed `scrape_interval` (`5s`).
- **Cardinality:** Total number of unique label-value combinations; unbounded labels risk Prometheus OOM.
- **One-Hot Encoding:** Representing N mutually exclusive states as N `0`/`1` gauges (`monitor_service_status`).
- **`monitor_probe_freshness_seconds`:** Gauge tracking seconds since each service's last completed check.

## 3. Architecture Decision
**Decision:** Expose one-hot `monitor_service_status` gauges and rolling 100-sample Python percentile gauges on a dedicated `:9090/metrics` server rather than numeric status enums or full Prometheus histogram buckets.
**Why:** One-hot gauges simplify PromQL aggregations, and rolling Python slices keep the zero-dependency exposition format simple for a single monitor instance (noting histogram buckets would be needed for multi-replica aggregation `[FUTURE IMPROVEMENT]`).

## 4. Failure Model
- **Concurrent scrape during write:** Protected by `Metrics._lock` (`threading.Lock`).
- **Probe loop freeze while HTTP server runs:** Caught by rising `monitor_probe_freshness_seconds`.
- **Monitor container crash:** Prometheus scrape fails (`up == 0`), and counters reset to `0` upon restart.

## 5. Production Exercise
Run the metrics unit tests in [`tests/test_monitor.py`](https://github.com/Attrivishal/server-health-check/blob/main/tests/test_monitor.py):

```bash
python3 -m unittest tests.test_monitor.FoundationTests.test_metrics_render_core_series tests.test_monitor.FoundationTests.test_metrics_service_status_is_one_hot_and_updates tests.test_monitor.FoundationTests.test_metrics_export_alert_delivery_outcomes -v
```

Verify that when `web` moves from `healthy` to `unhealthy`, `monitor_service_status{service="web",status="healthy"}` flips from `1` to `0` while `status="unhealthy"` flips from `0` to `1`.

## 6. Interview Explanation
> *"Prometheus scrapes `:9090/metrics` every 5 seconds. We use one-hot encoding for `monitor_service_status` so PromQL can count states with `sum()` and zero magic integers, protect all `Metrics` updates with `threading.Lock`, and expose `monitor_probe_freshness_seconds` so a frozen probe thread is caught even if the HTTP metrics endpoint still answers scrapes."*

## 7. Review Questions
1. Why is one-hot encoding (`0`/`1` per status) easier to query in PromQL than `0=healthy, 1=degraded, 2=unhealthy`?
2. Why would putting raw `detail` error messages into a Prometheus metric label be dangerous?
3. What metric exists in `src/health_monitor.py` instead of `monitor_service_failures_total`?

## 8. Next Chapter Link
Next: **Chapter 15: PromQL and Alert Rules** (`15-promql-and-alert-rules.md`), where we examine `rate()`, `increase()`, `sum()`, and the alert rules in `observability/prometheus/alerts.yml`.

## 9. Sources and Evidence
- **`Metrics` class & exposition format:** [`src/health_monitor.py`](https://github.com/Attrivishal/server-health-check/blob/main/src/health_monitor.py#L88-L175) (`monitor_uptime_seconds`, `monitor_check_cycles_total`, `monitor_checks_total`, `monitor_service_status`, `monitor_consecutive_failures`, `monitor_probe_latency_ms_*`, `monitor_probe_freshness_seconds`, `monitor_state_transitions_total`, `monitor_alerts_sent_total`) `[IMPLEMENTED AND TESTED]`
- **Prometheus scrape config:** [`observability/prometheus/prometheus.yml`](https://github.com/Attrivishal/server-health-check/blob/main/observability/prometheus/prometheus.yml) (`scrape_interval: 5s`, `monitor:9090`), [`docs/images/prometheus-targets.png`](https://github.com/Attrivishal/server-health-check/blob/main/docs/images/prometheus-targets.png) `[IMPLEMENTED]`
- **Metrics unit tests:** [`tests/test_monitor.py`](https://github.com/Attrivishal/server-health-check/blob/main/tests/test_monitor.py) (`test_metrics_render_core_series`, `test_metrics_service_status_is_one_hot_and_updates`, `test_metrics_export_alert_delivery_outcomes`) `[IMPLEMENTED AND TESTED]` / `[CI-VERIFIED]`
- **Discrepancy noted:** `monitor_service_failures_total` does not exist in `src/health_monitor.py`; the implemented metric is `monitor_consecutive_failures`.
- **Cloud infrastructure status:** [`infra/aws/`](https://github.com/Attrivishal/server-health-check/tree/main/infra/aws) and [`infra/bootstrap/`](https://github.com/Attrivishal/server-health-check/tree/main/infra/bootstrap) are `[TERRAFORM SOURCE ONLY]` and `[NOT DEPLOYED]`.
- **Not verified:** Live Prometheus scraping in AWS (`infra/aws/` has no Prometheus/ADOT collector deployed).


---

# Chapter 15: PromQL and Alert Rules

Collecting metrics into Prometheus is only useful if you can query them to answer questions and evaluate conditions automatically. **PromQL (Prometheus Query Language)** lets operators filter, aggregate, and compute rates across time series, while **alert rules** evaluate PromQL expressions every few seconds to detect outages, slowdowns, and stale monitors. This chapter explains PromQL from first principles, walks through every rule in [`observability/prometheus/alerts.yml`](https://github.com/Attrivishal/server-health-check/blob/main/observability/prometheus/alerts.yml), and clarifies what Prometheus does versus what Alertmanager does in this repository.

## PromQL Fundamentals: Selectors, Vectors, and Functions

PromQL works with two core data shapes:
- **Instant vector:** The single latest value for each matching time series at the current evaluation timestamp—for example, `monitor_service_status{status="unhealthy"}`. Curly braces `{...}` are **label selectors** that filter which series match.
- **Range vector:** A window of samples over time, written with square brackets—for example, `monitor_checks_total[5m]`, which selects all samples from the last five minutes.

Because counters only grow (and reset on process restart), you pass range vectors into functions:
- **`rate(x[5m])`:** Calculates the per-second average rate of increase over `5` minutes, automatically handling counter resets.
- **`increase(x[5m])`:** Calculates the total increase over `5` minutes (for example, how many webhook deliveries failed in the last 5 minutes).
- **`sum()` / `avg()`:** Aggregate across labels (for example, `sum by (service) (...)` totals checks per service).
- **`clamp_min(x, 1e-9)`:** Ensures a denominator never equals `0` so division does not produce `NaN` when a monitor first boots (used in `slo_rules.yml`).
- **Comparisons (`== 1`, `> 30`, `> 0`):** Filter instant vectors down to series currently violating a threshold.

## Recording Rules vs. Alert Rules and `for` Clauses

In [`observability/prometheus/prometheus.yml`](https://github.com/Attrivishal/server-health-check/blob/main/observability/prometheus/prometheus.yml#L2-L10), Prometheus evaluates rules every `evaluation_interval: 5s` across two files:
- **Recording rules (`slo_rules.yml`):** Pre-compute expensive PromQL expressions into new saved time series (covered in Chapter 16).
- **Alert rules (`alerts.yml`):** Evaluate a boolean condition; when true, the alert becomes `Pending`. Once it stays true continuously for the **`for` duration**, it transitions to `Firing`. The `for` clause is another layer of **alert hysteresis**—preventing a brief 5-second spike from firing an alert.

## Walking Through All Four Rules in `observability/prometheus/alerts.yml`

1. **`MonitorStale` (`severity: critical`, `for: 30s`):**
   `expr: monitor_probe_freshness_seconds > 30`
   Fires if no completed check has occurred for a service in over `30` seconds (more than three `9`-second cycles)—catching a frozen probe loop.
2. **`ServiceUnhealthy` (`severity: critical`, `for: 15s`):**
   `expr: monitor_service_status{status="unhealthy"} == 1`
   Fires when a target remains `unhealthy` for `15` seconds, indicating a sustained outage after startup grace and `max_consecutive_failures`.
3. **`ServiceDegraded` (`severity: warning`, `for: 1m`):**
   `expr: monitor_service_status{status="degraded"} == 1`
   Fires as a warning (not critical) if a target stays slow (`> max_latency_ms`) for a full minute.
4. **`AlertDeliveryFailed` (`severity: warning`, `for: 0m`):**
   `expr: increase(monitor_alerts_sent_total{outcome="failed"}[5m]) > 0`
   Fires immediately (`0m`) if any background webhook alert failed after all retries in the last 5 minutes.

## Symptom-Based vs. Cause-Based Alerts

**Symptom-based alerts** (`ServiceUnhealthy`, `ServiceDegraded`) tell operators *what users experience* (an endpoint is down or slow). **Cause-based alerts** (`MonitorStale`, `AlertDeliveryFailed`) tell operators *why telemetry or notifications are broken*. Separating `critical` downtime/staleness from `warning` degradation reduces **alert fatigue** while preserving visibility.

## Prometheus vs. Alertmanager (What Is Implemented Here)

In a full production Prometheus stack, **Prometheus** evaluates alert rules and sends firing alerts to **Alertmanager**, which handles **deduplication**, **grouping**, **silencing**, **routing** (PagerDuty, Slack, email), and **resolution notifications**.

In this repository, **Alertmanager is NOT implemented or deployed** in `compose.yaml` (`[FUTURE IMPROVEMENT]`). Prometheus evaluates `alerts.yml` and `slo_rules.yml` and displays `Pending` / `Firing` state on `http://127.0.0.1:9091/alerts`, while webhook deduplication (`ALERT_COOLDOWN_SECONDS`) and delivery are handled directly inside Python's `AlertManager` (`src/health_monitor.py`). Furthermore, `alerts.yml` has not been unit-tested via `promtool test rules` in CI (`[REQUIRES VERIFICATION]`).

## Production Scenario: Avoiding a False Page on a 20-Second Latency Spike

During a garbage-collection pause, `example-com` takes `1,800 ms` on one check (exceeding `1500 ms`), flipping `monitor_service_status{service="example-com",status="degraded"}` to `1`. Prometheus marks `ServiceDegraded` as `Pending`. Nine seconds later, latency returns to `250 ms` and the gauge returns to `0`. Because `ServiceDegraded` requires `for: 1m`, it resets cleanly without ever firing—preventing alert fatigue from a one-off spike.

---

## 1. Chapter Summary
**PromQL** queries time series using instant vectors, range vectors (`[5m]`), label selectors, and functions (`rate()`, `increase()`, `sum()`, `clamp_min()`). [`observability/prometheus/alerts.yml`](https://github.com/Attrivishal/server-health-check/blob/main/observability/prometheus/alerts.yml) defines four rules—`MonitorStale`, `ServiceUnhealthy`, `ServiceDegraded`, and `AlertDeliveryFailed`—using `for` clauses to suppress transient noise. Prometheus evaluates these rules on `:9091/alerts`, while Alertmanager routing remains a `[FUTURE IMPROVEMENT]`.

## 2. Key Terms
- **Instant Vector vs. Range Vector:** Latest sample per series versus a window of samples (`[5m]`).
- **`rate()` / `increase()`:** Counter functions that compute per-second growth or total growth across resets.
- **`for` Clause:** How long an alert condition must remain true (`Pending`) before `Firing`.
- **Alertmanager:** External Prometheus component for routing, grouping, and silencing firing alerts (not deployed here).

## 3. Architecture Decision
**Decision:** Split `alerts.yml` into `critical` (`ServiceUnhealthy`, `MonitorStale`) and `warning` (`ServiceDegraded`, `AlertDeliveryFailed`) rules with `for` hysteresis, while keeping webhook delivery in Python's `AlertManager` locally.
**Why:** Gives operators PromQL rule evaluation in Compose `--profile observability` without adding an extra Alertmanager container to the lightweight local stack.

## 4. Failure Model
- **Transient `< 1m` latency spike:** `ServiceDegraded` stays `Pending` and clears without firing.
- **Frozen probe loop (`> 30s`):** `MonitorStale` fires `critical` after `30s`.
- **No Alertmanager:** Firing Prometheus alerts appear on `:9091/alerts` but do not externally route via Alertmanager.

## 5. Production Exercise
Validate the Compose observability configuration (which mounts `prometheus.yml`, `alerts.yml`, and `slo_rules.yml`) and inspect `alerts.yml`:

```bash
docker compose --profile observability config -q && cat observability/prometheus/alerts.yml
```

Trace why `AlertDeliveryFailed` uses `increase(...[5m]) > 0` with `for: 0m` instead of `for: 1m`.

## 6. Interview Explanation
> *"PromQL separates instant vectors for current state from range vectors like `[5m]` for counter functions such as `rate()` and `increase()`. In `alerts.yml`, we combine `for` clauses with severity tiers—critical for `ServiceUnhealthy` (15s) and `MonitorStale` (30s), warning for `ServiceDegraded` (1m) and `AlertDeliveryFailed`—while noting that Alertmanager routing is left as a future improvement outside the local Compose stack."*

## 7. Review Questions
1. What is the difference between `Pending` and `Firing` in a Prometheus alert rule with `for: 1m`?
2. Why does `AlertDeliveryFailed` use `increase(monitor_alerts_sent_total{outcome="failed"}[5m])` instead of querying the raw counter?
3. What is missing in `compose.yaml` if you wanted Prometheus itself to route `alerts.yml` to Slack or PagerDuty?

## 8. Next Chapter Link
Next: **Chapter 16: SLO and Burn-Rate Alerts** (`16-slo-and-burn-rate-alerts.md`), where we examine `observability/prometheus/slo_rules.yml`, `99.9%` availability, `0.1%` error budgets, and multi-window burn rates (`14.4x` and `6x`).

## 9. Sources and Evidence
- **Alert rules & Prometheus config:** [`observability/prometheus/alerts.yml`](https://github.com/Attrivishal/server-health-check/blob/main/observability/prometheus/alerts.yml), [`observability/prometheus/prometheus.yml`](https://github.com/Attrivishal/server-health-check/blob/main/observability/prometheus/prometheus.yml) `[IMPLEMENTED]`
- **Recording rules using `sum`, `rate`, `clamp_min`:** [`observability/prometheus/slo_rules.yml`](https://github.com/Attrivishal/server-health-check/blob/main/observability/prometheus/slo_rules.yml) `[IMPLEMENTED]`
- **Compose observability mount & CI config validation:** [`compose.yaml`](https://github.com/Attrivishal/server-health-check/blob/main/compose.yaml#L85-L89), [`.github/workflows/tests.yml`](https://github.com/Attrivishal/server-health-check/blob/main/.github/workflows/tests.yml) (`compose-config`, run `53267281225`) `[CI-VERIFIED]`
- **Alertmanager routing:** `[FUTURE IMPROVEMENT]` (not implemented in `compose.yaml` or `infra/aws/`).
- **Cloud infrastructure status:** [`infra/aws/`](https://github.com/Attrivishal/server-health-check/tree/main/infra/aws) and [`infra/bootstrap/`](https://github.com/Attrivishal/server-health-check/tree/main/infra/bootstrap) are `[TERRAFORM SOURCE ONLY]` and `[NOT DEPLOYED]`.
- **Not verified:** Automated `promtool test rules` unit testing of `alerts.yml` and `slo_rules.yml` (`[REQUIRES VERIFICATION]`).


---

# Chapter 16: SLO and Burn-Rate Alerts

Alerting on every single failed check creates noise, yet waiting until a monthly reliability target is already broken means you noticed too late. **Service-Level Objectives (SLOs)** and **error-budget burn-rate alerts** bridge that gap by measuring *how fast* a service is consuming its allowable downtime. This chapter explains SLOs, error budgets, and multi-window burn rates from first principles and walks through [`observability/prometheus/slo_rules.yml`](https://github.com/Attrivishal/server-health-check/blob/main/observability/prometheus/slo_rules.yml).

## 99.9% Availability and the 0.1% Error Budget

A **Service-Level Indicator (SLI)** is the ratio of good events to total events. In `slo_rules.yml`, the availability SLI counts probes that succeeded at the HTTP or TCP level (`healthy` or `degraded`) divided by all probes in `monitor_checks_total`.

A **99.9% SLO** over a 30-day window means the service is allowed **0.1% (`0.001`) unreliability**—its **error budget**:
- **Worked 30-day time budget:** `30 days × 24 hours × 60 minutes = 43,200 minutes`. `0.1%` of `43,200` minutes equals **`43.2 minutes`** of total allowed outage per 30 days.
- **Worked 30-day probe budget (at a 9-second interval):** `43,200 minutes × 60 / 9 = 288,000` probes per service per 30 days. `0.1%` allows **`288` failed probes** before the 30-day budget is exhausted.

Notice an important detail of `slo_rules.yml`: because `status=~"healthy|degraded"` is counted as available, this file models an **availability SLO only**, not a latency SLO. If a service stays slow (`degraded`) for hours, `ServiceDegraded` (`alerts.yml`) warns operators, while the 99.9% availability budget remains intact (`[IMPLEMENTED]`).

## What Burn Rate Means (`14.4x` and `6x`)

**Burn rate** measures how fast the error budget is being spent relative to a steady 30-day pace:
- **`1x` burn rate:** Consuming `0.1%` errors steadily—exhausting 100% of the 30-day budget in exactly 30 days.
- **`14.4x` burn rate:** Consuming the budget 14.4 times faster than sustainable—which burns **2% of the entire 30-day budget in 1 hour** (and would exhaust the full month in ~50 hours).
- **`6x` burn rate:** Consuming the budget 6 times faster—which burns **5% of the 30-day budget in 6 hours** (exhausting the month in 5 days).

In `slo_rules.yml`, recording rules pre-compute availability ratios (`shc:service_availability:ratio_rate{5m,30m,1h,6h}`) and convert them into burn rates:

```yaml
- record: shc:service_error_budget_burn:rate5m
  expr: (1 - shc:service_availability:ratio_rate5m) / 0.001
```

If `5%` of probes failed in 5 minutes (`availability = 0.95`), `(1 - 0.95) / 0.001 = 50x` burn rate!

## Multi-Window Alerting (`5m`/`1h` and `30m`/`6h`)

Why does `slo_rules.yml` check *two* windows at once (`rate1h > 14.4 and rate5m > 14.4` for `ServiceErrorBudgetBurnFast`, and `rate6h > 6 and rate30m > 6` for `ServiceErrorBudgetBurnSlow`)?
- **Long window (`1h` / `6h`)** prevents brief 30-second blips from paging.
- **Short window (`5m` / `30m`)** ensures the outage is **still happening right now**. Without the short window, a 10-minute outage that already recovered 20 minutes ago would keep the 1-hour average above `14.4x` and keep paging for an hour after recovery!

Together with `for: 2m` (critical fast burn) and `for: 15m` (warning slow burn), both rules maximize **alert actionability** and minimize false positives.

## Assumptions, Limitations, and Verification Gaps

1. **Constant synthetic rate:** Unlike user-traffic SLIs (where midnight has 10x less traffic than noon), `Server Health Check` probes at a steady 9-second rate (`~6.67` probes/min), so every minute of downtime consumes equal budget.
2. **Minimum sample window:** On a fresh container with < 5 minutes of data, `rate(...[1h])` has few samples; `clamp_min(..., 1e-9)` prevents division-by-zero `NaN`.
3. **Verification status:** `slo_rules.yml` is `[IMPLEMENTED]` and mounted in `compose.yaml` (`[CI-VERIFIED]` config syntax), but has **not** been unit-tested with `promtool test rules` (`[REQUIRES VERIFICATION]`), and Prometheus is not connected to Alertmanager (`[FUTURE IMPROVEMENT]`).

## Production Scenario: Catching a 2% Partial Outage Before Budget Exhaustion

Suppose an API experiences intermittent `HTTP 502` errors on roughly `1.5%` of requests for several hours—not enough to keep `ServiceUnhealthy` (`max_consecutive_failures: 2`) continuously firing, because every second or third check succeeds. However, a `1.5%` failure rate against a `0.1%` budget is a **`15x` burn rate**. Within minutes, both `shc:service_error_budget_burn:rate5m` and `rate1h` exceed `14.4`, firing `ServiceErrorBudgetBurnFast` so operators investigate the flapping upstream before the 30-day error budget is wiped out.

---

## 1. Chapter Summary
[`observability/prometheus/slo_rules.yml`](https://github.com/Attrivishal/server-health-check/blob/main/observability/prometheus/slo_rules.yml) implements recording rules and multi-window burn-rate alerts for a **99.9% availability SLO** (`0.1%` error budget = `43.2` minutes / `288` failed 9s probes per 30 days). By pairing long and short windows (`5m`+`1h` at `14.4x` critical; `30m`+`6h` at `6x` warning), burn-rate alerts catch both sudden and chronic reliability drops without staying stuck firing after recovery.

## 2. Key Terms
- **SLI / SLO:** Measured reliability ratio (`healthy|degraded` over total probes) and its target (`99.9%`).
- **Error Budget:** Allowed unreliability (`1 - SLO = 0.001` or `0.1%`).
- **Burn Rate:** Speed of error-budget consumption relative to a sustainable 30-day rate (`1x`).
- **Multi-Window Alert:** Requiring both a long window and a recent short window to exceed the burn threshold.

## 3. Architecture Decision
**Decision:** Use pre-computed recording rules and Google SRE-style multi-window burn-rate alerts (`14.4x` 5m/1h and `6x` 30m/6h) on `monitor_checks_total{status=~"healthy|degraded"}`.
**Why:** Detects slow, flapping outages that evade consecutive-failure alerts while ensuring alerts clear promptly once a service recovers.

## 4. Failure Model
- **Sudden 100% outage:** `rate5m` and `rate1h` cross `14.4x` quickly, firing `ServiceErrorBudgetBurnFast` (`critical`).
- **Chronic 1% flapping:** Evades `ServiceUnhealthy`, but crosses `6x` on `30m`+`6h`, firing `ServiceErrorBudgetBurnSlow` (`warning`).
- **Missing rule test:** `slo_rules.yml` lacks `promtool test rules` verification (`[REQUIRES VERIFICATION]`).

## 5. Production Exercise
Inspect [`observability/prometheus/slo_rules.yml`](https://github.com/Attrivishal/server-health-check/blob/main/observability/prometheus/slo_rules.yml) and compute by hand:
1. If `shc:service_availability:ratio_rate5m` is `0.985` (`98.5%`), what is `shc:service_error_budget_burn:rate5m`?
2. Does that burn rate exceed `14.4x`? What would happen if the `1h` window is still `0.9995` (`0.5x`)?

## 6. Interview Explanation
> *"For a 99.9% availability SLO, our error budget is 0.1%—about 43.2 minutes per 30 days. In `slo_rules.yml`, recording rules compute availability ratios across 5m, 30m, 1h, and 6h windows and convert them to burn rates. Requiring both a long and short window (`14.4x` over 5m & 1h; `6x` over 30m & 6h) catches both severe and chronic flapping outages while clearing immediately after recovery."*

## 7. Review Questions
1. Why does `ServiceErrorBudgetBurnFast` require **both** the `1h` and `5m` burn rates to exceed `14.4`?
2. Why does `slo_rules.yml` count `degraded` inside `status=~"healthy|degraded"`?
3. How many minutes of downtime does a `99.9%` SLO allow in a 30-day month?

## 8. Next Chapter Link
Next: **Chapter 17: Grafana** (`17-grafana.md`), where we inspect datasource provisioning, dashboard JSON, credential handling, and why Grafana and the Statuspage UI serve different roles.

## 9. Sources and Evidence
- **SLO recording & burn-rate rules:** [`observability/prometheus/slo_rules.yml`](https://github.com/Attrivishal/server-health-check/blob/main/observability/prometheus/slo_rules.yml) `[IMPLEMENTED]` (mounted in [`observability/prometheus/prometheus.yml`](https://github.com/Attrivishal/server-health-check/blob/main/observability/prometheus/prometheus.yml) and [`compose.yaml`](https://github.com/Attrivishal/server-health-check/blob/main/compose.yaml))
- **Compose config CI validation:** [`.github/workflows/tests.yml`](https://github.com/Attrivishal/server-health-check/blob/main/.github/workflows/tests.yml) (`compose-config`, run `53267281225`) `[CI-VERIFIED]`
- **Cloud infrastructure status:** [`infra/aws/`](https://github.com/Attrivishal/server-health-check/tree/main/infra/aws) and [`infra/bootstrap/`](https://github.com/Attrivishal/server-health-check/tree/main/infra/bootstrap) are `[TERRAFORM SOURCE ONLY]` and `[NOT DEPLOYED]`.
- **Not verified:** `promtool test rules` evaluation of `slo_rules.yml` (`[REQUIRES VERIFICATION]`), latency SLOs (`[FUTURE IMPROVEMENT]`), and Alertmanager routing (`[FUTURE IMPROVEMENT]`).


---

# Chapter 17: Grafana

Prometheus excels at scraping, storing, and evaluating time-series metrics, but its built-in web UI is meant for quick ad-hoc queries rather than persistent operational dashboards. **Grafana** sits on top of Prometheus to render multi-panel **observability dashboards**—giving operators an immediate visual timeline of uptime, latency percentiles, consecutive failures, and probe freshness. This chapter explains Grafana from first principles, examines the repository's **provisioning-as-code** setup, walks through the committed dashboard JSON, and compares Grafana with the custom Statuspage UI.

## Dashboards from First Principles: Data Sources, Panels, and Provisioning

A Grafana **dashboard** is a grid of visual **panels** (`stat`, `timeseries`, `bargauge`, tables), where each panel executes one or more queries against a configured **data source** (here, Prometheus) across a selected **time range** with matching **units** and **legends**.

If an engineer builds a dashboard manually by clicking in Grafana's web UI, that work is lost whenever the container and its volume are recreated. To make dashboards reproducible, Grafana supports **provisioning**: YAML and JSON files mounted directly into `/etc/grafana/provisioning/` at startup so data sources and dashboards appear automatically with zero manual setup.

## Repository Grafana Configuration (`compose.yaml` & `observability/`)

In [`compose.yaml`](https://github.com/Attrivishal/server-health-check/blob/main/compose.yaml#L91-L106), Grafana (`grafana/grafana:11.2.2`) runs only when the `observability` profile is enabled (`docker compose --profile observability up -d`). It disables anonymous access (`GF_AUTH_ANONYMOUS_ENABLED: "false"`), disables public sign-ups (`GF_USERS_ALLOW_SIGN_UP: "false"`), binds to `127.0.0.1:${GRAFANA_HOST_PORT:-3000}`, and mounts two provisioning directories read-only:

1. **Datasource Provisioning ([`observability/grafana/provisioning/datasources/prometheus.yml`](https://github.com/Attrivishal/server-health-check/blob/main/observability/grafana/provisioning/datasources/prometheus.yml)):**
   Configures `name: Prometheus`, `uid: prometheus`, `access: proxy` (Grafana's backend fetches Prometheus at `http://prometheus:9090` over Docker DNS rather than from the user's browser), `editable: false`, and `timeInterval: 5s` matching Prometheus's `scrape_interval`.
2. **Dashboard Provisioning ([`observability/grafana/provisioning/dashboards/dashboards.yml`](https://github.com/Attrivishal/server-health-check/blob/main/observability/grafana/provisioning/dashboards/dashboards.yml)):**
   Points Grafana to `/etc/grafana/provisioning/dashboards/json`, places dashboards in the `Server Health Check` folder, sets `allowUiUpdates: false` (preventing UI drift from Git), and polls for file updates every `30` seconds.

## Inside `server-health-overview.json`

The committed dashboard ([`observability/grafana/provisioning/dashboards/json/server-health-overview.json`](https://github.com/Attrivishal/server-health-check/blob/main/observability/grafana/provisioning/dashboards/json/server-health-overview.json)) is titled **`Server Health Check - Noise-Resistant Monitor [SYNTHETIC DEMO]`** and contains **9 panels** (with `templating: []`—no dropdown template variables are configured yet):
- **4 `stat` panels:** `Monitor Uptime (Synthetic)`, `Completed Check Cycles`, `Services Unhealthy` (`sum(monitor_service_status{status="unhealthy"}) or vector(0)` so zero unhealthy services renders `0` instead of `No data`), and `Max Probe Freshness` (`max(monitor_probe_freshness_seconds)`).
- **4 `timeseries` panels:** `Service Availability & Status Over Time (0/1 One-Hot)`, `Probe Latency Percentiles (p50 / p95 / p99)`, `Consecutive Failures per Service` (`monitor_consecutive_failures`), and `Probe Freshness (Seconds Since Last Check)`.
- **1 `bargauge` panel:** `State Transitions (Synthetic)` (`monitor_state_transitions_total{event=~"starting|degraded|suspect|unhealthy|recovered"}`).

## Grafana vs. Custom Statuspage UI (`src/status_ui.py`)

| Dimension | Grafana (`:3000`) | Custom Statuspage UI (`:8088`) |
|---|---|---|
| **Data Source** | Prometheus time-series PromQL (`http://prometheus:9090`). | Monitor `/api/status` (live memory + SQLite/PostgreSQL). |
| **Strength** | Historical time-series graphs across hours/days (`p50`/`p95`/`p99` trends). | Immediate incident triage, copyable `curl`/`nc` commands, CSV probe export. |
| **Setup** | Requires `--profile observability` (Prometheus + Grafana containers). | Built directly into the `monitor` container (zero extra containers). |

## Failure Modes, Stale Telemetry, and Verification Gaps

- **Missing or incorrect metric labels:** If a panel queries a renamed metric or missing label (for example, querying `monitor_service_failures_total` instead of `monitor_consecutive_failures`), Grafana silently renders `No data` unless `or vector(0)` is used intentionally for zero-count stats.
- **Datasource mismatch / proxy failure:** If Prometheus is stopped while Grafana runs, panels show red query errors; if `monitor` stops while Prometheus runs, `Max Probe Freshness` climbs past `30s` and exposes stale telemetry visually.
- **Verification status:** `docker compose --profile observability config -q` is `[CI-VERIFIED]`, and Prometheus target scraping was screenshotted (`docs/images/prometheus-targets.png`), but **Grafana dashboard panels have not been visually screenshotted in a browser** (`[REQUIRES VERIFICATION]`). In AWS (`[TERRAFORM SOURCE ONLY]` / `[NOT DEPLOYED]`), no Grafana or Prometheus service is provisioned.

## Production Scenario: Diagnosing a Latency Spike vs. Stale Monitor

During a slowdown, an operator opens Grafana's `Server Health Check` dashboard. First, they check `Max Probe Freshness`: seeing `4.2s` confirms the monitor itself is actively running and telemetry is fresh. Next, they inspect `Probe Latency Percentiles (p50 / p95 / p99)`: `p95` and `p99` jumped to `1,950 ms` while `p50` stayed at `220 ms`, and `Consecutive Failures per Service` stayed at `0`. In seconds, the operator concludes the issue is tail-latency degradation rather than a hard outage or a broken monitor.

---

## 1. Chapter Summary
**Grafana** visualizes Prometheus time-series metrics using provisioned YAML/JSON configs (`observability/grafana/provisioning/`) so dashboards appear reproducibly on startup with `allowUiUpdates: false`. The 9-panel `server-health-overview.json` dashboard tracks uptime, cycles, unhealthy counts, probe freshness, `p50`/`p95`/`p99` latency, consecutive failures, and state transitions—complementing the custom `/api/status` console.

## 2. Key Terms
- **Provisioning:** Defining Grafana data sources and dashboards in version-controlled YAML/JSON files instead of manual UI clicks.
- **Proxy Access (`access: proxy`):** Grafana's backend querying Prometheus internally (`http://prometheus:9090`) on behalf of the browser.
- **`or vector(0)`:** PromQL fallback ensuring a zero-match `sum()` renders `0` rather than `No data`.
- **Stale Telemetry:** Outdated graphs caused by a stopped monitor or broken scrape, detected via `Max Probe Freshness`.

## 3. Architecture Decision
**Decision:** Provision Grafana read-only (`editable: false`, `allowUiUpdates: false`) inside an optional `--profile observability` Compose profile rather than bundling Grafana into the base stack or AWS ECS.
**Why:** Keeps the base container and CI smoke tests lightweight while giving operators reproducible time-series dashboards locally.

## 4. Failure Model
- **Prometheus down:** Grafana panels display query connection errors.
- **Monitor loop frozen:** `Max Probe Freshness` climbs above `30s`, warning operators not to trust flat lines.
- **Wrong `GRAFANA_ADMIN_PASSWORD` after first boot:** Existing `grafana-data` volume retains the initial password until reset (`down -v`).

## 5. Production Exercise
Inspect [`observability/grafana/provisioning/dashboards/json/server-health-overview.json`](https://github.com/Attrivishal/server-health-check/blob/main/observability/grafana/provisioning/dashboards/json/server-health-overview.json) and validate the observability stack configuration:

```bash
docker compose --profile observability config -q
```

Explain why `Services Unhealthy` uses `sum(monitor_service_status{status="unhealthy"}) or vector(0)` while `Consecutive Failures per Service` queries `monitor_consecutive_failures`.

## 6. Interview Explanation
> *"We provision Grafana declaratively using YAML for the Prometheus proxy datasource (`5s` interval) and JSON for a 9-panel dashboard (`allowUiUpdates: false`) inside an optional Docker Compose `observability` profile. Grafana handles historical time-series trends (`p50`/`p95`/`p99`, freshness, failures), while our built-in Statuspage UI handles immediate incident diagnostics and copyable probe commands."*

## 7. Review Questions
1. Why does `prometheus.yml` set `access: proxy` with `url: http://prometheus:9090` instead of `http://127.0.0.1:9091`?
2. Why does `dashboards.yml` set `allowUiUpdates: false`?
3. What does `Max Probe Freshness` tell an operator before they interpret any other Grafana panel?

## 8. Next Chapter Link
Next: **Chapter 18: The Statuspage Operator Console** (`18-statuspage-operator-console.md`), where we examine `src/status_ui.py`, `/api/status`, live polling, active incidents, latency budget bars, `<dialog>` inspection, CSV export, and XSS safety.

## 9. Sources and Evidence
- **Grafana provisioning & dashboard JSON:** [`observability/grafana/provisioning/datasources/prometheus.yml`](https://github.com/Attrivishal/server-health-check/blob/main/observability/grafana/provisioning/datasources/prometheus.yml), [`observability/grafana/provisioning/dashboards/dashboards.yml`](https://github.com/Attrivishal/server-health-check/blob/main/observability/grafana/provisioning/dashboards/dashboards.yml), [`observability/grafana/provisioning/dashboards/json/server-health-overview.json`](https://github.com/Attrivishal/server-health-check/blob/main/observability/grafana/provisioning/dashboards/json/server-health-overview.json), [`observability/README.md`](https://github.com/Attrivishal/server-health-check/blob/main/observability/README.md) `[IMPLEMENTED]`
- **Compose observability config:** [`compose.yaml`](https://github.com/Attrivishal/server-health-check/blob/main/compose.yaml#L91-L106), [`.github/workflows/tests.yml`](https://github.com/Attrivishal/server-health-check/blob/main/.github/workflows/tests.yml) (`compose-config`, run `53267281225`) `[CI-VERIFIED]`
- **Cloud infrastructure status:** [`infra/aws/`](https://github.com/Attrivishal/server-health-check/tree/main/infra/aws) and [`infra/bootstrap/`](https://github.com/Attrivishal/server-health-check/tree/main/infra/bootstrap) are `[TERRAFORM SOURCE ONLY]` and `[NOT DEPLOYED]` (no Grafana/Prometheus service in AWS Terraform).
- **Not verified:** Visual browser screenshot verification of Grafana dashboard panels (`[REQUIRES VERIFICATION]`).


---

# Chapter 18: The Statuspage Operator Console

While Grafana provides deep historical graphs across hours and days, an operator responding to an alert often wants one immediate answer: *"What is broken right now, how long has it been failing, and how do I test it from my terminal?"* **Server Health Check** answers that need directly on port `8088` with a built-in, zero-dependency **Statuspage operator console** served from [`src/status_ui.py`](https://github.com/Attrivishal/server-health-check/blob/main/src/status_ui.py). This chapter explains browser fundamentals, traces the `/api/status` JSON contract, and examines how the UI renders live diagnostics safely without frontend build frameworks.

## Browser Fundamentals: HTML, CSS, JavaScript, and the DOM

When you visit `http://127.0.0.1:8088/`, the browser downloads a single document composed of three layers:
- **HTML (Structure):** Defines headings, banners, buttons, `<dialog>`, and semantic `<table>` elements.
- **CSS (Presentation):** Controls layout, responsive breakpoints (`@container` queries), and adaptive light/dark colors (`light-dark()`).
- **JavaScript (Behavior):** Manipulates the **DOM (Document Object Model)**—the browser's live in-memory tree of HTML elements—and calls **Browser APIs** (`fetch`, `Notification`, `navigator.clipboard`, `localStorage`, `Blob`) to update the page without full reloads.

## The `/api/status` Contract and Browser Request Lifecycle

Inside [`src/health_monitor.py`](https://github.com/Attrivishal/server-health-check/blob/main/src/health_monitor.py#L864-L895), `DedicatedServer` on port `8088` serves two routes for the console:
1. **`GET /`:** Returns `render_status_dashboard_html()` (`text/html; charset=utf-8`), which contains zero hardcoded service rows.
2. **`GET /api/status`:** Returns live JSON (`application/json`) containing:
   - `services`: Current status, `consecutive_failures`, `ever_healthy`, `type`, sanitized `target` (`_sanitize_target()`), `max_latency_ms`, and `startup_grace_seconds`.
   - `history`: The newest `checks` and `transitions` from SQLite or PostgreSQL (`history.recent()`).
   - `thresholds`: `check_interval_seconds`, `timeout_seconds`, and `max_consecutive_failures`.

Every `5` seconds (tracked by a live countdown in the `Auto: ON` button), JavaScript calls `fetch("/api/status", { cache: "no-store" })`, parses the JSON, and re-renders the DOM.

## Operational Features Inside `src/status_ui.py`

1. **Stale Telemetry Banner:** Checks the age of `checks[0].timestamp`. If older than `(check_interval_seconds * 2 + 5)` seconds, it turns the status dot amber and warns that monitor telemetry is stale.
2. **Active Incidents & Diagnostics:** Appears automatically whenever any service is `unhealthy`, `suspect`, or `degraded`, showing elapsed incident duration and a 1-click copyable `curl -i --max-time 5 ...` (HTTP) or `nc -zv ...` (TCP) probe command via `navigator.clipboard`.
3. **20-Probe Uptime Bars, Latency Budgets, and Percentiles:** Each service row renders 20 colored tick bars from `history.checks`, a latency budget progress bar (`% of max_latency_ms`, amber at `>=75%`, red at `>=100%`), `Uptime %`, `Latest`, `p95`, and `Fails`.
4. **Service Inspector (`<dialog>`):** Clicking **Inspect** opens a native modal `<dialog id="inspectorDialog" closedby="any">` (with a backdrop-click fallback for Safari) displaying `Uptime`, `p50`, `p95`, `Max`, `ever_healthy`, `startup_grace_seconds`, and copyable PromQL (`monitor_service_status{service="..."}`) and probe commands.
5. **Filtering, CSV Export, Notifications, Shortcuts, and Themes:** Operators can click any service row for 1-click drill-down, search logs (`/`), refresh (`r`), clear filters (`Esc`), export filtered probe rows as `server-health-probes.csv` via `Blob`, opt into browser `Notification` alerts on live transitions into `unhealthy`/`degraded`, and toggle `Auto / light / dark` themes persisted in `localStorage` with an inline FOUC-prevention script.

## XSS Safety, Accessibility, and Why Frameworks Were Avoided

Target error messages (`detail`) come from external network responses and could theoretically contain `<script>` tags. **Cross-Site Scripting (XSS)** occurs if untrusted strings are inserted via `innerHTML`. `src/status_ui.py` avoids `innerHTML` completely—building every element with `document.createElement()` and `node.textContent = String(text)`, which escapes HTML automatically. For accessibility, the console uses `aria-live="polite"`, `role="alert"`, `role="region"`, `tabindex="0"` scrollable table wrappers, and `@container (width < 600px)` stacked table layouts.

Why avoid **React** or **Server-Side Rendering (SSR)**? React requires Node.js, npm, and a bundler, which would bloat the container and add hundreds of JavaScript dependencies to maintain. SSR would require re-rendering full HTML on every 5-second poll instead of lightweight JSON updates. Vanilla HTML/CSS/JS keeps the entire UI in one self-contained Python module. Note that `test_status_dashboard_html_uses_live_api_without_dummy_data` verifies the HTML contract and headless Chrome captured [`docs/images/status-dashboard.png`](https://github.com/Attrivishal/server-health-check/blob/main/docs/images/status-dashboard.png), while automated browser-click tests (such as Playwright) are not implemented (`[REQUIRES VERIFICATION]`).

## Production Scenario: Tracing an Outage From Probe to Browser

When `httpbin-slow` responds in `2,837 ms` against `max_latency_ms: 1500`, `check_service()` records `ok=True`, `evaluate_result()` sets `status="degraded"`, and `HistoryStore` saves the row. Within `5` seconds, the browser's `fetch("/api/status")` poll receives the update: the top banner switches to *Partial Performance Degradation*, **Active Incidents & Diagnostics** displays `httpbin-slow` with its elapsed duration and copyable `curl` command, and the service row's latency budget bar turns red at `100% of 1500ms`.

---

## 1. Chapter Summary
[`src/status_ui.py`](https://github.com/Attrivishal/server-health-check/blob/main/src/status_ui.py) delivers a zero-framework Statuspage console on `:8088/` that polls `:8088/api/status` every `5` seconds. It turns live state and history into active incident diagnostics, copyable `curl`/`nc`/PromQL commands, 20-probe uptime bars, latency budgets, `p50`/`p95`/`Max` inspector dialogs, CSV exports, staleness warnings, keyboard shortcuts, and XSS-safe DOM updates.

## 2. Key Terms
- **DOM (Document Object Model):** The browser's live tree representation of HTML elements manipulated by JavaScript.
- **Polling:** Periodically calling `fetch("/api/status")` on a timer (`5s`) to refresh UI state.
- **XSS (Cross-Site Scripting):** Injecting executable HTML/JS via untrusted text; prevented here by using `textContent` instead of `innerHTML`.
- **`<dialog closedby="any">`:** Native HTML modal element supporting `Esc` and backdrop light-dismiss (with Safari JS fallback).

## 3. Architecture Decision
**Decision:** Serve a self-contained vanilla HTML/CSS/JS Statuspage UI (`src/status_ui.py`) backed by JSON `/api/status` rather than adopting React or server-side HTML re-rendering.
**Why:** Eliminates Node.js build pipelines and npm supply-chain dependencies while keeping updates fast, accessible, and XSS-safe.

## 4. Failure Model
- **`/api/status` unreachable or `401`:** UI shows `errorBanner` and turns the live dot red without crashing.
- **Monitor loop stalled:** `staleBanner` warns operators when the latest probe exceeds `2 * interval + 5` seconds.
- **Malicious error string in `detail`:** Escaped harmlessly by `node.textContent`.

## 5. Production Exercise
Run the dashboard HTML unit test in [`tests/test_monitor.py`](https://github.com/Attrivishal/server-health-check/blob/main/tests/test_monitor.py):

```bash
python3 -m unittest tests.test_monitor.ReliabilityAndShutdownTests.test_status_dashboard_html_uses_live_api_without_dummy_data -v
```

Verify that `render_status_dashboard_html()` references `/api/status` and contains zero dummy service data.

## 6. Interview Explanation
> *"The status console in `src/status_ui.py` is a zero-dependency single-page app polling `/api/status` every 5 seconds. It renders active incidents with copyable `curl`/`nc` commands, 20-probe uptime ticks, latency budget bars, a native `<dialog>` inspector with `p50`/`p95`/PromQL, staleness detection, and CSV export—using `textContent` instead of `innerHTML` to prevent XSS and avoiding React/npm to keep the container minimal."*

## 7. Review Questions
1. Why does `src/status_ui.py` use `document.createElement()` and `textContent` rather than `innerHTML` when rendering probe `detail` strings?
2. How does the browser detect that the backend monitor loop may be frozen even if `:8088/api/status` still responds `200`?
3. What trade-off did we make by choosing vanilla JS over React?

## 8. Next Chapter Link
Next: **Chapter 19: Structured Logs and Incident Evidence** (`19-structured-logs-and-incident-evidence.md`), where we examine `JsonlLogger`, JSON Lines, stdout vs. file logging, CloudWatch Logs (`[TERRAFORM SOURCE ONLY]`), and incident reconstruction.

## 9. Sources and Evidence
- **Statuspage UI & browser features:** [`src/status_ui.py`](https://github.com/Attrivishal/server-health-check/blob/main/src/status_ui.py) (`DASHBOARD_HTML`, `render_status_dashboard_html`) `[IMPLEMENTED AND TESTED]`
- **`/api/status` & target sanitization:** [`src/health_monitor.py`](https://github.com/Attrivishal/server-health-check/blob/main/src/health_monitor.py#L864-L895) (`DedicatedServer`, `_sanitize_target`) `[IMPLEMENTED AND TESTED]`
- **Visual screenshot & unit test:** [`docs/images/status-dashboard.png`](https://github.com/Attrivishal/server-health-check/blob/main/docs/images/status-dashboard.png), [`tests/test_monitor.py`](https://github.com/Attrivishal/server-health-check/blob/main/tests/test_monitor.py) (`test_status_dashboard_html_uses_live_api_without_dummy_data`, `test_status_api_exposes_sanitized_targets_and_thresholds`) `[IMPLEMENTED AND TESTED]` / `[CI-VERIFIED]`
- **Cloud infrastructure status:** [`infra/aws/`](https://github.com/Attrivishal/server-health-check/tree/main/infra/aws) and [`infra/bootstrap/`](https://github.com/Attrivishal/server-health-check/tree/main/infra/bootstrap) are `[TERRAFORM SOURCE ONLY]` and `[NOT DEPLOYED]`.
- **Not verified:** Automated end-to-end browser interaction tests (e.g. Playwright click/CSV/dialog assertions) (`[REQUIRES VERIFICATION]`).


---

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


---

# Chapter 20: Docker Fundamentals

Running Python on a developer's laptop works until a teammate has a different Python version, missing OS libraries, or conflicting packages. **Containers** solve this by packaging the application code, Python runtime, and exact dependencies into a portable, isolated unit. This chapter explains containers from first principles, walks through every instruction in [`Dockerfile`](https://github.com/Attrivishal/server-health-check/blob/main/Dockerfile), and clarifies what containerization guarantees—and what it does not.

## Containers vs. Virtual Machines

A **virtual machine (VM)** virtualizes an entire computer, running its own full operating-system kernel on top of a hypervisor—consuming gigabytes of RAM and tens of seconds to boot. A **container**, by contrast, is just a normal Linux **process** (or group of processes) running directly on the host kernel, isolated using two kernel features:
- **Namespaces:** Give the container its own private view of processes, network interfaces, hostnames, and filesystem mounts.
- **Control groups (`cgroups`):** Cap how much CPU and memory the container can consume (`mem_limit: 128m`, `cpus: 0.50` in `compose.yaml`).

Because containers share the host kernel, they start in under a second and add minimal memory overhead.

## Images, Layers, Caching, and Registries

A **container image** is a read-only template built from stacked filesystem **layers**, while a **container** is a running instance of that image with a thin writable layer on top. When Docker builds an image, it caches unchanged layers so rebuilds are fast. Images are stored in **registries** (such as Docker Hub or Amazon ECR `[TERRAFORM SOURCE ONLY]`) and identified by **tags**—ideally **immutable tags** like `sha-<commit>` rather than mutable `latest`.

## Walking Through `Dockerfile`

1. **`FROM python:3.12-slim`:** Starts from the minimal Debian-based Python 3.12 image rather than the full image, cutting unused compilers and packages.
2. **`LABEL` & `ENV`:** Adds OCI image metadata (`title`, `description`, `source`) and sets `PYTHONDONTWRITEBYTECODE=1`, `PYTHONUNBUFFERED=1` (ensuring `stdout` logs appear immediately), and default paths (`SERVICES_CONFIG`, `LOG_FILE`, `HEARTBEAT_FILE`).
3. **`WORKDIR /app` & `COPY`:** Copies [`requirements.txt`](https://github.com/Attrivishal/server-health-check/blob/main/requirements.txt) (`psycopg[binary]==3.3.11`, `psycopg-pool==3.3.4`), `src/`, `migrations/`, and default configs (`services.json`, `thresholds.json`), while `.dockerignore` excludes `.git`, `tests`, `infra`, and `.env*` to keep the build context clean and secret-free.
4. **`RUN apt-get update && apt-get upgrade -y ... && pip install --no-cache-dir -r /app/requirements.txt`:** Patches OS packages (keeping `trivy-container-scan` green against `HIGH,CRITICAL` OS CVEs), removes apt caches, installs pinned Python dependencies, and sets ownership of `/app`, `/var/log/server-health-check`, `/var/lib/server-health-check`, and `/tmp` to **`10001:10001`**.
5. **`USER 10001:10001`:** Runs the container as a non-root **UID/GID** rather than `root`.
6. **Ports (`EXPOSE`):** Note that `Dockerfile` intentionally omits `EXPOSE`; ports `8088` and `9090` are explicitly published on `127.0.0.1` in `compose.yaml` and declared in Helm (`deployment.yaml`) and ECS (`ecs.tf`).
7. **`HEALTHCHECK` & `CMD`:** Every `10s` (`--retries=3`, `--start-period=5s`), Docker runs a short Python check verifying `/tmp/monitor-heartbeat` exists and was modified less than `30s` ago. Finally, `CMD ["python", "/app/src/health_monitor.py"]` launches the monitor.

## Read-Only Root Filesystems, `/tmp`, Restarts, and Shutdown

In Kubernetes (`deploy/helm/server-health-check/values.yaml`, `[CI-VERIFIED]`) and AWS ECS (`infra/aws/ecs.tf`, `[TERRAFORM SOURCE ONLY]`), the container runs with **`readOnlyRootFilesystem: true`** so an attacker cannot modify application files on disk, while mounting a writable **`/tmp`** volume (`emptyDir` in Helm, `tmp` volume in ECS) for `/tmp/monitor-heartbeat` and `/tmp/monitor.jsonl`.

In `compose.yaml`, `restart: unless-stopped` restarts the container automatically after crashes, while `ShutdownController` ensures `docker stop` finishes in `0.6s` instead of hitting `SIGKILL`.

## What the Docker Image Proves—and What It Does Not

A passing `docker build`, `trivy-container-scan`, and `compose-smoke` in CI (`[CI-VERIFIED]`) prove that dependencies resolve, non-root `UID 10001` can write to `/tmp` and `/var/...`, the `HEALTHCHECK` passes, and `/metrics` + `/api/status` respond. It does **not** prove production scalability, multi-region availability, or live AWS ECS deployment (`[NOT DEPLOYED]`).

## Production Scenario: Permission Denied Under `UID 10001` and `readOnlyRootFilesystem`

Suppose an engineer changes `LOG_FILE` in a Kubernetes or ECS deployment to `/var/log/custom/monitor.jsonl` while `readOnlyRootFilesystem: true` is active. When the container starts as `UID 10001`, `JsonlLogger` attempts to `mkdir` `/var/log/custom`, hits `PermissionError: Read-only file system`, and crashes immediately. Pointing `LOG_FILE` and `HEARTBEAT_FILE` to the writable `/tmp` mount resolves the crash while keeping `/app` immutable.

---

## 1. Chapter Summary
[`Dockerfile`](https://github.com/Attrivishal/server-health-check/blob/main/Dockerfile) packages the Python 3.12 monitor into a lean, non-root (`UID/GID 10001`) OCI image with OS upgrades (`apt-get upgrade -y`), pinned `requirements.txt`, `.dockerignore` exclusions, and a `HEALTHCHECK` watching `/tmp/monitor-heartbeat`. Together with `128 MiB` / `0.50` CPU limits in `compose.yaml` and `readOnlyRootFilesystem` + writable `/tmp` in Helm/ECS, the container isolates the monitor cleanly from the host.

## 2. Key Terms
- **Image vs. Container:** Read-only layered template versus a running isolated process instance.
- **Namespaces & `cgroups`:** Linux kernel features providing process/network isolation and CPU/memory limits.
- **`UID/GID 10001`:** Non-root user identity inside the container limiting privilege escalation.
- **`HEALTHCHECK`:** Periodic command verifying `/tmp/monitor-heartbeat` freshness (`< 30s`).

## 3. Architecture Decision
**Decision:** Build on `python:3.12-slim` with `apt-get upgrade -y`, pinned `requirements.txt`, non-root `USER 10001:10001`, and heartbeat-based `HEALTHCHECK`.
**Why:** Passes Trivy `HIGH,CRITICAL` OS/dependency scans, prevents running as `root`, and detects hung probe loops via `/tmp/monitor-heartbeat`.

## 4. Failure Model
- **Probe loop hangs:** Heartbeat ages past `30s`; after 3 retries Docker marks the container `unhealthy`.
- **Memory leak past `128 MiB`:** Kernel `cgroup` OOM-kills the container; `restart: unless-stopped` restarts it.
- **Writing outside `/tmp` under `readOnlyRootFilesystem`:** Fails fast with `OSError`/`PermissionError`.

## 5. Production Exercise
Build the image locally and verify it runs as `UID 10001` (not `root`), then clean up the temporary tag:

```bash
docker build -t shc-check:local . && docker run --rm shc-check:local id && docker rmi shc-check:local
```

Confirm the output prints `uid=10001 gid=10001 groups=10001`.

## 6. Interview Explanation
> *"We package the Python 3.12 monitor on `python:3.12-slim` with `apt-get upgrade`, pinned `requirements.txt`, `.dockerignore` exclusions, and non-root `USER 10001:10001`. A `HEALTHCHECK` checks `/tmp/monitor-heartbeat` age every 10s to catch frozen loops, `compose.yaml` binds ports to localhost with `128 MiB`/`0.5 CPU` limits, and Helm/ECS add `readOnlyRootFilesystem` with a writable `/tmp` mount."*

## 7. Review Questions
1. Why does `Dockerfile` run `apt-get upgrade -y` before installing Python packages?
2. Why does `HEALTHCHECK` inspect `/tmp/monitor-heartbeat` instead of only checking if the Python PID exists?
3. What happens when `readOnlyRootFilesystem: true` is enabled and `LOG_FILE` is pointed to `/tmp/monitor.jsonl` vs. `/app/monitor.jsonl`?

## 8. Next Chapter Link
Next: **Chapter 21: Docker Compose** (`21-docker-compose.md`), where we examine multi-container local networking, profiles (`observability`, `postgres-integration`), `compose.public.yaml`, and `slowweb` fault injection.

## 9. Sources and Evidence
- **Container definition & exclusions:** [`Dockerfile`](https://github.com/Attrivishal/server-health-check/blob/main/Dockerfile), [`.dockerignore`](https://github.com/Attrivishal/server-health-check/blob/main/.dockerignore), [`requirements.txt`](https://github.com/Attrivishal/server-health-check/blob/main/requirements.txt) `[IMPLEMENTED AND TESTED]` / `[CI-VERIFIED]`
- **Compose limits & ports:** [`compose.yaml`](https://github.com/Attrivishal/server-health-check/blob/main/compose.yaml#L48-L76) `[CI-VERIFIED]` (`compose-smoke`, `trivy-container-scan` in [`.github/workflows/tests.yml`](https://github.com/Attrivishal/server-health-check/blob/main/.github/workflows/tests.yml) run `53267281225`)
- **Read-only rootfs in K8s & AWS:** [`deploy/helm/server-health-check/values.yaml`](https://github.com/Attrivishal/server-health-check/blob/main/deploy/helm/server-health-check/values.yaml) `[CI-VERIFIED]`, [`infra/aws/ecs.tf`](https://github.com/Attrivishal/server-health-check/blob/main/infra/aws/ecs.tf) & [`infra/aws/ecr.tf`](https://github.com/Attrivishal/server-health-check/blob/main/infra/aws/ecr.tf) `[TERRAFORM SOURCE ONLY]` / `[NOT DEPLOYED]`
- **Not verified:** Live AWS ECR image push and ECS Fargate container execution (`[NOT DEPLOYED]`).


---

# Chapter 21: Docker Compose

A monitoring system is useless in isolation—it needs targets to probe, storage to write to, and dashboards to feed. Starting four or six containers manually with long `docker run` commands, wiring networks by hand, and remembering volume flags is error-prone. **Docker Compose** solves this by declaring an entire multi-container stack in a single YAML file. This chapter explains Compose from first principles and walks through [`compose.yaml`](https://github.com/Attrivishal/server-health-check/blob/main/compose.yaml), [`compose.public.yaml`](https://github.com/Attrivishal/server-health-check/blob/main/compose.public.yaml), and the automated fault-injection lifecycle in [`scripts/scenario_smoke.sh`](https://github.com/Attrivishal/server-health-check/blob/main/scripts/scenario_smoke.sh).

## Compose Fundamentals: Services, Networks, DNS, and Volumes

In Docker Compose, each container definition is a **service**. When you run `docker compose up -d`, Compose creates a private virtual **network** and runs an internal **Docker DNS** server so containers can reach one another simply by service name (`http://web:80/`, `redis:6379`, `http://slowweb:8081/slow`, `monitor:9090`) without hardcoding IP addresses.

Compose also manages **named volumes** (`monitor-log`, `monitor-data`, `prometheus-data`, `grafana-data`, `postgres-integration-data`) so logs and SQLite/PostgreSQL data survive container restarts until `docker compose down -v` explicitly deletes them.

## Inside `compose.yaml`: Base Stack and Profiles

[`compose.yaml`](https://github.com/Attrivishal/server-health-check/blob/main/compose.yaml) uses **profiles** so lightweight CI smoke tests do not waste time pulling Prometheus or Grafana when only the monitor is needed:

1. **Base Stack (No Profile Flag Required):**
   - `web` (`nginx:alpine`): Nginx HTTP target publishing `${WEB_HOST_PORT:-8081}:80` with a `wget` healthcheck.
   - `redis` (`redis:7-alpine`): Redis TCP target (`:6379`, `redis-cli ping` healthcheck, no host port published).
   - `slowweb` (`python:3.12-slim` running `test_support/delayed_server.py`): Controllable HTTP target on `:8081` (no host port published; `TEST_CONTROL_ENABLED` defaults to `false` outside controlled testing).
   - `monitor`: Built from `Dockerfile` with `mem_limit: 128m`, `cpus: 0.50`, `restart: unless-stopped`, `monitor-log` and `monitor-data` volumes, and ports bound strictly to **`127.0.0.1`** (`127.0.0.1:9090` and `127.0.0.1:8088`) so local dashboards are never exposed to untrusted LAN interfaces. Notice `depends_on` uses `condition: service_started` rather than `service_healthy`—intentionally letting `monitor` start while `slowweb` is still booting so startup grace is exercised realistically.
2. **`--profile observability`:** Starts `prometheus` (`prom/prometheus:v2.54.1` on `127.0.0.1:9091`) and `grafana` (`grafana/grafana:11.2.2` on `127.0.0.1:3000`).
3. **`--profile postgres-integration`:** Starts `postgres-integration` (`postgres:16-alpine` initialized from `./migrations`) and `postgres-integration-test` (`tests.test_postgres_integration`).

## Public Endpoint Override (`compose.public.yaml`)

[`compose.public.yaml`](https://github.com/Attrivishal/server-health-check/blob/main/compose.public.yaml) is a **Compose override file** (it cannot run standalone because it omits `build`/`image`). When layered onto `compose.yaml` with `docker compose -f compose.yaml -f compose.public.yaml up -d`, it bind-mounts `config/services.public.json` and `config/thresholds.public.json` read-only into `monitor`, switching targets from local demo containers to real public internet endpoints (`githubstatus.com`, `1.1.1.1:443`, `httpbin.org`).

## Lifecycle Commands and Fault Injection (`scenario_smoke.sh`)

Common Compose lifecycle commands include `docker compose up -d --build` (build and start), `ps` (inspect status and healthchecks), `logs -f monitor` (stream `stdout` JSONL), `restart monitor`, and `down -v --remove-orphans` (stop and remove containers, networks, and volumes).

[`scripts/scenario_smoke.sh`](https://github.com/Attrivishal/server-health-check/blob/main/scripts/scenario_smoke.sh) (`[IMPLEMENTED AND TESTED]` / `[CI-VERIFIED]`) uses Compose to test the entire state machine end to end:
1. Starts `slowweb` with `SLOWWEB_STARTUP_DELAY_SECONDS=15` and `TEST_CONTROL_ENABLED=true`, then waits for **`ready`**.
2. Recreates `slowweb` with `SLOWWEB_NEVER_READY=true`, then waits for **`unhealthy`**.
3. Sends `POST http://slowweb:8081/control` with `{"ready":true}` from inside the `monitor` container, waiting for **`recovered`**.
4. Sends `{"ready":false}` and verifies a subsequent **`unhealthy`** event (proving startup grace did not re-arm), then tears down cleanly.

## Compose vs. ECS vs. Kubernetes, and What Compose Proves

| Dimension | Docker Compose (`[CI-VERIFIED]`) | Kubernetes / Helm (`[CI-VERIFIED]` via `kind`) | AWS ECS Fargate (`[TERRAFORM SOURCE ONLY]`) |
|---|---|---|---|
| **Scope** | Single-host local dev & CI | Multi-node cluster orchestration | Serverless AWS container orchestration |
| **Service Discovery** | Docker bridge DNS (`web`, `redis`) | CoreDNS (`svc/shc`) | ALB target groups & VPC DNS |
| **What It Proves** | App, DB, metrics & fault transitions work end to end locally. | Pod security contexts, ConfigMaps & probes work in K8s. | Infrastructure is defined in Terraform, **not** yet live-deployed. |

## Production Scenario: Port Conflict & Unhealthy Dependency Loop

Suppose a developer already has another tool listening on host port `3000` when running `docker compose --profile observability up -d`. Docker fails to bind `127.0.0.1:3000` for Grafana. Because `compose.yaml` parameterizes host ports (`${GRAFANA_HOST_PORT:-3000}`), setting `GRAFANA_HOST_PORT=3002` resolves the conflict immediately without editing `compose.yaml`. Meanwhile, binding to `127.0.0.1` ensures local `monitor` ports never leak onto public Wi-Fi networks.

---

## 1. Chapter Summary
**Docker Compose** orchestrates `web`, `redis`, `slowweb`, `monitor`, and optional `observability` and `postgres-integration` profiles over a shared Docker DNS network with named volumes (`monitor-data`, `monitor-log`) and `127.0.0.1` host bindings. Overriding with `compose.public.yaml` monitors real internet endpoints, while `scripts/scenario_smoke.sh` proves the full `ready → unhealthy → recovered → unhealthy` lifecycle locally and in CI.

## 2. Key Terms
- **Docker DNS:** Automatic hostname resolution between services on the same Compose network (`web`, `redis`, `slowweb`).
- **Compose Profile:** Optional grouping (`observability`, `postgres-integration`) started only when requested.
- **Override File (`compose.public.yaml`):** A partial Compose file layered via `-f` to swap config volumes.
- **Fault Injection:** Deliberately delaying or failing `slowweb` via env vars and `/control` to verify state transitions.

## 3. Architecture Decision
**Decision:** Keep `monitor` `depends_on` set to `condition: service_started` (not `service_healthy`), bind host ports to `127.0.0.1`, and isolate Prometheus/Grafana behind `--profile observability`.
**Why:** Allows `monitor` to observe `slowweb`'s startup grace directly, prevents exposing unauthenticated local ports to LANs, and keeps base CI runs fast.

## 4. Failure Model
- **Port conflict on host:** Override via `GRAFANA_HOST_PORT`, `PROMETHEUS_HOST_PORT`, `STATUS_HOST_PORT`, or `METRICS_HOST_PORT`.
- **`slowweb` `/control` exposure:** Disabled by default (`TEST_CONTROL_ENABLED=false`) and never published to a host port.
- **Multi-host failover:** Not provided by single-host Compose.

## 5. Production Exercise
Validate all three Compose configurations without starting containers, and then run the bounded fault-injection scenario:

```bash
docker compose config -q && docker compose --profile observability config -q && docker compose -f compose.yaml -f compose.public.yaml config -q
```

Verify why `docker compose -f compose.public.yaml config -q` fails on its own while `-f compose.yaml -f compose.public.yaml` succeeds.

## 6. Interview Explanation
> *"Docker Compose runs our local multi-container topology—Nginx, Redis, controllable `slowweb`, and the `monitor` container—using `service_started` dependencies so startup grace is genuinely tested. We bind host ports to `127.0.0.1`, separate Prometheus/Grafana into `--profile observability`, support real internet targets via `compose.public.yaml`, and automate `ready -> unhealthy -> recovered -> unhealthy` fault injection in `scenario_smoke.sh`."*

## 7. Review Questions
1. Why does `compose.yaml` use `condition: service_started` instead of `condition: service_healthy` for `monitor`'s dependencies?
2. Why does `compose.public.yaml` fail if run without `-f compose.yaml`?
3. Why are `9090` and `8088` bound to `127.0.0.1:` in `compose.yaml`?

## 8. Next Chapter Link
Next: **Chapter 22: Kubernetes Fundamentals** (`22-kubernetes-fundamentals.md`), where we examine clusters, nodes, Pods, Deployments, Services, ConfigMaps, and reconciliation.

## 9. Sources and Evidence
- **Compose files & fault injection:** [`compose.yaml`](https://github.com/Attrivishal/server-health-check/blob/main/compose.yaml), [`compose.public.yaml`](https://github.com/Attrivishal/server-health-check/blob/main/compose.public.yaml), [`test_support/delayed_server.py`](https://github.com/Attrivishal/server-health-check/blob/main/test_support/delayed_server.py), [`scripts/scenario_smoke.sh`](https://github.com/Attrivishal/server-health-check/blob/main/scripts/scenario_smoke.sh) `[IMPLEMENTED AND TESTED]`
- **CI Compose & scenario verification:** [`.github/workflows/tests.yml`](https://github.com/Attrivishal/server-health-check/blob/main/.github/workflows/tests.yml) (`compose-config`, `compose-smoke`, `scenario-smoke`, run `53267281225`) `[CI-VERIFIED]`
- **Kubernetes & AWS comparison:** [`deploy/helm/server-health-check/`](https://github.com/Attrivishal/server-health-check/tree/main/deploy/helm/server-health-check) `[CI-VERIFIED]`; [`infra/aws/`](https://github.com/Attrivishal/server-health-check/tree/main/infra/aws) `[TERRAFORM SOURCE ONLY]` / `[NOT DEPLOYED]`
- **Not verified:** Multi-host container networking in Docker Swarm or production ECS/EKS clusters.


---

# Chapter 22: Kubernetes Fundamentals

Docker Compose is built for running containers on a single machine. Once an organization needs to run containers across a fleet of servers—automatically rescheduling crashed workloads onto healthy machines, rolling out zero-downtime updates, and routing internal traffic by service name—it turns to **Kubernetes**. At the same time, Kubernetes brings significant operational complexity and is not automatically required for a single monitoring service. This chapter teaches Kubernetes from first principles, maps each concept to [`deploy/helm/server-health-check/`](https://github.com/Attrivishal/server-health-check/tree/main/deploy/helm/server-health-check), and explains why **kind** is used in CI while **AWS ECS Fargate** remains the primary cloud target (`[TERRAFORM SOURCE ONLY]`).

## Clusters, Control Plane, Nodes, and Desired State

A Kubernetes **cluster** is a pool of worker machines (**nodes**) managed by a central **control plane**. Instead of issuing imperative commands like *"start container X on server 2"*, you submit YAML describing your **desired state** (for example, *"keep 1 replica of `monitor` running"*).

Three core components make that desired state real through continuous **reconciliation** loops:
- **API Server:** The control plane's front door that validates and stores desired-state objects.
- **Scheduler:** Watches for unscheduled workloads and places them onto a node that has enough available CPU and memory.
- **Kubelet:** An agent running on every worker node that pulls container images, starts containers, runs health probes, and reports status back to the API server.

## Pods, Deployments, ReplicaSets, and Services

- **Pod:** The smallest deployable unit in Kubernetes—a wrapper around one or more tightly coupled containers sharing a network IP and storage volumes (`monitor` in `templates/deployment.yaml`).
- **ReplicaSet & Deployment:** You rarely create bare Pods directly. A **Deployment** manages a **ReplicaSet**, which ensures the desired number of Pod replicas stay running. During an update, the Deployment creates a new ReplicaSet, waits for new Pods to pass readiness checks (**rolling update**), and scales down the old ReplicaSet—or **rolls back** if the new Pods fail.
- **Service & Kubernetes DNS:** Pod IPs change whenever a Pod is replaced. A **Service** (`templates/service.yaml`, type `ClusterIP`) gives Pods a stable virtual IP and a **Kubernetes DNS** name (for example, `shc.<namespace>.svc.cluster.local`), routing traffic across healthy Pod endpoints on ports `8088` and `9090`.

## ConfigMaps, Secrets, Resources, and Probes

- **ConfigMap & Secret:** **ConfigMaps** inject non-sensitive configuration (`templates/configmap.yaml` supplies `services.json` and `thresholds.json` mounted read-only at `/app/config`), whereas **Secrets** store sensitive credentials (not used in the base Helm chart, which defaults to local SQLite).
- **Resource Requests & Limits:** In `values.yaml`, `monitor` requests `100m` CPU and `128Mi` RAM (used by the scheduler to place the Pod) and sets **limits** of `500m` CPU and `256Mi` RAM (capping CPU throttling and OOM kills). Cluster-level **autoscaling** (such as HorizontalPodAutoscaler) can scale replicas based on CPU/metrics, though it is not configured in this single-replica chart (`[FUTURE IMPROVEMENT]`—and scaling monitor replicas naively would duplicate probes and split in-memory state).
- **Liveness, Readiness, and Startup Probes:**
  - **Liveness probe (`livenessProbe`):** Checks `GET /health` on `8088` every `10s` (`initialDelaySeconds: 10`). If it fails repeatedly, `kubelet` kills and restarts the Pod.
  - **Readiness probe (`readinessProbe`):** Checks `GET /health` every `5s` (`initialDelaySeconds: 5`). If it fails, Kubernetes removes the Pod from Service traffic without killing it.
  - **Startup probe:** Protects slow-booting apps before liveness begins (not configured in `deployment.yaml`, since `monitor` starts in under 2 seconds).

## Helm, Local `kind` Clusters, and Comparing Compose, Kubernetes, and ECS

**Helm** packages Kubernetes YAML templates (`templates/`) and configurable defaults (`values.yaml`) into a single versioned chart. To test that chart without paying for a cloud cluster, CI uses **`kind` (Kubernetes in Docker)**—which runs a real multi-layer Kubernetes control plane and node inside Docker containers. In [`.github/workflows/tests.yml`](https://github.com/Attrivishal/server-health-check/blob/main/.github/workflows/tests.yml#L304-L335) (`helm-kind-smoke`, `[CI-VERIFIED]`), CI lints the chart, loads the Docker image into `kind`, installs the release with `helm install --wait`, port-forwards `svc/shc 18088:8088`, and curls `/health`.

| Dimension | Docker Compose (`[CI-VERIFIED]`) | Kubernetes + Helm (`[CI-VERIFIED]` in `kind`) | AWS ECS Fargate (`[TERRAFORM SOURCE ONLY]`) |
|---|---|---|---|
| **Best For** | Local dev & single-host smoke tests | Portable multi-node orchestration | Serverless AWS container workloads |
| **Complexity** | Very low | High (control plane, CNI, RBAC) | Medium (AWS-managed control plane) |
| **Cloud Cost** | \$0 (local) | EKS adds ~\$73/mo control-plane fee | Zero control-plane fee; pay per task |

No production EKS cluster exists in this repository (`infra/aws/` targets ECS Fargate and is `[TERRAFORM SOURCE ONLY]` / `[NOT DEPLOYED]`).

## Production Scenario: A Failed Readiness Probe Halts a Bad Rollout

Suppose a broken image tag is deployed via `helm upgrade`. The Kubernetes Deployment creates a new Pod alongside the old healthy Pod. `kubelet` starts the new container and runs `readinessProbe` (`GET /health` on `8088`) every `5` seconds. Because the broken container fails `/health`, the new Pod never becomes `Ready`, `helm install --wait` times out with an error, and the existing healthy Pod continues serving traffic on `svc/shc` without downtime.

---

## 1. Chapter Summary
**Kubernetes** uses declarative desired-state reconciliation across a control plane (API server, scheduler) and worker nodes (`kubelet`) to manage Pods, Deployments, ReplicaSets, Services, and ConfigMaps. [`deploy/helm/server-health-check/`](https://github.com/Attrivishal/server-health-check/tree/main/deploy/helm/server-health-check) packages the monitor with `livenessProbe` and `readinessProbe` on `/health`, resource requests/limits, and ConfigMap mounts—verified in CI using `helm` and `kind` (`[CI-VERIFIED]`), while AWS ECS remains the primary cloud target (`[TERRAFORM SOURCE ONLY]` / `[NOT DEPLOYED]`).

## 2. Key Terms
- **Pod / Deployment / ReplicaSet:** Running container wrapper, rollout controller, and replica-count manager.
- **Reconciliation:** Continuous control-plane loop driving actual cluster state toward desired YAML state.
- **Service (`ClusterIP`) & DNS:** Stable virtual IP and internal DNS name (`svc/shc`) over ephemeral Pod IPs.
- **Liveness vs. Readiness Probe:** Restarting a dead container versus removing an unready Pod from Service traffic.
- **`kind`:** Kubernetes in Docker—a full local Kubernetes cluster used in CI (`helm-kind-smoke`).

## 3. Architecture Decision
**Decision:** Provide a hardened Helm chart verified in `kind` CI for Kubernetes portability, while choosing AWS ECS Fargate (`infra/aws/`) over Amazon EKS for the cloud reference architecture.
**Why:** Demonstrates Kubernetes fluency in CI without incurring EKS's ~$73/mo control-plane cost and cluster-management overhead for a single-service monitor.

## 4. Failure Model
- **Pod crash:** `kubelet` restarts the container; `Deployment` maintains `replicas: 1`.
- **Bad image rollout:** `readinessProbe` fails, blocking rollout completion (`--wait`) while keeping the prior healthy Pod active.
- **Scaling `replicas > 1` without sharding (`[FUTURE IMPROVEMENT]`):** Would duplicate probes and split in-memory `ServiceState`.

## 5. Production Exercise
Inspect [`deploy/helm/server-health-check/templates/deployment.yaml`](https://github.com/Attrivishal/server-health-check/blob/main/deploy/helm/server-health-check/templates/deployment.yaml) and [`.github/workflows/tests.yml`](https://github.com/Attrivishal/server-health-check/blob/main/.github/workflows/tests.yml#L304-L335):
1. Note the exact `livenessProbe` and `readinessProbe` paths and timings.
2. Check how `helm-kind-smoke` verifies the deployed Service (`kubectl port-forward svc/shc 18088:8088` + `curl /health`) in GitHub Actions run `53267281225`.

## 6. Interview Explanation
> *"Kubernetes reconciles desired state across Pods, Deployments, Services, and ConfigMaps. We packaged Server Health Check as a Helm chart with `/health` liveness and readiness probes, resource requests/limits, and ConfigMap-mounted configs, and verified it end to end in a real `kind` cluster in GitHub Actions. For AWS, we chose ECS Fargate over EKS in Terraform to avoid EKS control-plane cost and operational overhead for a single service."*

## 7. Review Questions
1. Why does a Kubernetes `Service` exist if every `Pod` already gets an IP address?
2. What is the difference between `livenessProbe` failing and `readinessProbe` failing?
3. Why did this repository choose ECS Fargate over Amazon EKS in `infra/aws/`?

## 8. Next Chapter Link
Next: **Chapter 23: Helm and the Repository Chart** (`23-helm-and-the-repository-chart.md`), where we dissect `Chart.yaml`, `values.yaml`, Go templates, security contexts, and Helm rollbacks in detail.

## 9. Sources and Evidence
- **Helm chart & Kubernetes manifests:** [`deploy/helm/server-health-check/Chart.yaml`](https://github.com/Attrivishal/server-health-check/blob/main/deploy/helm/server-health-check/Chart.yaml), [`values.yaml`](https://github.com/Attrivishal/server-health-check/blob/main/deploy/helm/server-health-check/values.yaml), [`templates/deployment.yaml`](https://github.com/Attrivishal/server-health-check/blob/main/deploy/helm/server-health-check/templates/deployment.yaml), [`templates/service.yaml`](https://github.com/Attrivishal/server-health-check/blob/main/deploy/helm/server-health-check/templates/service.yaml), [`templates/configmap.yaml`](https://github.com/Attrivishal/server-health-check/blob/main/deploy/helm/server-health-check/templates/configmap.yaml) `[CI-VERIFIED]`
- **`kind` Kubernetes CI verification:** [`.github/workflows/tests.yml`](https://github.com/Attrivishal/server-health-check/blob/main/.github/workflows/tests.yml#L304-L335) (`helm-kind-smoke`, run `53267281225`) `[CI-VERIFIED]`
- **AWS ECS (not EKS) architecture:** [`infra/aws/ecs.tf`](https://github.com/Attrivishal/server-health-check/blob/main/infra/aws/ecs.tf) `[TERRAFORM SOURCE ONLY]` / `[NOT DEPLOYED]`
- **Not verified:** Production multi-node Kubernetes/EKS deployment, HorizontalPodAutoscaler, and local `helm` execution on the author's host Mac (where `helm` is not installed).


---

# Chapter 23: Helm and the Repository Chart

Writing raw Kubernetes YAML files works for one environment, but copying and editing manifests for every change—changing image tags, port numbers, or monitored service lists—quickly drifts out of sync. **Helm** solves this by acting as a package manager and templating engine for Kubernetes. This chapter explains Helm from first principles, walks through every file in [`deploy/helm/server-health-check/`](https://github.com/Attrivishal/server-health-check/tree/main/deploy/helm/server-health-check), examines its hardened security context, and compares Helm against Docker Compose and Terraform.

## Helm Fundamentals: Charts, Values, Templates, and Releases

A **Helm chart** is a packaged collection of parameterized Kubernetes YAML **templates** (`templates/`), default configuration **values** (`values.yaml`), and metadata (`Chart.yaml`). When you run `helm install shc ...` or `helm upgrade shc ...`, Helm merges `values.yaml` (plus any `--set` flags) into the Go templates, **renders** final Kubernetes YAML, sends it to the Kubernetes API server, and records a versioned **release** (`shc` revision `1`, `2`, `3`...). If revision `2` breaks, `helm rollback shc 1` restores the prior working manifests.

## Repository Chart Structure (`deploy/helm/server-health-check/`)

1. **[`Chart.yaml`](https://github.com/Attrivishal/server-health-check/blob/main/deploy/helm/server-health-check/Chart.yaml):** Declares `apiVersion: v2`, `name: server-health-check`, `type: application`, chart `version: 0.1.0`, and `appVersion: "1.0.0"`.
2. **[`templates/_helpers.tpl`](https://github.com/Attrivishal/server-health-check/blob/main/deploy/helm/server-health-check/templates/_helpers.tpl):** Defines reusable label and naming helpers (`shc.fullname` and `shc.labels`).
3. **[`templates/configmap.yaml`](https://github.com/Attrivishal/server-health-check/blob/main/deploy/helm/server-health-check/templates/configmap.yaml):** Renders `values.yaml`'s `config.services` and `config.thresholds` into `services.json` and `thresholds.json` via `toPrettyJson`. (Note: There is **no** `templates/secret.yaml` in this chart; adding PostgreSQL `DATABASE_URL` support in Kubernetes would require a `Secret` template or External Secrets `[FUTURE IMPROVEMENT]`.)
4. **[`templates/service.yaml`](https://github.com/Attrivishal/server-health-check/blob/main/deploy/helm/server-health-check/templates/service.yaml):** Exposes `ClusterIP` ports `8088` (`status`) and `9090` (`metrics`).
5. **[`templates/deployment.yaml`](https://github.com/Attrivishal/server-health-check/blob/main/deploy/helm/server-health-check/templates/deployment.yaml):** Configures the Pod spec, environment variables (`SERVICES_CONFIG`, `THRESHOLDS_CONFIG`, `LOG_FILE=/tmp/monitor.jsonl`, `HEARTBEAT_FILE=/tmp/monitor-heartbeat`), Prometheus scrape annotations (`prometheus.io/scrape: "true"`, `port: "9090"`, `path: "/metrics"`), `/health` liveness and readiness probes, and volume mounts.

## Security Context, Read-Only Root, and Writable `/tmp`

Both `podSecurityContext` and `containerSecurityContext` in [`values.yaml`](https://github.com/Attrivishal/server-health-check/blob/main/deploy/helm/server-health-check/values.yaml#L20-L31) enforce strict runtime hardening:
- **`runAsNonRoot: true` and `runAsUser: 10001`:** Refuses to start the Pod if the image ever tries to run as `root`.
- **`readOnlyRootFilesystem: true` and `capabilities.drop: ["ALL"]`:** Prevents any writes to `/app` or OS binaries and strips all Linux root capabilities.
- **Writable `/tmp` `emptyDir`:** Because `/app` and `/var/log` are read-only, `deployment.yaml` mounts an ephemeral `emptyDir` volume at `/tmp` so `LOG_FILE` (`/tmp/monitor.jsonl`) and `HEARTBEAT_FILE` (`/tmp/monitor-heartbeat`) succeed cleanly.

## Helm Lint, `kind` Smoke Testing, and Immutable Tags

Notice that `values.yaml` defaults `image.tag` to `"latest"` for local convenience, whereas immutable deployments should pass a commit-SHA tag via `--set image.tag=sha-...`. In [`.github/workflows/tests.yml`](https://github.com/Attrivishal/server-health-check/blob/main/.github/workflows/tests.yml#L304-L335) (`helm-kind-smoke`, `[CI-VERIFIED]`):
1. `helm lint deploy/helm/server-health-check` validates chart syntax and template rendering.
2. `docker build -t server-health-check-monitor:kind .` builds the image and loads it into a `kind` cluster (`cluster_name: kind`).
3. `helm install shc ... --set image.tag=kind --wait --timeout 120s` deploys the chart and blocks until `readinessProbe` (`GET /health`) passes.
4. `kubectl port-forward svc/shc 18088:8088` + `curl -fsS http://127.0.0.1:18088/health` verifies live HTTP `200` `{"status":"ok"}`.

## Comparing Helm with Docker Compose and Terraform

| Tool | What It Manages | Role in This Repository |
|---|---|---|
| **Docker Compose** | Local multi-container stacks on one host. | Local dev & fault-injection (`compose.yaml`, `[CI-VERIFIED]`). |
| **Helm** | Versioned *application releases inside* an existing Kubernetes cluster. | K8s portability (`deploy/helm/`, `[CI-VERIFIED]` via `kind`). |
| **Terraform** | Underlying *cloud infrastructure* (VPC, RDS, ECS, S3, IAM). | AWS target (`infra/`, `[TERRAFORM SOURCE ONLY]` / `[NOT DEPLOYED]`). |

## Production Scenario: A Bad `values.yaml` Override Caught by `readinessProbe` and Rollback

Suppose an operator runs `helm upgrade shc ... --set image.tag=broken-build --wait --timeout 120s`. Kubernetes creates a new Pod, `kubelet` checks `readinessProbe` (`GET /health`), and the broken container fails to answer. `helm upgrade --wait` aborts with a timeout error while the prior healthy Pod stays up; running `helm rollback shc` restores the previous release cleanly.

---

## 1. Chapter Summary
[`deploy/helm/server-health-check/`](https://github.com/Attrivishal/server-health-check/tree/main/deploy/helm/server-health-check) packages the monitor into a versioned Helm chart (`Chart.yaml`, `values.yaml`, `_helpers.tpl`, `configmap.yaml`, `service.yaml`, `deployment.yaml`). It enforces `runAsNonRoot`, `runAsUser: 10001`, `readOnlyRootFilesystem: true`, `drop: ["ALL"]`, writable `/tmp` `emptyDir`, `/health` probes, and Prometheus scrape annotations—verified in CI via `helm lint` and a live `kind` cluster smoke test (`[CI-VERIFIED]`).

## 2. Key Terms
- **Helm Chart & Release:** Parameterized Kubernetes template package and a specific deployed instance/revision of it.
- **`values.yaml`:** Default configuration inputs merged into `templates/`.
- **`securityContext`:** Pod/container settings enforcing non-root UID, read-only rootfs, and dropped capabilities.
- **`emptyDir`:** Ephemeral Pod-scoped writable directory mounted at `/tmp`.

## 3. Architecture Decision
**Decision:** Hardcode `runAsNonRoot`, `readOnlyRootFilesystem: true`, and `capabilities.drop: ["ALL"]` in `values.yaml`, and direct `LOG_FILE` and `HEARTBEAT_FILE` to a writable `/tmp` `emptyDir`.
**Why:** Meets Kubernetes Pod Security restricted-style best practices while allowing the Python monitor to write heartbeats and JSONL logs cleanly.

## 4. Failure Model
- **Template syntax error:** Caught immediately by `helm lint` in CI.
- **Broken container image:** `readinessProbe` on `/health` fails, preventing `helm --wait` from marking the release healthy.
- **PostgreSQL secrets in K8s:** Not included (`templates/secret.yaml` does not exist; `[FUTURE IMPROVEMENT]`).

## 5. Production Exercise
Inspect [`deploy/helm/server-health-check/values.yaml`](https://github.com/Attrivishal/server-health-check/blob/main/deploy/helm/server-health-check/values.yaml) and [`templates/deployment.yaml`](https://github.com/Attrivishal/server-health-check/blob/main/deploy/helm/server-health-check/templates/deployment.yaml), and trace every setting that allows `monitor` to run with `readOnlyRootFilesystem: true`. (Note: `helm` is not installed locally on the host Mac, so `helm lint` and `kind` are verified in GitHub Actions `helm-kind-smoke`.)

## 6. Interview Explanation
> *"Our Helm chart packages the monitor's Deployment, ClusterIP Service, and ConfigMap (`services.json` and `thresholds.json`), enforcing `runAsNonRoot` UID 10001, `readOnlyRootFilesystem`, dropped Linux capabilities, a writable `/tmp` `emptyDir`, Prometheus scrape annotations, and `/health` liveness/readiness probes. Every push lints the chart and installs it into a `kind` cluster in CI, while Terraform—not Helm—manages underlying AWS infrastructure."*

## 7. Review Questions
1. Why does `deployment.yaml` mount an `emptyDir` at `/tmp` when `readOnlyRootFilesystem: true` is set?
2. What is the difference between what Helm manages and what Terraform manages?
3. Why does `helm-kind-smoke` pass `--set image.tag=kind` instead of relying on `values.yaml`'s default `"latest"`?

## 8. Next Chapter Link
Next: **Chapter 24: AWS Networking** (`24-aws-networking.md`), where we study AWS accounts, regions, Availability Zones, 2-AZ VPCs, public/private subnets, VPC endpoints, NAT trade-offs, and chained security groups (`[TERRAFORM SOURCE ONLY]`).

## 9. Sources and Evidence
- **Helm chart files:** [`deploy/helm/server-health-check/Chart.yaml`](https://github.com/Attrivishal/server-health-check/blob/main/deploy/helm/server-health-check/Chart.yaml), [`values.yaml`](https://github.com/Attrivishal/server-health-check/blob/main/deploy/helm/server-health-check/values.yaml), [`templates/_helpers.tpl`](https://github.com/Attrivishal/server-health-check/blob/main/deploy/helm/server-health-check/templates/_helpers.tpl), [`templates/configmap.yaml`](https://github.com/Attrivishal/server-health-check/blob/main/deploy/helm/server-health-check/templates/configmap.yaml), [`templates/deployment.yaml`](https://github.com/Attrivishal/server-health-check/blob/main/deploy/helm/server-health-check/templates/deployment.yaml), [`templates/service.yaml`](https://github.com/Attrivishal/server-health-check/blob/main/deploy/helm/server-health-check/templates/service.yaml) `[CI-VERIFIED]`
- **CI `helm lint` + `kind` smoke test:** [`.github/workflows/tests.yml`](https://github.com/Attrivishal/server-health-check/blob/main/.github/workflows/tests.yml#L304-L335) (`helm-kind-smoke`, run `53267281225`) `[CI-VERIFIED]`
- **AWS ECS/EKS status:** [`infra/aws/`](https://github.com/Attrivishal/server-health-check/tree/main/infra/aws) targets ECS Fargate (not EKS) and is `[TERRAFORM SOURCE ONLY]` / `[NOT DEPLOYED]`.
- **Not verified:** Kubernetes `Secret` template for PostgreSQL (`[FUTURE IMPROVEMENT]`), local host `helm` execution (`helm` not installed on Mac), and live EKS deployment.


---

# Chapter 24: AWS Networking

> **Status Notice:** Every AWS resource and network topology described in this chapter is **`[TERRAFORM SOURCE ONLY]`** and **`[NOT DEPLOYED]`**. It has been statically validated with Terraform, TFLint, Trivy, and Checkov in CI, and has **not** been provisioned in a live AWS account.

In Docker Compose, containers communicate over a single-host bridge network. In AWS, you must design your own isolated virtual network from scratch—deciding which resources are reachable from the internet, which stay private, how traffic flows between tiers, and how private containers reach AWS APIs without paying unnecessary hourly fees. This chapter teaches cloud networking from first principles and walks through [`infra/aws/network.tf`](https://github.com/Attrivishal/server-health-check/blob/main/infra/aws/network.tf) and [`infra/aws/security.tf`](https://github.com/Attrivishal/server-health-check/blob/main/infra/aws/security.tf).

## AWS Accounts, Regions, Availability Zones, and VPCs

An **AWS Account** is an isolated billing and security boundary. Inside an account, AWS operates geographic **Regions** (such as `us-east-1`), and each Region contains multiple physically separated **Availability Zones (AZs)** with independent power and networking.

A **VPC (Virtual Private Cloud)** is your private, software-defined network inside a Region. In [`infra/aws/network.tf`](https://github.com/Attrivishal/server-health-check/blob/main/infra/aws/network.tf#L1-L6), `aws_vpc.main` (`[TERRAFORM SOURCE ONLY]`) reserves the **CIDR** block `10.40.0.0/16` (65,536 private IPv4 addresses) with `enable_dns_hostnames = true` and `enable_dns_support = true` so private DNS resolution works inside the VPC.

## Two-AZ Subnets, Route Tables, and Internet Gateways

[`infra/aws/main.tf`](https://github.com/Attrivishal/server-health-check/blob/main/infra/aws/main.tf#L1-L9) slices the first two available AZs (`local.azs`) and divides `10.40.0.0/16` into four `/24` **subnets** (256 IPs each):
- **Public Subnets (`10.40.0.0/24` and `10.40.1.0/24`):** Attached to `aws_route_table.public`, which sends `0.0.0.0/0` (default internet-bound traffic) to `aws_internet_gateway.main` (**IGW**). Notice `map_public_ip_on_launch = false` prevents accidental public IP assignment. When `var.public_alb` is `true`, the Application Load Balancer (ALB) sits here.
- **Private Subnets (`10.40.10.0/24` and `10.40.11.0/24`):** Attached to `aws_route_table.private`, which has **no** route to the Internet Gateway. Both ECS Fargate tasks (`assign_public_ip = false`) and RDS PostgreSQL (`publicly_accessible = false`) live here, and when `var.public_alb` is `false`, the internal ALB sits here too (`infra/aws/alb.tf`).

## Private Connectivity Without NAT (VPC Endpoints vs. NAT Gateway)

Private ECS tasks still need to pull Docker images from ECR, read secrets from Secrets Manager, and write logs to CloudWatch. Normally, private subnets reach AWS APIs through a **NAT Gateway**—which costs roughly `~$32/month` idle plus data fees.

Instead, `network.tf` (`[TERRAFORM SOURCE ONLY]`) disables NAT by default (`enable_nat_gateway = false`) and provisions five **VPC Endpoints**:
1. **Four Interface Endpoints (`ecr.api`, `ecr.dkr`, `logs`, `secretsmanager`):** Place private elastic network interfaces inside `aws_subnet.private` with `private_dns_enabled = true` so AWS API traffic never leaves the VPC.
2. **One S3 Gateway Endpoint:** Attached to `aws_route_table.private` at zero hourly cost so ECR can download container image layers stored in S3.

If an operator needs the monitor to probe *external* internet URLs (like `githubstatus.com`), setting `enable_nat_gateway = true` creates a single `aws_nat_gateway` in `public[0]` and adds `0.0.0.0/0` in `aws_route_table.private`. Using a single NAT saves cost over two NATs, with one trade-off: if `azs[0]` fails, outbound internet probing fails until recovered.

## Stateful Security Groups and Traffic Chaining (`ALB → ECS → RDS`)

A **Security Group** is a virtual, **stateful firewall** attached to network interfaces: if an inbound rule permits a request, the return response is automatically allowed without a separate outbound rule. [`infra/aws/security.tf`](https://github.com/Attrivishal/server-health-check/blob/main/infra/aws/security.tf) enforces **least-privilege traffic chaining**:

```text
Internet / VPC Clients
   | (80/443)
   v
[ALB SG] ---> (:8088/:9090) ---> [ECS SG] ---> (:5432) ---> [RDS SG]
                                    |
                                    +---> (:443) ---> [VPC Endpoints SG]
```

- **`aws_security_group.alb`:** Allows inbound `80` and `443` from `0.0.0.0/0` (when `public_alb = true`) or VPC CIDR (when internal), and allows outbound `8088`/`9090` to VPC CIDR.
- **`aws_security_group.ecs`:** Allows inbound `8088` and `9090` **strictly from `aws_security_group.alb.id`**, outbound `5432` **strictly to `aws_security_group.rds.id`**, and outbound `443` to VPC CIDR (plus `0.0.0.0/0` only when `enable_nat_gateway` is `true`).
- **`aws_security_group.rds`:** Allows inbound `5432` **strictly from `aws_security_group.ecs.id`**. Neither the internet nor any other VPC resource can connect to PostgreSQL.

## What Terraform Static Checks Prove—and What They Do Not

Passing `terraform fmt`, `validate`, `tflint`, `trivy`, and `checkov` in CI proves the network definitions are syntactically valid and follow security rules. It does **not** prove live packet routing, VPC endpoint DNS resolution, or AZ failover (`[NOT DEPLOYED]`).

## Production Scenario (Source-Only): External Probe Timeouts With `enable_nat_gateway = false`

Suppose an operator deploys `infra/aws/` (`[TERRAFORM SOURCE ONLY]`) with default `enable_nat_gateway = false` and configures `SERVICES_JSON` to monitor `https://www.githubstatus.com/...`. Because private subnets have VPC endpoints for AWS services only and no `0.0.0.0/0` NAT route, ECS pulls the image and connects to RDS normally, but every external `githubstatus` probe times out after `2.0s` (`TimeoutError`). Enabling `enable_nat_gateway = true`—or probing only internal VPC targets—resolves the design mismatch.

---

## 1. Chapter Summary
[`infra/aws/network.tf`](https://github.com/Attrivishal/server-health-check/blob/main/infra/aws/network.tf) and [`infra/aws/security.tf`](https://github.com/Attrivishal/server-health-check/blob/main/infra/aws/security.tf) (`[TERRAFORM SOURCE ONLY]` / `[NOT DEPLOYED]`) define a 2-AZ `10.40.0.0/16` VPC separating public subnets (IGW + optional public ALB) from private subnets (ECS Fargate + RDS PostgreSQL 16). Four VPC Interface Endpoints plus an S3 Gateway Endpoint provide private AWS API access without requiring a NAT Gateway by default, while stateful security groups strictly chain `ALB → ECS → RDS`.

## 2. Key Terms
- **VPC & CIDR (`10.40.0.0/16`):** Isolated virtual network and its IP address range.
- **Public vs. Private Subnet:** Subnets with a route to an Internet Gateway versus subnets isolated from direct internet access.
- **VPC Interface / Gateway Endpoints:** Private AWS service access inside the VPC without traversing the public internet or a NAT Gateway.
- **Security-Group Chaining:** Referencing upstream security group IDs (`alb` → `ecs` → `rds`) instead of wide CIDR blocks.

## 3. Architecture Decision
**Decision:** Disable `enable_nat_gateway` by default, use VPC Interface + S3 Gateway Endpoints for ECR/Logs/Secrets Manager, and chain security groups `ALB → ECS → RDS`.
**Why:** Eliminates idle NAT Gateway charges (~$32/mo) for internal-only deployments and enforces least-privilege network segmentation.

## 4. Failure Model (`[TERRAFORM SOURCE ONLY]`)
- **External HTTP targets probed with `enable_nat_gateway = false`:** Probes time out (`TimeoutError`) because private subnets have no `0.0.0.0/0` route.
- **Single-AZ failure when `enable_nat_gateway = true`:** A single NAT Gateway in `public[0]` creates a single point of failure for outbound internet probes.
- **Direct access attempt to RDS port `5432`:** Dropped by `aws_security_group.rds` unless originating from `aws_security_group.ecs.id`.

## 5. Production Exercise
Inspect [`infra/aws/network.tf`](https://github.com/Attrivishal/server-health-check/blob/main/infra/aws/network.tf) and [`infra/aws/security.tf`](https://github.com/Attrivishal/server-health-check/blob/main/infra/aws/security.tf) and run static validation without AWS credentials:

```bash
terraform -chdir=infra/aws fmt -check -recursive && terraform -chdir=infra/aws init -backend=false && terraform -chdir=infra/aws validate
```

Verify how `aws_vpc_security_group_ingress_rule.rds_from_ecs` references `aws_security_group.ecs.id` rather than `aws_vpc.main.cidr_block`.

## 6. Interview Explanation
> *"In our source-only AWS Terraform, we built a 2-AZ `10.40.0.0/16` VPC where ECS Fargate and RDS sit in private subnets with no public IPs. Security groups chain strictly from ALB to ECS (`8088`/`9090`) to RDS (`5432`). To avoid idle NAT Gateway costs, private tasks pull ECR images, fetch secrets, and ship logs through VPC Interface and S3 Gateway Endpoints, with NAT Gateway kept as an optional flag if external internet probing is required."*

## 7. Review Questions
1. How do private ECS tasks pull ECR container images when `enable_nat_gateway = false`?
2. Why does `aws_security_group.rds` reference `aws_security_group.ecs.id` instead of `10.40.0.0/16`?
3. What happens if `public_alb = false` in `infra/aws/alb.tf`?

## 8. Next Chapter Link
Next: **Chapter 25: AWS Architecture** (`25-aws-architecture.md`), where we examine the ALB, ECS Fargate, RDS PostgreSQL 16, ECR, Secrets Manager, CloudWatch, SNS, and AWS Budgets in detail (`[TERRAFORM SOURCE ONLY]`).

## 9. Sources and Evidence
- **VPC, subnets, routes, NAT & endpoints:** [`infra/aws/network.tf`](https://github.com/Attrivishal/server-health-check/blob/main/infra/aws/network.tf), [`infra/aws/main.tf`](https://github.com/Attrivishal/server-health-check/blob/main/infra/aws/main.tf) `[TERRAFORM SOURCE ONLY]` / `[NOT DEPLOYED]`
- **Chained security groups:** [`infra/aws/security.tf`](https://github.com/Attrivishal/server-health-check/blob/main/infra/aws/security.tf) `[TERRAFORM SOURCE ONLY]` / `[NOT DEPLOYED]`
- **ALB, ECS & RDS subnet placement:** [`infra/aws/alb.tf`](https://github.com/Attrivishal/server-health-check/blob/main/infra/aws/alb.tf), [`infra/aws/ecs.tf`](https://github.com/Attrivishal/server-health-check/blob/main/infra/aws/ecs.tf), [`infra/aws/rds.tf`](https://github.com/Attrivishal/server-health-check/blob/main/infra/aws/rds.tf) `[TERRAFORM SOURCE ONLY]` / `[NOT DEPLOYED]`
- **Static IaC CI checks:** [`.github/workflows/tests.yml`](https://github.com/Attrivishal/server-health-check/blob/main/.github/workflows/tests.yml) (`terraform-validation`, `tflint`, `trivy-terraform-scan`, `checkov-policy-scan`, run `53267281225`) `[CI-VERIFIED]`
- **Not verified:** Live AWS VPC packet routing, endpoint DNS resolution, and AZ failover (`[NOT DEPLOYED]`).


---

# Chapter 25: AWS Architecture

> **Status Notice:** Every AWS resource and runtime behavior described in this chapter is **`[TERRAFORM SOURCE ONLY]`** and **`[NOT DEPLOYED]`**. None of these resources exist in a live AWS account.

In Chapter 24, we built the virtual network (`10.40.0.0/16`) and chained security groups (`ALB → ECS → RDS`). Now we place the compute, load balancing, database, container registry, secrets, and logging services inside that network. This chapter walks through the complete AWS reference architecture defined across [`infra/aws/`](https://github.com/Attrivishal/server-health-check/tree/main/infra/aws) and [`infra/bootstrap/`](https://github.com/Attrivishal/server-health-check/tree/main/infra/bootstrap), explaining how each service works and why **ECS Fargate** was chosen over EC2 and EKS.

## Ingress Flow: ALB, TLS 1.3, and HTTP-to-HTTPS Redirect

[`infra/aws/alb.tf`](https://github.com/Attrivishal/server-health-check/blob/main/infra/aws/alb.tf) (`[TERRAFORM SOURCE ONLY]`) defines an **Application Load Balancer (ALB)** (`aws_lb.main`) with `drop_invalid_header_fields = true` to block malformed HTTP requests:
- **HTTP Listener (`:80`):** Immediately redirects all plaintext HTTP traffic with `HTTP 301` to `HTTPS` on port `443` (`aws_lb_listener.http_redirect`).
- **HTTPS Listener (`:443`):** Terminates TLS using `ssl_policy = "ELBSecurityPolicy-TLS13-1-2-2021-06"` (**TLS 1.3**) and `var.acm_certificate_arn` (enforced by `check "tls_required"` in `main.tf`), forwarding traffic to `aws_lb_target_group.app` (`target_type = "ip"`, port `8088`).
- **ALB Health Checks:** Polls `/health` every `30s` (`healthy_threshold = 2`, `unhealthy_threshold = 3`), routing traffic only to healthy Fargate task IPs.

## Compute: ECS Fargate, Migration Task, and Circuit Breakers

[`infra/aws/ecs.tf`](https://github.com/Attrivishal/server-health-check/blob/main/infra/aws/ecs.tf) (`[TERRAFORM SOURCE ONLY]`) uses **Amazon ECS** with **Fargate**—a serverless compute engine where AWS provisions and patches the underlying servers for you. Why Fargate over **EC2** or **EKS**?
- **Versus EC2:** Eliminates managing host OS patching, SSH keys, and instance autoscaling for a single `256` CPU / `512` MiB container.
- **Versus EKS:** Avoids EKS's `~$73/month` control-plane fee and Kubernetes cluster-upgrade overhead for a single-service prototype.

`ecs.tf` defines two **task definitions** (`readonlyRootFilesystem = true`, `capabilities.drop = ["ALL"]`, writable `/tmp` volume, shipping `stdout` via `awslogs` to `aws_cloudwatch_log_group.app` with 30-day retention):
1. **`aws_ecs_task_definition.migrate`:** One-off task running `python -m src.migrate` before service rollouts.
2. **`aws_ecs_task_definition.app`:** Long-running `monitor` container with a container-level `healthCheck` inspecting `/tmp/monitor-heartbeat`, `SERVICES_JSON`/`THRESHOLDS_JSON` overrides, and `desired_count = 1` in `aws_ecs_service.app`. Crucially, `aws_ecs_service.app` enables **`deployment_circuit_breaker { enable = true, rollback = true }`**: if a new task definition fails container or ALB `/health` checks, ECS automatically aborts the rollout and **rolls back** to the previous stable task definition.

## Database, Secrets, Registry, and State (`RDS`, `Secrets Manager`, `ECR`, `S3`/`KMS`)

- **RDS PostgreSQL 16 ([`infra/aws/rds.tf`](https://github.com/Attrivishal/server-health-check/blob/main/infra/aws/rds.tf), `[TERRAFORM SOURCE ONLY]`):** Private (`publicly_accessible = false`), `storage_encrypted = true`, `backup_retention_period = 7`, `rds.force_ssl = 1` via `aws_db_parameter_group.main`, and **`manage_master_user_password = true`** so AWS Secrets Manager generates and rotates the master password without storing it in Terraform state. `aws_secretsmanager_secret.app` stores `STATUS_AUTH_PASSWORD`, and ECS injects both secrets securely at task startup. Availability defaults to single-AZ (`multi_az = false`) to keep demo costs low, with `var.multi_az` available for production HA.
- **Amazon ECR ([`infra/aws/ecr.tf`](https://github.com/Attrivishal/server-health-check/blob/main/infra/aws/ecr.tf), `[TERRAFORM SOURCE ONLY]`):** Enforces `image_tag_mutability = "IMMUTABLE"` (preventing tag overwrites), `scan_on_push = true`, and a lifecycle policy keeping the 10 most recent tagged (`v`, `sha-`, `release-`) images.
- **S3 State & KMS ([`infra/bootstrap/main.tf`](https://github.com/Attrivishal/server-health-check/blob/main/infra/bootstrap/main.tf), `[TERRAFORM SOURCE ONLY]`):** Stores Terraform state in a KMS-encrypted (`aws_kms_key.tfstate`), versioned, TLS-only, public-access-blocked S3 bucket.
- **Optional Guardrails (`infra/aws/observability.tf`):** Disabled-by-default SNS topic, 4 CloudWatch alarms, and `$25` AWS Budget.

## Deployment, Database Outage, and Cost Behavior

- **Deployment & Rollback:** `deploy-aws-oidc.yml` (`[TERRAFORM SOURCE ONLY]`) pushes an immutable `sha-*` tag to ECR, runs `migrate`, and updates the ECS service; if `migrate` fails, the service is untouched, and if `app` crashes, ECS's circuit breaker rolls back automatically.
- **Database Outage:** If RDS goes down, `PostgresHistoryStore` fails fast on startup (`run_monitor()` exits), causing ECS/ALB health checks to fail rather than silently dropping data to SQLite.
- **Cost Implications (`[DOCUMENTED]` planning estimate, not a live invoice):** Leaving ALB (`~$18–$22/mo`), RDS `db.t3.micro` (`~$15–$18/mo`), and Fargate (`~$9/mo`) running 24/7 costs roughly **`~$42–$52/month`** (`us-east-1`), whereas a same-day ephemeral test followed by `terraform destroy` typically stays under `$1–$3`.

## Production Scenario (Source-Only): Circuit-Breaker Rollback on a Broken Image

Suppose an engineer pushes a bad configuration change inside a new `sha-abc123` ECR image (`[TERRAFORM SOURCE ONLY]`). The `migrate` task succeeds, and ECS starts the new `monitor` task. During startup, `load_configuration()` rejects an invalid `SERVICES_JSON` override and exits non-zero. After consecutive task failures, ECS's `deployment_circuit_breaker` detects the unhealthy rollout, stops launching broken tasks, and automatically restores the prior stable task definition so the ALB keeps serving `/health` `200`.

---

## 1. Chapter Summary
[`infra/aws/`](https://github.com/Attrivishal/server-health-check/tree/main/infra/aws) and [`infra/bootstrap/`](https://github.com/Attrivishal/server-health-check/tree/main/infra/bootstrap) (`[TERRAFORM SOURCE ONLY]` / `[NOT DEPLOYED]`) define a serverless AWS architecture: an HTTPS (TLS 1.3) ALB with HTTP→HTTPS redirect routing to private ECS Fargate tasks (`readonlyRootFilesystem`, `drop ALL`, `deployment_circuit_breaker` rollback), backed by private encrypted RDS PostgreSQL 16 (`manage_master_user_password`, `rds.force_ssl = 1`), Secrets Manager, immutable ECR images, CloudWatch Logs, and KMS-encrypted S3 Terraform state.

## 2. Key Terms
- **ECS Fargate:** Serverless container execution without managing EC2 instances or EKS control planes.
- **Deployment Circuit Breaker:** ECS feature that detects failing new tasks and rolls back automatically.
- **Immutable ECR Tags:** Setting (`IMMUTABLE`) preventing an existing `sha-*` image tag from being overwritten.
- **`manage_master_user_password`:** RDS feature delegating master password generation and rotation to Secrets Manager.

## 3. Architecture Decision
**Decision:** Run the monitor on ECS Fargate with private encrypted RDS PostgreSQL 16, Secrets Manager injection, immutable ECR tags, and `deployment_circuit_breaker` rollback.
**Why:** Minimizes operational overhead compared to EC2/EKS while enforcing TLS, secret isolation, and automated rollbacks.

## 4. Failure Model (`[TERRAFORM SOURCE ONLY]`)
- **Broken app container:** `deployment_circuit_breaker` aborts rollout and reverts to the last healthy revision.
- **RDS unavailable:** `PostgresHistoryStore` fails fast; ALB marks target unhealthy after 3 failed `/health` checks.
- **Single-AZ RDS (`multi_az = false`):** Lower cost for ephemeral demos, but has downtime during AZ failover unless `multi_az = true` is set.

## 5. Production Exercise
Inspect [`infra/aws/ecs.tf`](https://github.com/Attrivishal/server-health-check/blob/main/infra/aws/ecs.tf) and [`infra/aws/rds.tf`](https://github.com/Attrivishal/server-health-check/blob/main/infra/aws/rds.tf), and run static TFLint and Trivy scans locally:

```bash
(cd infra/aws && tflint --format=compact) && trivy config --severity HIGH,CRITICAL infra/aws
```

Verify that `aws_db_instance.main` has `manage_master_user_password = true`, `storage_encrypted = true`, and `publicly_accessible = false`.

## 6. Interview Explanation
> *"Our source-only AWS architecture places an ALB with TLS 1.3 and HTTP-to-HTTPS redirect in front of private ECS Fargate tasks (`readonlyRootFilesystem`, dropped capabilities, `deployment_circuit_breaker` rollback) backed by private encrypted RDS PostgreSQL 16 with `rds.force_ssl=1` and Secrets Manager managed passwords. We chose Fargate over EKS to avoid control-plane overhead for a single service, and ECR immutable tags ensure clean rollbacks."*

## 7. Review Questions
1. Why does `infra/aws/rds.tf` use `manage_master_user_password = true` instead of `random_password` in Terraform state?
2. What does `deployment_circuit_breaker { enable = true, rollback = true }` do if a new ECS task keeps crashing?
3. Why was ECS Fargate chosen over Amazon EKS in this repository?

## 8. Next Chapter Link
Next: **Chapter 26: AWS Identity and GitHub OIDC** (`26-aws-identity-and-github-oidc.md`), where we examine IAM roles, trust policies, `github-plan` vs. `github-deploy`, root ARN rejection, and keyless OIDC deployment (`[TERRAFORM SOURCE ONLY]`).

## 9. Sources and Evidence
- **ALB, ECS, RDS, ECR, IAM, Observability Terraform:** [`infra/aws/alb.tf`](https://github.com/Attrivishal/server-health-check/blob/main/infra/aws/alb.tf), [`ecs.tf`](https://github.com/Attrivishal/server-health-check/blob/main/infra/aws/ecs.tf), [`rds.tf`](https://github.com/Attrivishal/server-health-check/blob/main/infra/aws/rds.tf), [`ecr.tf`](https://github.com/Attrivishal/server-health-check/blob/main/infra/aws/ecr.tf), [`iam.tf`](https://github.com/Attrivishal/server-health-check/blob/main/infra/aws/iam.tf), [`observability.tf`](https://github.com/Attrivishal/server-health-check/blob/main/infra/aws/observability.tf) `[TERRAFORM SOURCE ONLY]` / `[NOT DEPLOYED]`
- **Bootstrap KMS S3 state:** [`infra/bootstrap/main.tf`](https://github.com/Attrivishal/server-health-check/blob/main/infra/bootstrap/main.tf) `[TERRAFORM SOURCE ONLY]` / `[NOT DEPLOYED]`
- **Cost planning estimates & architecture docs:** [`README.md`](https://github.com/Attrivishal/server-health-check/blob/main/README.md) (`AWS Reference Architecture & Cost Estimates`), [`docs/aws-architecture.md`](https://github.com/Attrivishal/server-health-check/blob/main/docs/aws-architecture.md) `[DOCUMENTED]`
- **Static CI checks:** [`.github/workflows/tests.yml`](https://github.com/Attrivishal/server-health-check/blob/main/.github/workflows/tests.yml) (`terraform-validation`, `tflint`, `trivy-terraform-scan`, `checkov-policy-scan`, run `53267281225`) `[CI-VERIFIED]`
- **Not verified:** Live AWS `terraform apply`, live ALB/ECS/RDS execution, live circuit-breaker rollback, and actual AWS billing invoices (`[NOT DEPLOYED]`).


---

# Chapter 26: AWS Identity and GitHub OIDC

> **Status Notice:** Every AWS IAM role, OIDC provider, and deployment workflow described in this chapter is **`[TERRAFORM SOURCE ONLY]`** and **`[NOT DEPLOYED]`**. None of these roles or OIDC trusts exist in a live AWS account.

To deploy containers or run `terraform plan` from GitHub Actions, CI needs permission to talk to AWS. Historically, teams created static **IAM users** and pasted long-lived `AWS_ACCESS_KEY_ID` and `AWS_SECRET_ACCESS_KEY` strings into GitHub Secrets. Those static keys never expire on their own: if leaked in a log or third-party action, an attacker holds permanent access. **IAM Roles** paired with **GitHub OIDC (OpenID Connect)** eliminate long-lived keys completely. This chapter explains cloud identity from first principles and walks through [`infra/bootstrap/main.tf`](https://github.com/Attrivishal/server-health-check/blob/main/infra/bootstrap/main.tf), [`infra/aws/iam.tf`](https://github.com/Attrivishal/server-health-check/blob/main/infra/aws/iam.tf), and [`.github/workflows/deploy-aws-oidc.yml`](https://github.com/Attrivishal/server-health-check/blob/main/.github/workflows/deploy-aws-oidc.yml).

## Cloud Identity: IAM Users, Roles, Trust Policies, and Permissions

In AWS **IAM (Identity and Access Management)**, an **IAM user** is a permanent identity with long-lived credentials, whereas an **IAM role** is a temporary identity that trusted workloads **assume** to receive short-lived **session credentials** (`AccessKeyId`, `SecretAccessKey`, and `SessionToken`) that expire automatically.

Every IAM role has two separate policies:
- **Trust policy (`assume_role_policy`):** Answers *"Who is allowed to assume this role?"* (Authentication).
- **Permissions policy:** Answers *"Once assumed, what AWS APIs can this role call?"* (Authorization).

For example, inside [`infra/aws/iam.tf`](https://github.com/Attrivishal/server-health-check/blob/main/infra/aws/iam.tf) (`[TERRAFORM SOURCE ONLY]`), `task_execution` trusts `ecs-tasks.amazonaws.com` and is granted `AmazonECSTaskExecutionRolePolicy` plus `secretsmanager:GetSecretValue` scoped strictly to `aws_secretsmanager_secret.app.arn` and `aws_db_instance.main.master_user_secret[0].secret_arn`.

## How GitHub Actions OIDC Works (Keyless Workload Identity)

With **OIDC**, GitHub Actions proves its **workload identity** cryptographically without stored AWS keys:
1. A workflow declares `permissions: id-token: write`.
2. GitHub signs a short-lived **OIDC JWT token** containing claims about *which repository*, *which branch/ref*, and *which GitHub environment* triggered the job (`sub` claim) and *who* the token is for (`aud: sts.amazonaws.com`).
3. `aws-actions/configure-aws-credentials` sends that token to AWS STS (`AssumeRoleWithWebIdentity`).
4. AWS verifies the signature against `aws_iam_openid_connect_provider.github` (`https://token.actions.githubusercontent.com`), checks the role's **trust-policy conditions**, and issues temporary credentials for that single job.

## `github-plan` vs. `github-deploy`: Separating Read-Only Plan From Deployment

[`infra/bootstrap/main.tf`](https://github.com/Attrivishal/server-health-check/blob/main/infra/bootstrap/main.tf#L67-L194) (`[TERRAFORM SOURCE ONLY]`) creates two distinct OIDC roles so pull requests cannot mutate production:

| Role | Trust Policy `sub` Condition | Permissions Policy | Used By |
|---|---|---|---|
| **`github-plan`** | `StringLike`: `repo:Attrivishal/server-health-check:*` | AWS `ReadOnlyAccess` | PR `terraform-plan` job (`tests.yml`). |
| **`github-deploy`** | `StringEquals`: `repo:Attrivishal/server-health-check:environment:aws-deploy` | ECR push, ECS deploy/run-task, `iam:PassRole` (`ecs-tasks.amazonaws.com`), S3 state + KMS | Manual `deploy-aws-oidc.yml` (`environment: aws-deploy`). |

Because `github-deploy` requires `:environment:aws-deploy`, even a compromised pull request on a feature branch **cannot** assume the deploy role—only jobs authorized to enter the protected `aws-deploy` GitHub environment can.

## Refusing `:root` ARNs and Verification Gaps

In [`.github/workflows/deploy-aws-oidc.yml`](https://github.com/Attrivishal/server-health-check/blob/main/.github/workflows/deploy-aws-oidc.yml#L62-L65), the workflow explicitly checks `AWS_DEPLOY_ROLE_ARN` and exits `1` if it ends in `:root`—enforcing the repository rule never to deploy with the AWS account root identity (`arn:aws:iam::434927108661:root`).

**Verification status:** Both `infra/bootstrap/` and `deploy-aws-oidc.yml` pass static Terraform/Trivy/CodeQL checks (`[CI-VERIFIED]`), but **neither OIDC role assumption nor live ECS deployment has been executed against AWS** (`[NOT DEPLOYED]`, `[REQUIRES VERIFICATION]`).

## Production Scenario (Source-Only): Blocked Pull-Request Role Assumption

Suppose a contributor opens a pull request modifying `infra/aws/` and tries to run `deploy-aws-oidc.yml` or assume `github-deploy` from a PR workflow (`[TERRAFORM SOURCE ONLY]`). Because the PR's OIDC `sub` claim is `repo:Attrivishal/server-health-check:pull_request`—not `:environment:aws-deploy`—AWS STS rejects `AssumeRoleWithWebIdentity` with `AccessDenied`. Meanwhile, `terraform-plan` can only assume the read-only `github-plan` role, keeping live infrastructure safe from untrusted PR code.

---

## 1. Chapter Summary
[`infra/bootstrap/main.tf`](https://github.com/Attrivishal/server-health-check/blob/main/infra/bootstrap/main.tf) and [`.github/workflows/deploy-aws-oidc.yml`](https://github.com/Attrivishal/server-health-check/blob/main/.github/workflows/deploy-aws-oidc.yml) (`[TERRAFORM SOURCE ONLY]` / `[NOT DEPLOYED]`) replace static AWS access keys with **GitHub Actions OIDC** temporary session credentials. Separating read-only `github-plan` (any repo ref) from `github-deploy` (strictly locked to `environment:aws-deploy`), scoping `iam:PassRole` to `ecs-tasks.amazonaws.com`, and rejecting `:root` ARNs enforce least privilege across CI/CD.

## 2. Key Terms
- **IAM Role:** A temporary assumable identity with a trust policy (*who*) and permissions policy (*what*).
- **GitHub OIDC:** Protocol exchanging signed GitHub JWT tokens for short-lived AWS STS credentials.
- **Trust Policy Condition (`sub` / `aud`):** Rules restricting role assumption to a specific GitHub repository and environment.
- **`iam:PassRole`:** Permission allowing ECS deployment to attach execution/task roles, scoped to `ecs-tasks.amazonaws.com`.

## 3. Architecture Decision
**Decision:** Use keyless GitHub OIDC with separate `github-plan` (read-only) and `github-deploy` (environment-locked) roles instead of storing static IAM user keys in GitHub Secrets.
**Why:** Eliminates permanent credential theft risk and prevents unapproved pull requests from mutating AWS resources.

## 4. Failure Model (`[TERRAFORM SOURCE ONLY]`)
- **Wrong repo/environment in OIDC `sub`:** AWS STS denies `AssumeRoleWithWebIdentity`.
- **Root ARN supplied to `deploy-aws-oidc.yml`:** Workflow aborts before contacting AWS.
- **Missing GitHub `aws-deploy` variables:** Workflow skips or fails fast in validation.

## 5. Production Exercise
Inspect [`infra/bootstrap/main.tf`](https://github.com/Attrivishal/server-health-check/blob/main/infra/bootstrap/main.tf) (`L67–L194`) and run static Terraform + Trivy validation on the bootstrap stack:

```bash
terraform -chdir=infra/bootstrap fmt -check -recursive && terraform -chdir=infra/bootstrap init -backend=false && terraform -chdir=infra/bootstrap validate && trivy config --severity HIGH,CRITICAL infra/bootstrap
```

Compare the `StringLike` trust condition on `github_plan` with the `StringEquals` `:environment:` condition on `github_deploy`.

## 6. Interview Explanation
> *"Instead of storing long-lived AWS access keys in GitHub Secrets, our source-only bootstrap Terraform creates a GitHub OIDC provider and two separate roles: `github-plan` with `ReadOnlyAccess` for PRs, and `github-deploy` locked strictly via `StringEquals` to `environment:aws-deploy` with scoped ECR, ECS, S3/KMS state, and `iam:PassRole` permissions. The workflow also refuses `:root` ARNs."*

## 7. Review Questions
1. What is the difference between an IAM role's *trust policy* and its *permissions policy*?
2. Why does `github-deploy` require `environment:aws-deploy` in its OIDC `sub` condition while `github-plan` uses `StringLike`?
3. Why does `deploy-aws-oidc.yml` check `if echo "$AWS_DEPLOY_ROLE_ARN" | grep -q ':root$'`?

## 8. Next Chapter Link
Next: **Chapter 27: Terraform and State Bootstrap** (`27-terraform-and-state-bootstrap.md`), where we examine declarative IaC, KMS-encrypted S3 state, native `use_lockfile = true` locking, and static validation (`fmt`, `validate`, TFLint, Trivy, Checkov).

## 9. Sources and Evidence
- **OIDC provider, `github-plan`, `github-deploy`, KMS S3 state:** [`infra/bootstrap/main.tf`](https://github.com/Attrivishal/server-health-check/blob/main/infra/bootstrap/main.tf) `[TERRAFORM SOURCE ONLY]` / `[NOT DEPLOYED]`
- **ECS task & execution IAM roles:** [`infra/aws/iam.tf`](https://github.com/Attrivishal/server-health-check/blob/main/infra/aws/iam.tf) `[TERRAFORM SOURCE ONLY]` / `[NOT DEPLOYED]`
- **OIDC deployment & plan workflows:** [`.github/workflows/deploy-aws-oidc.yml`](https://github.com/Attrivishal/server-health-check/blob/main/.github/workflows/deploy-aws-oidc.yml), [`.github/workflows/tests.yml`](https://github.com/Attrivishal/server-health-check/blob/main/.github/workflows/tests.yml) (`terraform-plan`) `[TERRAFORM SOURCE ONLY]` / `[NOT EXECUTED]`
- **Account admin handoff & root restriction:** [`docs/aws-account-admin-handoff.md`](https://github.com/Attrivishal/server-health-check/blob/main/docs/aws-account-admin-handoff.md) `[DOCUMENTED]`
- **Not verified:** Live AWS STS `AssumeRoleWithWebIdentity` exchange and live `deploy-aws-oidc.yml` execution (`[NOT DEPLOYED]`).


---

# Chapter 27: Terraform and State Bootstrap

> **Status Notice:** Both [`infra/bootstrap/`](https://github.com/Attrivishal/server-health-check/tree/main/infra/bootstrap) and [`infra/aws/`](https://github.com/Attrivishal/server-health-check/tree/main/infra/aws) are **`[TERRAFORM SOURCE ONLY]`** and **`[NOT DEPLOYED]`**. Static checks pass in CI, but no S3 state bucket, KMS key, or AWS resource has been created.

Clicking through the AWS Console to create VPCs, load balancers, and databases works once, but cannot be repeated reliably across environments or reviewed in pull requests. Worse, manual changes drift away from documentation. **Terraform** solves this using **Infrastructure as Code (IaC)**. This chapter explains Terraform from first principles and examines how this repository separates its one-time **bootstrap layer** (`infra/bootstrap/`) from its **application layer** (`infra/aws/`).

## Declarative Infrastructure, Providers, Resources, and State

Instead of writing step-by-step scripts (*"create VPC, then wait, then..."*), Terraform is **declarative**: you describe the **desired state** using `.tf` files, and Terraform computes how to reach it:
- **Providers & Lock Files:** Plugins (such as `hashicorp/aws ~> 5.0` and `hashicorp/random ~> 3.6` in `versions.tf`) pinned to exact checksums in `.terraform.lock.hcl` so every engineer and CI runner uses identical provider binaries.
- **Resources, Variables, Outputs, Modules:** `resource` blocks declare infrastructure (`aws_vpc`, `aws_ecs_service`), `variable` blocks parameterize inputs (`variables.tf`), `output` blocks expose values (`outputs.tf`), and root/child directories act as reusable **modules**.
- **Refresh, Plan, Apply, Destroy:** `terraform plan` refreshes current state against real infrastructure (detecting **configuration drift** if someone edited AWS manually) and previews changes before `terraform apply` mutates anything or `terraform destroy` tears it down.

**Terraform state** (`terraform.tfstate`) is the JSON file mapping your `.tf` resource names to real AWS resource IDs. Keeping state in local files is unsafe for teams and CI: if two people run `apply` simultaneously, state corrupts, and local files are easily lost.

## Remote State, S3 Native Locking (`use_lockfile`), and Secrets in State

In [`infra/aws/versions.tf`](https://github.com/Attrivishal/server-health-check/blob/main/infra/aws/versions.tf#L6-L7) and [`infra/aws/backend.hcl.example`](https://github.com/Attrivishal/server-health-check/blob/main/infra/aws/backend.hcl.example) (`[TERRAFORM SOURCE ONLY]`), `infra/aws/` uses an active partial `backend "s3" {}` block with `encrypt = true` and **`use_lockfile = true`**.
- **Why no DynamoDB lock table?** Historically, Terraform S3 backends required a separate DynamoDB table for **state locking** (preventing concurrent `apply` runs). Modern Terraform (`>= 1.10`; verified locally at `v1.17.3`) supports **native S3 lockfiles**, eliminating the extra DynamoDB resource and cost.
- **Secrets in state:** Terraform state stores sensitive attributes in plain JSON—which is why state buckets must be encrypted and why `infra/aws/rds.tf` uses `manage_master_user_password = true` so the RDS master password is never stored in Terraform state (though `random_password.status` for `STATUS_AUTH_PASSWORD` still lives in state, making KMS encryption mandatory).

## Bootstrap Layer (`infra/bootstrap/`) vs. Application Layer (`infra/aws/`)

You cannot store `infra/aws/` state inside an S3 bucket that does not exist yet (a classic chicken-and-egg problem). Therefore, the repository separates two layers (`docs/deployment.md`):

1. **Bootstrap Layer ([`infra/bootstrap/`](https://github.com/Attrivishal/server-health-check/tree/main/infra/bootstrap), `[TERRAFORM SOURCE ONLY]`):** Uses local state once (run by a non-root human admin) to create:
   - `aws_kms_key.tfstate` (key rotation enabled) + `aws_s3_bucket.tfstate` (KMS-encrypted, `versioning` enabled for state recovery, `public_access_block` blocking all public ACLs/policies, and a bucket policy denying any non-TLS `aws:SecureTransport = false` request).
   - GitHub OIDC provider plus `github-plan` and `github-deploy` IAM roles with S3 + KMS state access.
2. **Application Layer ([`infra/aws/`](https://github.com/Attrivishal/server-health-check/tree/main/infra/aws), `[TERRAFORM SOURCE ONLY]`):** Initializes with `terraform init -backend-config=backend.hcl` pointing to the bootstrap bucket, isolating application resources (`VPC`, `ALB`, `ECS`, `RDS`) from IAM/state ownership.

Remember: passing `terraform fmt`, `validate`, `tflint`, `trivy`, and `checkov` in CI (`[CI-VERIFIED]`) proves syntax and static policy compliance—it does **not** prove the infrastructure is live (`[NOT DEPLOYED]`).

## Production Scenario (Source-Only): Concurrent `apply` Blocked by S3 Lockfile

Suppose a developer starts `terraform -chdir=infra/aws apply` locally while a colleague also tries to run `apply` against the same `backend.hcl` state key (`[TERRAFORM SOURCE ONLY]`). Terraform creates a `.tflock` object in the KMS-encrypted S3 state bucket (`use_lockfile = true`). The second `apply` detects the lock immediately and aborts with a lock error instead of overwriting `terraform.tfstate` and orphaning AWS resources.

---

## 1. Chapter Summary
**Terraform** manages infrastructure declaratively using pinned providers (`.terraform.lock.hcl`), state mapping, and `plan`/`apply`/`destroy` workflows. This repository splits one-time account setup (`infra/bootstrap/`: KMS-encrypted, versioned, public-access-blocked, TLS-only S3 state bucket + GitHub OIDC roles) from application infrastructure (`infra/aws/`: partial `backend "s3" {}` with `use_lockfile = true` instead of DynamoDB)—all `[TERRAFORM SOURCE ONLY]` and `[NOT DEPLOYED]`.

## 2. Key Terms
- **Declarative IaC:** Describing the desired end state rather than imperative creation scripts.
- **Configuration Drift:** Divergence between `.tf` files and real cloud resources caused by manual console edits.
- **Remote State & Locking (`use_lockfile = true`):** Storing `terraform.tfstate` in encrypted S3 with native lockfiles to prevent concurrent `apply` corruption.
- **Bootstrap Layer (`infra/bootstrap/`):** One-time stack creating the S3 state bucket and OIDC roles required by `infra/aws/`.

## 3. Architecture Decision
**Decision:** Separate `infra/bootstrap/` from `infra/aws/`, enforce KMS + versioning + public-access block + TLS-only S3 policies, and use native S3 `use_lockfile = true` instead of DynamoDB.
**Why:** Solves the state-bucket chicken-and-egg problem, isolates blast radius, and removes DynamoDB lock-table management.

## 4. Failure Model (`[TERRAFORM SOURCE ONLY]`)
- **Running `infra/aws` without `backend.hcl`:** `terraform init -input=false` fails fast on missing `bucket` config (use `-backend=false` for offline validation).
- **Non-TLS S3 request:** Denied by `aws_s3_bucket_policy.tfstate_tls`.
- **Accidental state deletion:** Recoverable via `aws_s3_bucket_versioning.tfstate`.

## 5. Production Exercise
Verify both Terraform stacks offline (`-backend=false`) and inspect `infra/aws/backend.hcl.example`:

```bash
terraform -chdir=infra/aws init -backend=false && terraform -chdir=infra/aws validate && terraform -chdir=infra/bootstrap init -backend=false && terraform -chdir=infra/bootstrap validate
```

Note why `backend "s3" {}` in `infra/aws/versions.tf` requires `-backend=false` when no live AWS S3 bucket exists yet.

## 6. Interview Explanation
> *"We split Terraform into two layers: `infra/bootstrap/` provisions a KMS-encrypted, versioned, public-blocked, TLS-only S3 state bucket and GitHub OIDC roles (`github-plan` and `github-deploy`), and `infra/aws/` uses that remote S3 backend with Terraform's native `use_lockfile = true` instead of DynamoDB. Together with RDS `manage_master_user_password = true`, this minimizes secrets in state and isolates blast radius."*

## 7. Review Questions
1. Why can't `infra/bootstrap/` store its own remote state inside the S3 bucket it creates on the very first `apply`?
2. Why is a DynamoDB table not required for state locking in `infra/aws/backend.hcl.example`?
3. What four protections does `infra/bootstrap/main.tf` apply to `aws_s3_bucket.tfstate`?

## 8. Next Chapter Link
Next: **Chapter 28: CI/CD Pipeline** (`28-cicd-pipeline.md`), where we trace all 13 jobs in `.github/workflows/tests.yml` and the keyless `deploy-aws-oidc.yml` workflow.

## 9. Sources and Evidence
- **Bootstrap & Application Terraform:** [`infra/bootstrap/`](https://github.com/Attrivishal/server-health-check/tree/main/infra/bootstrap), [`infra/aws/versions.tf`](https://github.com/Attrivishal/server-health-check/blob/main/infra/aws/versions.tf), [`infra/aws/backend.hcl.example`](https://github.com/Attrivishal/server-health-check/blob/main/infra/aws/backend.hcl.example), [`docs/deployment.md`](https://github.com/Attrivishal/server-health-check/blob/main/docs/deployment.md) `[TERRAFORM SOURCE ONLY]` / `[NOT DEPLOYED]`
- **Static CI checks:** [`.github/workflows/tests.yml`](https://github.com/Attrivishal/server-health-check/blob/main/.github/workflows/tests.yml) (`terraform-validation`, `tflint`, `trivy-terraform-scan`, `checkov-policy-scan`, run `53267281225`) `[CI-VERIFIED]`
- **Not verified:** Live `terraform apply` on `infra/bootstrap/` or `infra/aws/`, live S3 `use_lockfile` locking, and CI `terraform-plan` (skipped without OIDC vars) (`[NOT DEPLOYED]`).


---

# Chapter 28: CI/CD Pipeline

Running tests manually on a developer laptop does not guarantee that a repository works on a clean machine, passes security scans, or deploys safely. **Continuous Integration (CI)** automatically builds and tests every commit on clean runners, while **Continuous Delivery (CD)** packages verified artifacts and drives repeatable deployments. This chapter traces the repository's complete CI/CD pipeline across [`.github/workflows/tests.yml`](https://github.com/Attrivishal/server-health-check/blob/main/.github/workflows/tests.yml), [`codeql.yml`](https://github.com/Attrivishal/server-health-check/blob/main/.github/workflows/codeql.yml), [`.github/dependabot.yml`](https://github.com/Attrivishal/server-health-check/blob/main/.github/dependabot.yml), and [`deploy-aws-oidc.yml`](https://github.com/Attrivishal/server-health-check/blob/main/.github/workflows/deploy-aws-oidc.yml)—strictly separating CI-verified checks from source-only AWS deployment.

## CI/CD Fundamentals: Triggers, Jobs, Runners, and Dependency Graphs

In **GitHub Actions**, workflows are triggered by repository events (`push`, `pull_request`, `schedule`, or manual `workflow_dispatch`). Each workflow splits work into parallel **jobs** running on fresh, ephemeral **Ubuntu runners** (`ubuntu-latest`), using `needs:` edges to ensure slow integration tests only run after fast unit and config checks pass.

## The 13-Job CI & DevSecOps Workflow (`.github/workflows/tests.yml`)

On every `push` and `pull_request`, `tests.yml` executes **12 active `[CI-VERIFIED]` jobs** (verified green on `main` commit `6dc11c5`, run `53267281225`) plus **1 gated job** (`terraform-plan`):

1. **Fast Static & Unit Gates:**
   - `unit-tests`: Compiles `src`, `test_support`, and `tests`, then discovers all 42 tests with `coverage report -m` (executing 41 unit/loopback tests and skipping 1 opt-in PostgreSQL test, which executes in `postgres-integration`).
   - `ruff-lint`: Runs pinned `ruff==0.17.8` against `pyproject.toml`.
   - `compose-config`: Validates `compose.yaml` and `--profile observability`.
   - `terraform-validation`, `tflint` (using `GITHUB_TOKEN` to avoid GitHub API rate limits), `trivy-terraform-scan` (SARIF artifact + fail on `HIGH,CRITICAL`), and `checkov-policy-scan`.
2. **Dependent Integration & Security Gates (`needs:`):**
   - `compose-smoke` & `scenario-smoke`: Build the container and verify `/health`, `/api/status`, `/metrics`, and the `ready → unhealthy → recovered → unhealthy` fault-injection lifecycle (`scripts/scenario_smoke.sh`).
   - `postgres-integration`: Spins up a real `postgres:16-alpine` **service container**, applies `migrations/001_init.sql`, and runs `tests/test_postgres_integration.py`.
   - `trivy-container-scan`: Builds the Docker image, uploads a SARIF report, and fails on unfixed-excluded `HIGH,CRITICAL` CVEs.
   - `helm-kind-smoke`: Runs `helm lint`, creates a `kind` cluster (`cluster_name: kind`), installs the Helm chart, and curls `/health`.
3. **Gated PR Plan (`terraform-plan`, `[NOT EXECUTED]`):** Runs on `pull_request` only when `AWS_PLAN_ROLE_ARN` and `TF_STATE_BUCKET` are configured, assuming the read-only `github-plan` OIDC role.

Alongside `tests.yml`, **[`codeql.yml`](https://github.com/Attrivishal/server-health-check/blob/main/.github/workflows/codeql.yml)** (`[CI-VERIFIED]`, run `53267281188`) runs CodeQL SAST across `python` and `actions`, and **[`.github/dependabot.yml`](https://github.com/Attrivishal/server-health-check/blob/main/.github/dependabot.yml)** opens weekly PRs for `github-actions`, `pip`, and `docker` updates.

## Keyless AWS Deployment Workflow (`deploy-aws-oidc.yml` — `[TERRAFORM SOURCE ONLY]` / `[NOT DEPLOYED]`)

[`deploy-aws-oidc.yml`](https://github.com/Attrivishal/server-health-check/blob/main/.github/workflows/deploy-aws-oidc.yml) is a manual `workflow_dispatch` pipeline gated by `confirm_deploy == 'DEPLOY'` and the protected `aws-deploy` GitHub environment:

```text
Manual Dispatch ("DEPLOY") -> Refuse :root ARN -> GitHub OIDC STS AssumeRole
  -> ECR Login -> Build sha-<12> Image -> Trivy Scan (fail HIGH/CRITICAL)
  -> Push Immutable Image -> Run One-Off ECS Migration Task (src.migrate)
  -> Render Task Def -> ECS Deploy + Wait for Stability (Circuit Breaker)
  -> Optional ALB /health Smoke Test
```

Because this workflow targets AWS resources that have not been provisioned, it has **never been executed against live AWS** (`[NOT DEPLOYED]`).

## Production Incident: When CI Catches Both Rate Limits and Cluster Naming Drift

During early `main` CI runs on this repository, two real CI failures occurred before reaching green run `53267281225`:
1. `tflint --init` made unauthenticated requests to `api.github.com` from a shared runner IP and failed with `HTTP 403 API rate limit exceeded`—resolved by passing `GITHUB_TOKEN: ${{ github.token }}`.
2. `helm-kind-smoke` failed on `kind load docker-image` because `helm/kind-action@v1` defaulted the cluster name to `chart-testing` instead of `kind`—resolved by setting `cluster_name: kind`.

Fixing both in `tests.yml` turned the entire 12-job pipeline green without touching application code.

---

## 1. Chapter Summary
The repository separates **`[CI-VERIFIED]` verification** ([`.github/workflows/tests.yml`](https://github.com/Attrivishal/server-health-check/blob/main/.github/workflows/tests.yml), [`codeql.yml`](https://github.com/Attrivishal/server-health-check/blob/main/.github/workflows/codeql.yml), [`.github/dependabot.yml`](https://github.com/Attrivishal/server-health-check/blob/main/.github/dependabot.yml)) from **`[TERRAFORM SOURCE ONLY]` / `[NOT DEPLOYED]` AWS delivery** ([`deploy-aws-oidc.yml`](https://github.com/Attrivishal/server-health-check/blob/main/.github/workflows/deploy-aws-oidc.yml)). Every commit on `main` runs unit tests, coverage, Ruff, PostgreSQL 16 integration, Docker Compose smoke/fault tests, Helm/`kind` Kubernetes tests, Trivy SARIF scans, TFLint, Checkov, and CodeQL, while manual OIDC deployment stops behind protected environment gates until AWS is bootstrapped.

## 2. Key Terms
- **Service Container:** Ephemeral database container (`postgres:16-alpine`) attached to a CI job for real integration tests.
- **`needs:` Dependency Graph:** Ensuring integration and image scans run only after fast unit/config checks pass.
- **Artifact Promotion (`sha-*`):** Building and scanning a single immutable commit-tagged image before deploying it.
- **Idempotent Pipeline:** Re-running CI or migration steps (`src.migrate`) safely produces the same state.

## 3. Architecture Decision
**Decision:** Gate slow Docker/`kind`/Postgres jobs behind fast static checks via `needs:`, enforce Trivy `HIGH,CRITICAL` failure before pushing ECR images, and run `src.migrate` before updating the ECS service.
**Why:** Gives developers rapid feedback on syntax/unit errors while preventing vulnerable images or broken schemas from reaching production.

## 4. Failure Model
- **Trivy finds `HIGH`/`CRITICAL` CVE:** `deploy-aws-oidc.yml` fails *before* `docker push`, keeping vulnerable images out of ECR (`[TERRAFORM SOURCE ONLY]`).
- **One-off migration fails (`exitCode != 0`):** Workflow aborts before modifying the running ECS service.
- **New ECS task fails health checks:** ECS `deployment_circuit_breaker` automatically rolls back (`[TERRAFORM SOURCE ONLY]`).

## 5. Production Exercise
Inspect the job dependency graph in [`.github/workflows/tests.yml`](https://github.com/Attrivishal/server-health-check/blob/main/.github/workflows/tests.yml) and verify the latest `main` runs with the GitHub CLI (if authenticated) or locally run the exact `unit-tests` and `ruff-lint` commands:

```bash
python3 -m compileall -q src test_support tests && python3 -m unittest discover -s tests -v && ruff check --no-cache --config pyproject.toml src tests
```

## 6. Interview Explanation
> *"Our CI/CD pipeline runs 12 active jobs on every push—splitting fast unit/coverage, Ruff, Compose, and Terraform static checks (`fmt`, `validate`, `TFLint`, `Trivy`, `Checkov`) from dependent Docker Compose fault-injection tests, real PostgreSQL 16 service-container tests, and Helm/`kind` Kubernetes smoke tests, plus CodeQL SAST and Dependabot. For AWS, our source-only `deploy-aws-oidc.yml` workflow uses keyless GitHub OIDC, blocks `:root` ARNs, scans images with Trivy before pushing immutable `sha-*` tags to ECR, runs `src.migrate` as a one-off ECS task, and deploys with circuit-breaker rollback."*

## 7. Review Questions
1. Why does `deploy-aws-oidc.yml` run Trivy *before* `docker push`?
2. Why does `tests.yml` use a `postgres:16-alpine` service container in `postgres-integration` instead of mocking `psycopg`?
3. What is the difference between what is `[CI-VERIFIED]` in `tests.yml` and what is `[NOT DEPLOYED]` in `deploy-aws-oidc.yml`?

## 8. Next Chapter Link
Next: **Chapter 29: DevSecOps and Supply-Chain Security** (`29-devsecops.md`), where we examine CI/CD threat vectors, fork PR risks, workflow injection, secret masking, and artifact integrity.

## 9. Sources and Evidence
- **CI & DevSecOps workflow:** [`.github/workflows/tests.yml`](https://github.com/Attrivishal/server-health-check/blob/main/.github/workflows/tests.yml) (run `53267281225`, 12 active jobs passed; `terraform-plan` skipped without OIDC vars) `[CI-VERIFIED]`
- **CodeQL SAST & Dependabot:** [`.github/workflows/codeql.yml`](https://github.com/Attrivishal/server-health-check/blob/main/.github/workflows/codeql.yml) (run `53267281188`), [`.github/dependabot.yml`](https://github.com/Attrivishal/server-health-check/blob/main/.github/dependabot.yml) `[CI-VERIFIED]`
- **OIDC ECS deploy workflow:** [`.github/workflows/deploy-aws-oidc.yml`](https://github.com/Attrivishal/server-health-check/blob/main/.github/workflows/deploy-aws-oidc.yml) `[TERRAFORM SOURCE ONLY]` / `[NOT DEPLOYED]`
- **Not verified:** Live execution of `deploy-aws-oidc.yml` and `terraform-plan` against bootstrapped AWS accounts (`[NOT DEPLOYED]`).


---

# Chapter 29: DevSecOps and Supply-Chain Security

Traditional software teams treated security as a final gate: developers wrote code, operations built servers, and a separate security team audited the system right before release. That model breaks under continuous delivery because findings arrive too late, fixes require expensive rework, and modern applications assemble most of their runtime from third-party libraries, base container images, and CI/CD plugins. **DevSecOps** integrates automated security verification directly into the developer workflow and CI/CD pipeline so every commit is checked for code flaws, vulnerable dependencies, misconfigured infrastructure, and supply-chain risks before anything ships.

This chapter examines how `server-health-check` implements DevSecOps and supply-chain controls across [`.github/workflows/tests.yml`](https://github.com/Attrivishal/server-health-check/blob/main/.github/workflows/tests.yml), [`codeql.yml`](https://github.com/Attrivishal/server-health-check/blob/main/.github/workflows/codeql.yml), [`deploy-aws-oidc.yml`](https://github.com/Attrivishal/server-health-check/blob/main/.github/workflows/deploy-aws-oidc.yml), [`.github/dependabot.yml`](https://github.com/Attrivishal/server-health-check/blob/main/.github/dependabot.yml), [`SECURITY.md`](https://github.com/Attrivishal/server-health-check/blob/main/SECURITY.md), and [`docs/threat-model.md`](https://github.com/Attrivishal/server-health-check/blob/main/docs/threat-model.md)—while clearly stating what is `[CI-VERIFIED]`, what is `[TERRAFORM SOURCE ONLY]` / `[NOT DEPLOYED]`, and where CI scanning has inherent limits.

## Shift-Left Security and Defense in Depth

**Shift-left security** means moving security checks earlier in the software lifecycle—from production audits into local linting, pull-request checks, and pre-push image scans. No single scanner catches every class of risk, so the repository layers multiple specialized tools across different artifact types:

| Layer | Tool / Control | Target | Enforcement in This Repository |
| --- | --- | --- | --- |
| Code lint & bug patterns | **Ruff** (`ruff==0.17.8`) | `src/`, `tests/` | Fails CI (`[CI-VERIFIED]`) |
| Semantic SAST | **CodeQL** | `python`, `actions` | Uploads SARIF & alerts (`[CI-VERIFIED]`) |
| Container CVEs | **Trivy** (`v0.77.0`) | Built Docker image | SARIF artifact + fails on `HIGH,CRITICAL` (`[CI-VERIFIED]`) |
| IaC misconfigurations | **Trivy** (`config`) | `infra/aws` | SARIF artifact + fails on `HIGH,CRITICAL` (`[CI-VERIFIED]`) |
| IaC linting | **TFLint** (`aws` `0.33.0`) | `infra/aws` | Fails CI on lint errors (`[CI-VERIFIED]`) |
| Policy-as-Code | **Checkov** | `infra/aws`, `infra/bootstrap` | Advisory `--soft-fail` (`[CI-VERIFIED]`) |
| Dependency updates | **Dependabot** | `github-actions`, `pip`, `docker` | Weekly automated PRs (`[CI-VERIFIED]`) |
| Coordinated disclosure | **GitHub Security Advisories** | All repo components | Documented in `SECURITY.md` (`[DOCUMENTED]`) |

## Static Analysis: Ruff and CodeQL

### Ruff (`ruff-lint`)

**Ruff** is a fast Python linter that checks source code without executing it. In [`pyproject.toml`](https://github.com/Attrivishal/server-health-check/blob/main/pyproject.toml), the repository enables rule families `E`, `F`, `W`, `B` (flake8-bugbear), `SIM` (simplify), `BLE` (blind-except), `EXE` (executable-script permissions), and `RUF`, while ignoring `E501` (long SQL/Prometheus strings) and excluding `TRY` so `load_configuration()` preserves its uniform `ValueError` contract. CI pins `ruff==0.17.8` in `tests.yml` so new upstream rules cannot unexpectedly break unrelated pull requests.

### CodeQL SAST (`.github/workflows/codeql.yml`)

**Static Application Security Testing (SAST)** analyzes source code for security vulnerabilities such as injection, unsafe deserialization, path traversal, and workflow-expression injection. Unlike a style linter, **CodeQL** builds a relational database of code syntax and data flow and runs semantic queries (`queries: security-extended,security-and-quality`) across two languages: `python` and `actions` (GitHub Actions workflow files themselves). Scanning `actions` is critical because untrusted pull-request inputs interpolated into `run:` blocks can compromise CI runners.

## Container and IaC Scanning: Trivy, TFLint, Checkov, and SARIF

### Vulnerability Severity, `HIGH,CRITICAL` Gates, and `ignore-unfixed`

Vulnerability databases (such as NVD and OS distro advisories) classify CVEs as `LOW`, `MEDIUM`, `HIGH`, or `CRITICAL` based on exploitability and impact. In `tests.yml`, `TRIVY_SEVERITY: "HIGH,CRITICAL"` and `TRIVY_EXIT_CODE: "1"` enforce a hard build gate:

- **Container image scan (`trivy-container-scan`):** Builds `server-health-check-monitor:ci` (which runs `apt-get upgrade -y` in [`Dockerfile`](https://github.com/Attrivishal/server-health-check/blob/main/Dockerfile) to pull patched Debian packages) and runs Trivy with `ignore-unfixed: true`. Ignoring unfixed CVEs prevents CI from blocking permanently on upstream base-image packages that have no vendor patch yet, while the SARIF artifact preserves visibility for periodic review.
- **Pre-push gate (`deploy-aws-oidc.yml`):** Before pushing an image to Amazon ECR (`[TERRAFORM SOURCE ONLY]` / `[NOT DEPLOYED]`), the deployment workflow scans the exact built image with `severity: HIGH,CRITICAL` and `exit-code: "1"`, stopping vulnerable artifacts from ever reaching the registry.

### IaC Scanning and Policy-as-Code

Infrastructure-as-Code (IaC) mistakes—like public S3 buckets, unencrypted databases, or overly broad security groups—create cloud exposure before a single line of application code runs:

- **TFLint (`tflint`):** Validates AWS-specific Terraform syntax, deprecated types, and provider rules (`plugin "aws"` `0.33.0` in [`infra/aws/.tflint.hcl`](https://github.com/Attrivishal/server-health-check/blob/main/infra/aws/.tflint.hcl)).
- **Trivy IaC (`trivy-terraform-scan`):** Scans `infra/aws` (`scan-type: config`) and fails the build on `HIGH,CRITICAL` misconfigurations.
- **Checkov (`checkov-policy-scan`):** Evaluates **policy-as-code** checks across both `infra/aws` and `infra/bootstrap`. Because `tests.yml` runs Checkov with `--compact --soft-fail`, Checkov surfaces advisory compliance findings in logs without blocking merges, while Trivy enforces the hard `HIGH,CRITICAL` gate.

### SARIF (Static Analysis Results Interchange Format)

Both Trivy jobs run twice: first with `format: sarif` and `exit-code: "0"` to upload `trivy-image-sarif` and `trivy-terraform-sarif` workflow artifacts, and second with `format: table` and `exit-code: "1"` to fail the job. **SARIF** is a standardized JSON schema for static-analysis findings that records rule IDs, severity, file paths, line numbers, and remediation links so tools and GitHub Security tabs can ingest results uniformly.

## Software Supply-Chain Security

Modern software supply chains extend beyond your own `src/` directory to include PyPI packages, Docker base images, GitHub Actions, and deployment pipelines.

### Pinned Dependencies, Dependabot, and SBOM Concepts

- **Pinned dependencies:** [`requirements.txt`](https://github.com/Attrivishal/server-health-check/blob/main/requirements.txt) pins exact versions (`psycopg[binary]==3.3.11`, `psycopg-pool==3.3.4`) rather than floating ranges like `>=3.0`, ensuring reproducible builds and preventing surprise upstream updates from breaking or compromising a release.
- **Dependabot (`.github/dependabot.yml`):** Automated weekly checks across `github-actions`, `pip`, and `docker` open pull requests when newer versions or security patches appear, letting CI validate every upgrade before merge.
- **SBOM concepts:** A **Software Bill of Materials (SBOM)** is a machine-readable inventory (such as CycloneDX or SPDX) listing every OS package, Python wheel, and transitive dependency inside a release artifact. While Trivy can generate SBOMs and inspects the image's package inventory during scans, this repository does not currently publish standalone SBOM artifacts (`[FUTURE IMPROVEMENT]`).

### Immutable Image Tags, SHA-Based Deployments, and Third-Party Actions

- **Immutable image tags & SHA-based deployments:** Mutable tags like `:latest` can be overwritten silently, making rollbacks unreliable and obscuring what code is actually running. In `deploy-aws-oidc.yml`, builds default to `sha-$(git rev-parse --short=12 HEAD)` and push to an ECR repository configured with immutable tags (`[TERRAFORM SOURCE ONLY]` / `[NOT DEPLOYED]`), binding every deployed container to an exact Git commit.
- **Third-party GitHub Actions:** Every `uses:` step in CI executes third-party code inside your runner. As noted explicitly in `tests.yml`, this repository uses explicit release tags (such as `actions/checkout@v7` and `aquasecurity/trivy-action@v0.36.0`) and recommends pinning to full 40-character commit SHAs during organization hardening, because git tags can theoretically be moved if an upstream maintainer account is compromised.

## CI/CD Trust Boundaries, Secrets, and Least Privilege

[`docs/threat-model.md`](https://github.com/Attrivishal/server-health-check/blob/main/docs/threat-model.md) defines explicit trust boundaries (`public/tenant network -> ALB -> ECS -> RDS`, `CI -> ECR`, `Terraform operator -> AWS`) and security controls:

- **Least-privilege workflow permissions:** `tests.yml` and `deploy-aws-oidc.yml` declare `permissions: id-token: write` and `contents: read` rather than broad `write-all` tokens; `codeql.yml` requests only `security-events: write`, `packages: read`, `actions: read`, and `contents: read`.
- **Secrets in logs & OIDC:** Neither `tests.yml` nor `deploy-aws-oidc.yml` stores long-lived `AWS_ACCESS_KEY_ID` secrets. `deploy-aws-oidc.yml` uses short-lived OIDC tokens, requires manual `confirm_deploy == 'DEPLOY'` inside the protected `aws-deploy` environment, and explicitly refuses any ARN ending in `:root` (`[TERRAFORM SOURCE ONLY]` / `[NOT DEPLOYED]`). Application logs sanitize probe URLs so embedded credentials are never written to stdout or JSONL files (`[IMPLEMENTED AND TESTED]`).
- **Secret scanning & advisories:** GitHub native secret scanning/push protection is a repository-level platform setting (`[REQUIRES VERIFICATION]` in GitHub Settings), while [`SECURITY.md`](https://github.com/Attrivishal/server-health-check/blob/main/SECURITY.md) directs researchers to report vulnerabilities privately via **GitHub Security Advisories** with a 72-hour acknowledgment target (`[DOCUMENTED]`).

## Triage, False Positives, and What CI Scanning Cannot Prove

**Test evidence is not security evidence:** 42 passing unit and integration tests prove functional behavior, not that dependencies lack CVEs or IAM policies are least-privilege. Conversely, **security scans have limits**:

1. **False positives & triage:** Scanners flag theoretical issues (for example, a CVE in a library function the application never calls, or a Checkov rule assuming a multi-tenant production VPC rather than a cost-bounded dev scope). Teams must triage findings—patching real risks, documenting accepted risks with owner and expiry (`docs/threat-model.md`), and avoiding blind suppression.
2. **Runtime & platform gaps:** CI scanners cannot verify live GitHub repository protection rules, IAM Identity Center setup, TLS certificate issuance, or zero-day vulnerabilities not yet in CVE databases.

## Production Incident: A Compromised Upstream Action Tag

Consider a realistic supply-chain incident: a maintainer account for a popular third-party GitHub Action is phished, and the attacker force-pushes malicious code onto the `@v4` release tag to exfiltrate `GITHUB_TOKEN` and environment variables from runner memory.

- **Blast radius in this repository:** Because `tests.yml` uses `contents: read` and holds no live AWS deployment credentials (`terraform-plan` and `deploy-aws-oidc.yml` require configured OIDC role variables and protected environments), the attacker cannot push directly to `main` or assume the production deploy role without environment approval.
- **Remediation:** Pin every third-party `uses:` step to an audited 40-character commit SHA, enable Dependabot (`github-actions`) to propose verified SHA bumps, and restrict workflow permissions to the minimum required scopes.

---

## 1. Chapter Summary
`server-health-check` implements layered DevSecOps across code, containers, dependencies, and IaC: Ruff (`ruff==0.17.8`), CodeQL (`python`, `actions`), Trivy container and Terraform scans (`HIGH,CRITICAL` fail gate + SARIF artifacts), TFLint, Checkov (`--soft-fail`), pinned `requirements.txt`, weekly Dependabot PRs, and coordinated disclosure via GitHub Security Advisories (`[CI-VERIFIED]` / `[DOCUMENTED]`). Source-only AWS delivery (`deploy-aws-oidc.yml`) adds pre-push Trivy blocking, immutable `sha-<12>` tags, and keyless OIDC (`[TERRAFORM SOURCE ONLY]` / `[NOT DEPLOYED]`).

## 2. Key Terms
- **Shift-Left Security:** Running automated security checks during coding and CI rather than waiting for post-build audits.
- **SAST:** Static analysis of source code and workflow definitions (CodeQL, Ruff) without executing the program.
- **SARIF:** Standardized JSON output format for exchanging static-analysis and vulnerability findings.
- **Policy-as-Code:** Automated compliance rules evaluated against IaC definitions (Checkov, Trivy `config`).
- **SBOM:** Machine-readable inventory of all software components and transitive dependencies in an artifact.

## 3. Architecture Decision
**Decision:** Enforce `HIGH,CRITICAL` failure gates in Trivy (with `ignore-unfixed: true` for OS packages in container scans) and run Checkov with `--soft-fail`, while pinning Python packages in `requirements.txt` and planning SHA pinning for third-party actions.
**Why:** Prevents known fixable critical vulnerabilities from blocking on unpatchable upstream OS packages while preserving full SARIF and Checkov audit visibility.

## 4. Failure Model
- **Critical CVE in `python:3.12-slim` or `psycopg`:** `trivy-container-scan` exits `1` in CI, and `deploy-aws-oidc.yml` aborts before `docker push` (`[TERRAFORM SOURCE ONLY]`).
- **High-severity Terraform misconfiguration:** `trivy-terraform-scan` exits `1` and blocks PRs before `terraform-plan` runs.
- **Stale unfixed CVEs ignored by `ignore-unfixed: true`:** Remain visible in `trivy-image-sarif` artifacts and require periodic human triage.

## 5. Production Exercise
Run the exact local static and policy checks that mirror CI (assuming `ruff` and `checkov` are installed locally) and inspect the SARIF upload steps in `.github/workflows/tests.yml`:

```bash
ruff check --no-cache --config pyproject.toml src tests
checkov -d infra/aws -d infra/bootstrap --framework terraform --compact --soft-fail
```

## 6. Interview Explanation
> *"We embed DevSecOps directly into CI/CD rather than treating security as a manual post-build step. Every push runs pinned Ruff linting, CodeQL SAST across Python and GitHub Actions, Trivy container and Terraform scans that upload SARIF reports and fail on fixable `HIGH,CRITICAL` findings, TFLint, Checkov policy checks, and weekly Dependabot updates. Dependencies are pinned in `requirements.txt`, the container runs non-root (`10001:10001`), and our source-only AWS deploy workflow scans `sha-*` images with Trivy before pushing to ECR via keyless OIDC."*

## 7. Review Questions
1. Why does `trivy-container-scan` enable `ignore-unfixed: true`, and what operational risk does that create if SARIF artifacts are never reviewed?
2. What is the difference between `trivy-terraform-scan` and `checkov-policy-scan` in `.github/workflows/tests.yml`?
3. Why is pinning third-party GitHub Actions to full commit SHAs stronger than pinning to `@v4` release tags?

## 8. Next Chapter Link
Next: **Chapter 30: Fault Injection and Smoke Testing** (`30-fault-injection-and-smoke-testing.md`), where we trace how `slowweb` and `scripts/scenario_smoke.sh` verify `ready -> unhealthy -> recovered -> unhealthy` state transitions under real container networking.

## 9. Sources and Evidence
- **CI security gates (Ruff, Trivy SARIF/fail, TFLint, Checkov):** [`.github/workflows/tests.yml`](https://github.com/Attrivishal/server-health-check/blob/main/.github/workflows/tests.yml), [`pyproject.toml`](https://github.com/Attrivishal/server-health-check/blob/main/pyproject.toml), [`infra/aws/.tflint.hcl`](https://github.com/Attrivishal/server-health-check/blob/main/infra/aws/.tflint.hcl) `[CI-VERIFIED]`
- **CodeQL SAST & Dependabot:** [`.github/workflows/codeql.yml`](https://github.com/Attrivishal/server-health-check/blob/main/.github/workflows/codeql.yml), [`.github/dependabot.yml`](https://github.com/Attrivishal/server-health-check/blob/main/.github/dependabot.yml) `[CI-VERIFIED]`
- **Security policy, threat model, pinned deps, non-root image:** [`SECURITY.md`](https://github.com/Attrivishal/server-health-check/blob/main/SECURITY.md), [`docs/threat-model.md`](https://github.com/Attrivishal/server-health-check/blob/main/docs/threat-model.md), [`requirements.txt`](https://github.com/Attrivishal/server-health-check/blob/main/requirements.txt), [`Dockerfile`](https://github.com/Attrivishal/server-health-check/blob/main/Dockerfile) `[IMPLEMENTED]` / `[DOCUMENTED]`
- **OIDC pre-push Trivy gate & immutable `sha-*` ECR tags:** [`.github/workflows/deploy-aws-oidc.yml`](https://github.com/Attrivishal/server-health-check/blob/main/.github/workflows/deploy-aws-oidc.yml) `[TERRAFORM SOURCE ONLY]` / `[NOT DEPLOYED]`
- **Platform settings & future gaps:** GitHub Secret Scanning (`[REQUIRES VERIFICATION]`), standalone SBOM artifact publishing (`[FUTURE IMPROVEMENT]`).


---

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


---

# Chapter 31: Testing Strategy

A monitoring system that silently misses an outage or pages operators on false alarms is worse than having no monitor at all. Because `server-health-check` combines a six-state lifecycle, concurrent probes, SQLite and PostgreSQL persistence, Prometheus metrics, an HTTP status console, Docker containers, Kubernetes manifests, and Terraform IaC, no single test type can validate the whole system. A sound **testing strategy** arranges fast, deterministic unit tests at the base, contract and integration tests in the middle, and bounded smoke and fault-injection tests at the top—so every layer verifies what the layers below it cannot.

This chapter examines the repository's complete testing strategy across [`tests/test_monitor.py`](https://github.com/Attrivishal/server-health-check/blob/main/tests/test_monitor.py), [`tests/test_postgres_integration.py`](https://github.com/Attrivishal/server-health-check/blob/main/tests/test_postgres_integration.py), [`scripts/scenario_smoke.sh`](https://github.com/Attrivishal/server-health-check/blob/main/scripts/scenario_smoke.sh), and [`.github/workflows/tests.yml`](https://github.com/Attrivishal/server-health-check/blob/main/.github/workflows/tests.yml).

## The Testing Pyramid in `server-health-check`

Rather than running slow Docker or Kubernetes setups for every small logic change, the repository organizes verification into four complementary layers:

1. **Unit & State-Machine Tests (`tests/test_monitor.py`, 41 tests):** Run in milliseconds with Python's standard-library `unittest` framework. They verify `evaluate_result()`, `AlertManager` deduplication and backoff, `Metrics` exposition, `HistoryStore` SQLite persistence, `load_configuration()`, `DedicatedServer` Basic Auth, and `run_migrations()` using deterministic inputs and dependency injection.
2. **Contract & Loopback Tests (`tests/test_monitor.py`):** Bind ephemeral `127.0.0.1` port-`0` HTTP/TCP servers (`DedicatedServer(0, ...)` and `ThreadingHTTPServer`) to verify real socket/HTTP framing, `/api/status` credential sanitization, and Prometheus metric series contracts without external network calls.
3. **Database Integration Tests (`tests/test_postgres_integration.py`, 1 test):** Opt-in (`SHC_RUN_POSTGRES_INTEGRATION=1` and `DATABASE_URL`) test executing `migrations/001_init.sql` and `PostgresHistoryStore` round-trips against a real `postgres:16-alpine` instance (`[CI-VERIFIED]`).
4. **End-to-End Smoke & Fault-Injection Tests (`compose-smoke`, `scenario-smoke`, `helm-kind-smoke`):** Verify the built container image, Docker Compose networking, `slowweb` fault injection, and Kubernetes `kind` deployment (`[CI-VERIFIED]`).

In total, the Python suite comprises **42 tests** (41 in `test_monitor.py` plus 1 opt-in test in `test_postgres_integration.py`), all discovered via `python -m unittest discover -s tests -v`.

## Test Isolation, Repeatability, and Dependency-Injection Seams

Tests become flaky when they depend on wall-clock time, fixed TCP ports, shared files, or external internet hosts. `tests/test_monitor.py` avoids flakiness through four deliberate **testability seams**:

- **Deterministic monotonic clock (`now_monotonic=`):** `evaluate_result()` accepts an explicit `now_monotonic` float so `StartupGraceTests` and state-transition tests can step across 15-second startup grace and 10-second outage windows instantly without `time.sleep()`.
- **Ephemeral temporary directories (`tempfile.TemporaryDirectory`):** SQLite `HistoryStore` tests and config-loading tests create isolated files inside temporary directories that are deleted automatically when the `with` block exits.
- **Injectable transport & connector seams:** `AlertManager(..., opener=opener)` accepts a fake HTTP opener to record alert payloads and simulate transient failures/retries without hitting a real webhook. Similarly, `run_migrations(..., connector=lambda _u: _FakeConn())` injects a fake database connection to verify SQL execution and `COMMIT` ordering without requiring PostgreSQL locally.
- **Loopback port `0` (`DedicatedServer(0, ...)`):** Binding port `0` lets the OS kernel assign an unused ephemeral port (`server._server.server_port`), preventing port-collision failures when tests run in parallel or back-to-back, with `try ... finally: server.stop(); history.close()` guaranteeing cleanup.

## Opt-In PostgreSQL Integration vs. Local Unit Runs

Running `python -m unittest discover -s tests -v` on a developer laptop without PostgreSQL running executes the 41 unit/loopback tests and skips `PostgresIntegrationTests` via `@unittest.skipUnless(os.getenv("SHC_RUN_POSTGRES_INTEGRATION") == "1" and os.getenv("DATABASE_URL"), ...)`. In CI (`postgres-integration` in `tests.yml`) and in Compose (`--profile postgres-integration` in `compose.yaml`), a real `postgres:16-alpine` container is started, `migrations/001_init.sql` is applied, and `tests/test_postgres_integration.py` verifies that `PostgresHistoryStore` writes and reads real `checks` and `transitions` rows.

## Coverage, Assertion Quality, and Bounded Waits

In `tests.yml`, the `unit-tests` job runs `coverage run -m unittest discover -s tests -v && coverage report -m` after `python -m compileall -q src test_support tests`. **Code coverage** measures which lines executed during tests—useful for spotting untested error branches—but high coverage alone does not prove correctness if assertions are weak.

Strong **assertion quality** checks exact contracts rather than just "no exception raised":
- `test_metrics_service_status_is_one_hot_and_updates` asserts that exactly one status label equals `1` and all other five equal `0`.
- `test_status_api_exposes_sanitized_targets_and_thresholds` asserts both that the sanitized URL is present and that `"supersecret"` does *not* appear anywhere in `json.dumps(data)`.

For asynchronous or containerized checks, `tests.yml` and `scripts/scenario_smoke.sh` use **bounded waits** (`30`–`120s` limits) and `EXIT` traps (`docker compose down -v --remove-orphans`) so failed runs print diagnostics and leave no orphaned containers.

## What the Test Suite Proves—and What It Does Not Prove

| Scope | What Is Verified | Status |
| --- | --- | --- |
| State machine, config, Basic Auth, SQLite, metrics, URL sanitization | 41 deterministic unit/loopback tests | `[IMPLEMENTED AND TESTED]` |
| Real PostgreSQL 16 schema & `PostgresHistoryStore` round-trip | `postgres-integration` CI job | `[CI-VERIFIED]` |
| Container boot, `/health`, `/api/status`, `/metrics`, `slowweb` faults | `compose-smoke` & `scenario-smoke` CI jobs | `[CI-VERIFIED]` |
| Helm chart lint & pod `/health` in Kubernetes | `helm-kind-smoke` CI job | `[CI-VERIFIED]` |
| Live AWS VPC, ALB, ECS Fargate, RDS, OIDC deployment | Not executed against live AWS | `[TERRAFORM SOURCE ONLY]` / `[NOT DEPLOYED]` |

As documented in `book/00-evidence-gaps.md`, `TESTING_SCENARIOS.md` still references an older count of 32 tests whereas the current suite contains 42 tests—a reminder that source code and CI output remain the primary authority over static prose.

## Production Incident: When Mocked Tests Pass While Real SQL Fails

Imagine a developer changes `PostgresHistoryStore.record_check()` to pass a Python `dict` directly to a parameterized SQL query without JSON serialization, or renames a column in `migrations/001_init.sql` without updating `src/health_monitor.py`.

If the repository relied *only* on unit tests with `_FakeConn`, every unit test would stay green because `_FakeConn.execute()` simply appends strings to a list without parsing SQL or checking PostgreSQL column types. Because `tests.yml` runs `postgres-integration` against a real `postgres:16-alpine` container after applying `migrations/001_init.sql`, that schema/query mismatch fails immediately in CI before reaching `main`.

---

## 1. Chapter Summary
`server-health-check` combines 41 fast, deterministic unit and loopback tests (`tests/test_monitor.py`) with 1 opt-in PostgreSQL integration test (`tests/test_postgres_integration.py`), Compose/fault-injection smoke tests (`compose-smoke`, `scenario-smoke`), and Helm/`kind` smoke tests (`helm-kind-smoke`) (`[CI-VERIFIED]`). Dependency-injection seams (`now_monotonic=`, `opener=`, `connector=`, port `0`) keep unit tests isolated and repeatable, while live AWS infrastructure remains `[TERRAFORM SOURCE ONLY]` and `[NOT DEPLOYED]`.

## 2. Key Terms
- **Testability Seam:** A parameter or interface (`now_monotonic`, `opener`, `connector`) allowing tests to swap real clocks, networks, or databases for deterministic substitutes.
- **Loopback Server:** An ephemeral HTTP/TCP server bound to `127.0.0.1:0` during a test to exercise real networking without external dependencies.
- **Opt-In Integration Test:** A test skipped by default unless explicit environment variables (`SHC_RUN_POSTGRES_INTEGRATION=1`, `DATABASE_URL`) are provided.
- **Code Coverage:** The percentage of source lines executed during a test run; necessary for visibility but not sufficient without strong assertions.

## 3. Architecture Decision
**Decision:** Keep unit tests dependency-free via standard-library `unittest` and injection seams, while isolating real PostgreSQL 16 and container smoke checks into gated CI jobs and opt-in Compose profiles.
**Why:** Developers get sub-second feedback locally without needing Docker or PostgreSQL running for every edit, while CI still proves real database, container, and Kubernetes integration on every push.

## 4. Failure Model
- **Port hardcoded instead of `0`:** Parallel or repeated test runs fail with `Address already in use`.
- **No `finally: server.stop()`:** A failing assertion leaks background `ThreadingHTTPServer` threads and hangs `unittest` exit.
- **Only mock DB tests run:** Schema drift between `migrations/001_init.sql` and `PostgresHistoryStore` goes undetected until `postgres-integration` executes real SQL.

## 5. Production Exercise
Run the full local unit-test suite with `coverage` (mirrors the `unit-tests` CI job) and observe the 41 passing tests plus the 1 expected skip when PostgreSQL env vars are unset:

```bash
python3 -m compileall -q src test_support tests && python3 -m unittest discover -s tests -v
```

## 6. Interview Explanation
> *"We structure testing in layers: 41 fast `unittest` tests in `tests/test_monitor.py` use deterministic `now_monotonic` injection, temporary directories, mock transport/connector seams, and port-`0` loopback servers to test the six-state machine, Basic Auth, metrics, and credential sanitization without flakiness. Above that, `tests/test_postgres_integration.py` runs against a real `postgres:16-alpine` service container with `migrations/001_init.sql`, and CI runs Docker Compose fault-injection (`slowweb`) and Helm/`kind` smoke tests—giving us end-to-end verification locally and in CI while keeping AWS as source-only until deployed."*

## 7. Review Questions
1. Why does `tests/test_monitor.py` pass `now_monotonic=` to `evaluate_result()` instead of calling `time.sleep()`?
2. What does `DedicatedServer(0, ...)` prevent in automated test suites?
3. Why is `PostgresIntegrationTests` guarded with `@unittest.skipUnless` instead of running unconditionally in `unittest discover`?

## 8. Next Chapter Link
Next: **Chapter 32: Operating the System in Production** (`32-operating-in-production.md`), where we walk through day-2 operations, reading dashboards and logs during incidents, rotating credentials, and managing backups and retention.

## 9. Sources and Evidence
- **Unit, loopback, & mock-seam tests:** [`tests/test_monitor.py`](https://github.com/Attrivishal/server-health-check/blob/main/tests/test_monitor.py) (41 tests) `[IMPLEMENTED AND TESTED]`
- **PostgreSQL integration test:** [`tests/test_postgres_integration.py`](https://github.com/Attrivishal/server-health-check/blob/main/tests/test_postgres_integration.py) (1 test, opt-in locally, `[CI-VERIFIED]` in `postgres-integration`)
- **CI test & coverage execution:** [`.github/workflows/tests.yml`](https://github.com/Attrivishal/server-health-check/blob/main/.github/workflows/tests.yml) (`unit-tests`, `postgres-integration`, `compose-smoke`, `scenario-smoke`, `helm-kind-smoke`) `[CI-VERIFIED]`
- **Documentation drift note:** `TESTING_SCENARIOS.md` mentions `32` tests; current suite has `42` tests (`book/00-evidence-gaps.md`).
- **AWS deployment boundary:** `[TERRAFORM SOURCE ONLY]` / `[NOT DEPLOYED]`.


---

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


---

# Chapter 33: Scaling Beyond Ten Services

Every system has an architecture envelope—the range of load over which its design stays simple, fast, and predictable. `server-health-check` was intentionally built as a single-process Python monitor (`src/health_monitor.py`) backed by SQLite locally or a small PostgreSQL pool (`min_size=1`, `max_size=4`). For 3 to 50 targets, that simplicity is a major strength: zero distributed-coordination bugs, minimal memory (`128m` limit in `compose.yaml`), and easy debugging. Beyond that envelope—at 100, 1,000, or 10,000+ targets—single-process assumptions break in predictable ways.

This chapter analyzes the exact bottlenecks in the current implementation (`[IMPLEMENTED]`), traces what fails at each scale tier, and shows how to evolve the architecture incrementally without rewriting everything—labeling all proposed additions `[FUTURE IMPROVEMENT]` and all AWS infrastructure `[TERRAFORM SOURCE ONLY]` / `[NOT DEPLOYED]`.

## Where the Current Single-Process Architecture Bottlenecks

Inspecting `run_monitor()` in [`src/health_monitor.py`](https://github.com/Attrivishal/server-health-check/blob/main/src/health_monitor.py) reveals seven structural limits:

1. **Unbounded `ThreadPoolExecutor` sizing (`max_workers=len(services)`):** `run_monitor()` spawns one OS thread per configured service (`health-check` pool). At 10 services, 10 threads are trivial; at 10,000 services, 10,000 Python threads exceed container memory limits (`128m` in `compose.yaml`) and kernel thread/FD limits (`ulimit -n`).
2. **Synchronous per-check database writes:** Inside the `for service in services:` loop, `history.record_check(...)` executes a blocking SQLite or PostgreSQL write *one target at a time* after futures resolve. At 1,000+ targets per 9-second cycle (>111 writes/sec) and `PostgresHistoryStore` `max_size=4`, database latency directly stretches the monitoring cycle past `check_interval_seconds` and triggers `MonitorStale`.
3. **In-memory `ServiceState` & split-brain on replicas:** `states = {service.name: ServiceState() ...}` lives inside process RAM. Running two identical monitor replicas (`desired_count > 1` in ECS `[TERRAFORM SOURCE ONLY]`) causes **duplicate probes, duplicate alerts, and split-brain state**—each replica tracks its own `consecutive_failures`, `ever_healthy`, and `AlertManager` cooldowns, and restarts reset startup grace.
4. **Two-thread alert dispatch (`max_workers=2`):** `alert_executor` handles webhook retries with exponential backoff. If 500 services fail simultaneously during a network partition, 2 threads queue behind slow/timing-out webhooks, delaying notifications by minutes.
5. **Prometheus metric cardinality & `/metrics` rendering:** `Metrics` tracks 6 `monitor_service_status` series plus counters, latency averages/percentiles, and freshness per service (~15+ time series per target). At 10,000 targets, a single `/metrics` scrape generates 150,000+ time series in Python string formatting, risking scrape timeouts and single-Prometheus TSDB memory exhaustion.
6. **API concurrency on `DedicatedServer`:** `/api/status` queries recent history and renders JSON/HTML on `ThreadingHTTPServer` threads competing for the same SQLite lock or 4-connection PostgreSQL pool.
7. **Single-region vantage point:** A single monitor only measures reachability from one network location, missing regional DNS or edge routing failures.

## Scale Envelope: 10 vs. 100 vs. 1,000 vs. 10,000+ Targets

| Target Count | Cycle Write Rate (at 9s) | Primary Bottleneck in Current Code | Required Evolution |
| --- | --- | --- | --- |
| **~10 targets** | ~1.1 writes/s | None (`128m` RAM, 10 threads, SQLite/PG `max_size=4` handle easily) | Current `[IMPLEMENTED]` design is optimal |
| **~100 targets** | ~11 writes/s | Sequential `history.record_check()` + `status` queries on `max_size=4` | Batch DB inserts, raise pool size, cap `max_workers` `[FUTURE IMPROVEMENT]` |
| **~1,000 targets** | ~111 writes/s | 1,000 threads + `alert_executor` (2 workers) + single-process cycle drift | `asyncio` or bounded worker pool, SQS/DLQ alert outbox, partitioned shards `[FUTURE IMPROVEMENT]` |
| **10,000+ targets** | ~1,111 writes/s | Single PostgreSQL writer, single Prometheus TSDB, single-region egress | Consistent-hash sharding, Redis/PG state, Mimir/Thanos remote write, multi-region observers `[FUTURE IMPROVEMENT]` |

## Evolving the Architecture Incrementally (`[FUTURE IMPROVEMENT]`)

You do not need to throw away `evaluate_result()`, the six-state model, or Prometheus exposition to scale. Each bottleneck can be resolved in stages:

1. **Stage 1 — Bounded Concurrency & Batched Persistence (`[FUTURE IMPROVEMENT]`):** Replace `max_workers=len(services)` with a capped pool (or `asyncio` + `aiohttp`/non-blocking sockets) and batch `record_check` rows per cycle into a single PostgreSQL `executemany` / `COPY` transaction with backpressure.
2. **Stage 2 — Durable State & Worker Partitioning (`[FUTURE IMPROVEMENT]`):** Move `ServiceState` out of process RAM into **Redis** or an indexed **PostgreSQL** state table (`SELECT ... FOR UPDATE SKIP LOCKED` or lease-based distributed locks), and shard targets across $N$ stateless worker replicas using consistent hashing or partition keys—eliminating split-brain and duplicate alerts.
3. **Stage 3 — Outbox & SQS/DLQ Alerting (`[FUTURE IMPROVEMENT]`):** Instead of `alert_executor` (`max_workers=2`) calling webhooks inline, write transition events to an **alert outbox** table or **Amazon SQS** queue with a **Dead-Letter Queue (DLQ)** and dedicated consumer workers. Slow webhooks no longer back up probe cycles.
4. **Stage 4 — Sharded Prometheus, Mimir/Thanos, & Multi-Region Observers (`[FUTURE IMPROVEMENT]`):** Federate or shard Prometheus scrapers by monitor partition and stream samples via `remote_write` to **Grafana Mimir** or **Thanos** for long-term multi-terabyte storage. Deploy observer workers across multiple AWS regions (`[FUTURE IMPROVEMENT]`) with a `region` label and cross-region consensus rules to distinguish local network blips from global outages.

## Production Incident: Running Two Replicas Without Partitioning

An operator scales the ECS service (`[TERRAFORM SOURCE ONLY]` / `[NOT DEPLOYED]`) from `desired_count = 1` to `desired_count = 2` during a traffic spike, expecting high availability.

1. **Immediate effect:** Both tasks load the identical `services.json` target list and probe every target independently every 9 seconds—doubling load on targets and PostgreSQL.
2. **Split-brain alerts:** When a target flaps once, Replica A sees 2 failures and fires `unhealthy` to the webhook, while Replica B sees 1 failure + 1 timeout on a slightly different schedule and fires a second `unhealthy` alert 5 seconds later. Meanwhile, Prometheus scraping the ALB (`:9090`) alternates between Replica A and Replica B, causing `monitor_check_cycles_total` to jump backward on every scrape!
3. **Lesson:** Stateful single-process monitors **must not** be horizontally scaled with `desired_count > 1` until target partitioning (sharding) and shared state (`[FUTURE IMPROVEMENT]`) are implemented.

---

## 1. Chapter Summary
`server-health-check` is architected for simplicity at small-to-medium scale (`10`–`50` targets): one Python process, `max_workers=len(services)` threads, in-memory `ServiceState`, `max_workers=2` alert dispatch, and synchronous `HistoryStore` writes (`[IMPLEMENTED]`). Scaling to `100`, `1,000`, and `10,000+` targets hits thread, DB-write, alert-queue, Prometheus-cardinality, and split-brain limits—requiring batched writes, `asyncio`/bounded workers, Redis/PostgreSQL shared state with distributed leases, SQS/DLQ alert outboxes, Prometheus sharding with Mimir/Thanos, and multi-region observers (`[FUTURE IMPROVEMENT]`).

## 2. Key Terms
- **Split-Brain State:** Two uncoordinated replicas maintaining conflicting `ServiceState` and firing duplicate or contradictory alerts.
- **Backpressure:** Slowing or bounding upstream work when downstream storage or webhook delivery saturates.
- **Alert Outbox / DLQ:** Persisting alert events to a durable queue (`SQS` + Dead-Letter Queue) so webhook retries are decoupled from probe loops.
- **Metric Cardinality:** Total unique time series produced by metric names × label combinations; high cardinality exhausts Prometheus memory.

## 3. Architecture Decision
**Decision:** Keep the current implementation single-process with `ServiceState` in memory and synchronous `HistoryStore` writes rather than introducing Redis, SQS, or distributed locks upfront.
**Why:** Avoids distributed-systems complexity, operational cost, and failure modes for the current synthetic/portfolio scope while keeping `evaluate_result()` pure so state can later be externalized cleanly.

## 4. Failure Model
- **Unpartitioned `desired_count > 1`:** Causes duplicate probes, duplicate webhook alerts, and sawtooth Prometheus counters across scrapes.
- **1,000+ targets with `max_workers=len(services)` and `max_size=4` DB pool:** Exhausts container RAM (`128m`) and blocks probe loops on sequential DB writes, triggering `MonitorStale`.
- **Mass outage with `alert_executor` (`max_workers=2`):** Webhook backoff delays queue up behind 2 worker threads.

## 5. Production Exercise
Calculate the write and thread budget for your own target list using the constants in `src/health_monitor.py`:

1. Pick a target count $N \in \{10, 100, 1000\}$ and `check_interval_seconds = 9`.
2. Compute active probe threads (`N`), DB writes per second (`N / 9`), and Prometheus time series (`~15 * N`).
3. Identify at what $N$ sequential `record_check()` calls on a `max_size=4` PostgreSQL pool exceed the 9-second cycle budget.

## 6. Interview Explanation
> *"Our current monitor is intentionally a single-process Python service—`ThreadPoolExecutor(max_workers=len(services))` for probes, `max_workers=2` for webhook alerts, in-memory `ServiceState`, and a `max_size=4` PostgreSQL pool. That's ideal up to ~50 targets, and we explicitly avoid running `desired_count > 1` today because unpartitioned replicas would cause split-brain state and duplicate alerts. To scale to 1,000–10,000+ targets without rewriting the core state machine, we'd evolve in stages: bounded `asyncio` workers and batched DB writes, shared Redis/PostgreSQL state with sharded target partitions, an SQS/DLQ alert outbox, and Prometheus `remote_write` into Mimir or Thanos."*

## 7. Review Questions
1. Why does scaling `server-health-check` to `desired_count = 2` without partitioning break Prometheus counters and alert deduplication?
2. Why does `PostgresHistoryStore` (`max_size=4`) become a bottleneck before CPU does as target count grows?
3. How does an SQS + DLQ alert outbox (`[FUTURE IMPROVEMENT]`) prevent slow webhooks from delaying `service_check` cycles?

## 8. Next Chapter Link
Next: **Chapter 34: Architecture Review and Trade-Offs** (`34-architecture-review-and-trade-offs.md`), where we step back to evaluate every major design choice in the repository—what worked, what we sacrificed, and what we would change for different operational constraints.

## 9. Sources and Evidence
- **Current concurrency, state, pool, & alert limits:** [`src/health_monitor.py`](https://github.com/Attrivishal/server-health-check/blob/main/src/health_monitor.py) (`run_monitor`, `PostgresHistoryStore`, `AlertManager`, `Metrics`), [`compose.yaml`](https://github.com/Attrivishal/server-health-check/blob/main/compose.yaml) (`mem_limit: 128m`) `[IMPLEMENTED]`
- **Single-service ECS definition:** [`infra/aws/ecs.tf`](https://github.com/Attrivishal/server-health-check/blob/main/infra/aws/ecs.tf) `[TERRAFORM SOURCE ONLY]` / `[NOT DEPLOYED]`
- **Proposed scaling architecture:** Bounded `asyncio`/worker pools, batched DB writes, Redis/PostgreSQL shared state, distributed leases, SQS/DLQ outboxes, Mimir/Thanos `remote_write`, multi-region observers `[FUTURE IMPROVEMENT]`.


---

# Chapter 34: Architecture Review and Trade-Offs

Every engineering design is a bundle of deliberate trade-offs. Choosing Python's standard library over FastAPI reduces supply-chain surface area at the cost of manual HTTP routing; choosing ECS Fargate over EKS reduces cluster operations at the cost of AWS-specific task definitions; choosing S3 native state locking over DynamoDB simplifies bootstrap at the cost of requiring Terraform >= 1.10. A mature **architecture review** evaluates each choice honestly—separating what is proven from what is source-only, identifying what should stay, and knowing what must change as requirements grow.

This chapter conducts a full-system review of `server-health-check`, strictly separating `[IMPLEMENTED]`, `[IMPLEMENTED AND TESTED]`, `[CI-VERIFIED]`, `[TERRAFORM SOURCE ONLY]` / `[NOT DEPLOYED]`, and `[FUTURE IMPROVEMENT]` components.

## Verification Ledger Across the Whole System

| Subsystem | Status | Key Evidence |
| --- | --- | --- |
| Python runtime, six-state machine, SQLite, Basic Auth, URL sanitization, `src.migrate` | `[IMPLEMENTED AND TESTED]` | `src/health_monitor.py`, `src/migrate.py`, 41 tests in `tests/test_monitor.py` |
| PostgreSQL 16 integration, Compose smoke, `slowweb` fault injection, Helm/`kind` smoke, Ruff, Trivy, TFLint, Checkov, CodeQL | `[CI-VERIFIED]` | `.github/workflows/tests.yml` (run `53267281225`), `codeql.yml` (run `53267281188`) |
| Grafana dashboards, Prometheus alert/SLO rules, Statuspage UI (`src/status_ui.py`) | `[IMPLEMENTED]` | `observability/`, `src/status_ui.py` (`promtool test rules` & visual Grafana UI `[REQUIRES VERIFICATION]`) |
| VPC, ALB, ECS Fargate, RDS PostgreSQL, ECR, Secrets Manager, S3/KMS bootstrap, GitHub OIDC deploy | `[TERRAFORM SOURCE ONLY]` / `[NOT DEPLOYED]` | `infra/bootstrap/`, `infra/aws/`, `.github/workflows/deploy-aws-oidc.yml` |
| GitHub repo rulesets / native secret scanning | `[REQUIRES VERIFICATION]` | Configured in GitHub platform settings, not local files |
| `asyncio` workers, Redis/PG shared state, SQS/DLQ outbox, OIDC/SSO UI auth, Alertmanager, SBOM export | `[FUTURE IMPROVEMENT]` | Documented in `docs/threat-model.md` and Chapter 33 |

## Component-by-Component Trade-Off Evaluation

### 1. Application Core (Python 3.12, Threads, HTTP/TCP Probing, Six-State Machine)
- **Choice & Alternative:** Standard-library Python (`urllib.request`, `socket.create_connection`, `ThreadingHTTPServer`, `ThreadPoolExecutor`) instead of FastAPI/Requests or Go/Rust.
- **Trade-Off:** Zero web-framework CVEs and readable code, at the cost of `max_workers=len(services)` thread scaling limits (`>100`–`1,000` targets) and no protocol-specific Redis/SQL probes (TCP checks prove port reachability, not query health).
- **Verdict:** **Keep** `evaluate_result()` and standard-library probes for small/medium scale; **replace** `ThreadPoolExecutor(max_workers=len(services))` with bounded `asyncio` workers at large scale (`[FUTURE IMPROVEMENT]`).

### 2. Persistence & Migrations (SQLite, PostgreSQL, `psycopg_pool`, `src/migrate.py`)
- **Choice & Alternative:** Local SQLite (`HistoryStore`) for zero-dependency single-node runs; fail-fast PostgreSQL (`PostgresHistoryStore` with `psycopg_pool` `min_size=1`, `max_size=4`, `timeout=5.0`) and standalone `src/migrate.py` (`001_init.sql`) instead of silent SQLite fallback or ORMs/Alembic.
- **Trade-Off:** Eliminates silent data loss in cloud containers and avoids ORM overhead, at the cost of synchronous per-check writes and forward-only SQL migrations.
- **Verdict:** **Keep** fail-fast startup and separate migration execution; **add** batched `executemany`/`COPY` writes at 100+ targets (`[FUTURE IMPROVEMENT]`).

### 3. Alerting, Metrics, & UI (Webhooks, Prometheus, Grafana, Statuspage)
- **Choice & Alternative:** Best-effort webhook `AlertManager` (`max_workers=2`), Prometheus pull `/metrics` with one-hot `monitor_service_status`, provisioned Grafana, and a zero-dependency HTML/JS `src/status_ui.py` behind optional HTTP Basic Auth instead of Alertmanager + React SPA + OIDC.
- **Trade-Off:** Fast, self-contained, and low-footprint (`128m` RAM), at the cost of best-effort webhooks (no DLQ), no multi-tenant SSO/OIDC on the UI (`docs/threat-model.md`), and single-Prometheus TSDB limits.
- **Verdict:** **Keep** one-hot Prometheus metrics and `/api/status` sanitization; **add** Alertmanager or SQS/DLQ outbox and OIDC/SSO before public multi-team exposure (`[FUTURE IMPROVEMENT]`).

### 4. Packaging & Orchestration (Docker, Compose, Helm/Kubernetes, ECS/Fargate, RDS, Terraform, OIDC, CI/CD)
- **Choice & Alternative:** Hardened non-root `python:3.12-slim` container (`10001:10001`, read-only rootfs in Helm/ECS), Docker Compose (`compose.yaml`, `compose.public.yaml`) for local runs, Helm chart (`kind`-tested) for Kubernetes portability, and ECS Fargate + RDS + S3 native locking + GitHub OIDC (`[TERRAFORM SOURCE ONLY]` / `[NOT DEPLOYED]`) instead of EKS or DynamoDB lock tables + static IAM keys.
- **Trade-Off:** ECS Fargate avoids EKS control-plane cost and maintenance, and OIDC eliminates static AWS keys; however, Compose/Helm/ECS drift must be kept aligned, and the AWS stack incurs real NAT/RDS/ALB cost once deployed.
- **Verdict:** **Keep** non-root immutable `sha-*` containers, OIDC, and the 12-job CI/DevSecOps pipeline; **move** to EKS or partitioned ECS workers only when target volume or multi-service orchestration justifies the operational overhead (`[FUTURE IMPROVEMENT]`).

## Production Review: Evaluating Readiness Before Going Live on AWS

Before flipping `infra/bootstrap/` and `infra/aws/` from `[TERRAFORM SOURCE ONLY]` to live production, an architecture review board checks four non-negotiable gates from `docs/threat-model.md`:

1. **Identity & Exposure:** Replace Basic Auth on `/` and `/metrics` with Cognito/OIDC or private VPC-only access (`[FUTURE IMPROVEMENT]`), and confirm ACM TLS certificates for the ALB (`[TERRAFORM SOURCE ONLY]`).
2. **State & Migration:** Bootstrap S3/KMS remote state (`infra/bootstrap/`), run `src.migrate` before starting ECS tasks, and enable automated RDS backups (`[TERRAFORM SOURCE ONLY]`).
3. **Alert Redundancy:** Add Alertmanager or a secondary notification channel so `AlertDeliveryFailed` never leaves `MonitorStale` or `ServiceUnhealthy` unseen (`[FUTURE IMPROVEMENT]`).
4. **Scale Guardrail:** Keep `desired_count = 1` until target partitioning and shared state exist (`[FUTURE IMPROVEMENT]`).

---

## 1. Chapter Summary
`server-health-check` achieves high reliability and security clarity for its intended small-to-medium scope by favoring standard-library Python, fail-fast PostgreSQL, non-root containers, one-hot Prometheus metrics, and a 12-job CI/DevSecOps pipeline (`[IMPLEMENTED AND TESTED]` / `[CI-VERIFIED]`). Its AWS ECS/RDS/ALB/OIDC architecture is cleanly structured in Terraform (`[TERRAFORM SOURCE ONLY]` / `[NOT DEPLOYED]`), while large-scale concurrency, shared state, SQS/DLQ outboxes, and SSO authentication are intentionally deferred (`[FUTURE IMPROVEMENT]`).

## 2. Key Terms
- **Architecture Envelope:** The load and operational range over which a design remains simple, fast, and safe before bottlenecks require structural changes.
- **Fail-Fast Startup:** Refusing to boot with degraded/ephemeral fallbacks (`PostgresHistoryStore` without silent SQLite fallback) so misconfigurations surface immediately.
- **Evidence Ledger:** An explicit mapping from every architectural claim to its verification status (`[IMPLEMENTED]`, `[CI-VERIFIED]`, `[TERRAFORM SOURCE ONLY]`, `[FUTURE IMPROVEMENT]`).

## 3. Architecture Decision
**Decision:** Optimize for operational simplicity, zero-framework supply-chain hygiene, and strict CI/DevSecOps verification today rather than premature distributed systems (Kafka/SQS/Redis/EKS).
**Why:** Keeps the system understandable, testable in seconds, and runnable in `128m` RAM while preserving clean boundaries (`evaluate_result()`, `HistoryStore` interface, containerized `src.migrate`) for future scale.

## 4. Failure Model
- **Unverified assumptions treated as live:** Mistaking `[TERRAFORM SOURCE ONLY]` AWS files for deployed, load-tested production infrastructure.
- **Premature horizontal scaling:** Raising ECS `desired_count > 1` before externalizing `ServiceState` causes split-brain alerts.
- **Exposed Basic Auth UI on public internet:** Using Basic Auth without HTTPS/OIDC exposes credentials and lacks enterprise SSO (`docs/threat-model.md`).

## 5. Production Exercise
Audit your own readiness checklist against `docs/threat-model.md` and `book/00-verification-status.md`:

1. List three subsystems that are `[CI-VERIFIED]` today.
2. List three AWS components that remain `[TERRAFORM SOURCE ONLY]` / `[NOT DEPLOYED]`.
3. Name the first two `[FUTURE IMPROVEMENT]` changes required before scaling past 100 targets or exposing `/` publicly.

## 6. Interview Explanation
> *"If you review `server-health-check` end to end, every choice trades premature complexity for clarity and verifiable safety. We chose standard-library Python over FastAPI to minimize CVEs, fail-fast PostgreSQL over silent SQLite fallback, non-root `10001:10001` containers, and ECS Fargate with keyless GitHub OIDC over EKS or static IAM keys. We're equally clear about the limits: 41 unit tests plus Compose, `slowweb`, Postgres 16, and `kind` smoke tests are CI-verified, whereas the AWS Terraform layer is source-only and not deployed, and scaling past ~100 targets or multi-replica HA requires bounded `asyncio` workers, shared state, and an alert outbox."*

## 7. Review Questions
1. Why is `server-health-check`'s choice of Python standard library over FastAPI a deliberate security/maintenance trade-off rather than just a stylistic preference?
2. Which parts of the project are `[CI-VERIFIED]` today, and which remain `[TERRAFORM SOURCE ONLY]` / `[NOT DEPLOYED]`?
3. What three architectural changes should remain intact versus change when scaling from 10 targets to 1,000+ targets?

## 8. Next Chapter Link
Next: **Chapter 35: Capstone: Building and Presenting the Project** (`35-capstone-building-and-presenting.md`), where we synthesize the entire system into a repeatable build-verify-present playbook and senior-level technical narrative.

## 9. Sources and Evidence
- **Application, UI, & migrations:** [`src/health_monitor.py`](https://github.com/Attrivishal/server-health-check/blob/main/src/health_monitor.py), [`src/status_ui.py`](https://github.com/Attrivishal/server-health-check/blob/main/src/status_ui.py), [`src/migrate.py`](https://github.com/Attrivishal/server-health-check/blob/main/src/migrate.py) `[IMPLEMENTED AND TESTED]`
- **Observability & threat model:** [`observability/`](https://github.com/Attrivishal/server-health-check/tree/main/observability), [`docs/threat-model.md`](https://github.com/Attrivishal/server-health-check/blob/main/docs/threat-model.md) `[IMPLEMENTED]` / `[DOCUMENTED]`
- **CI/CD & DevSecOps verification:** [`.github/workflows/tests.yml`](https://github.com/Attrivishal/server-health-check/blob/main/.github/workflows/tests.yml), [`.github/workflows/codeql.yml`](https://github.com/Attrivishal/server-health-check/blob/main/.github/workflows/codeql.yml) `[CI-VERIFIED]`
- **AWS IaC & OIDC deploy:** [`infra/bootstrap/`](https://github.com/Attrivishal/server-health-check/tree/main/infra/bootstrap), [`infra/aws/`](https://github.com/Attrivishal/server-health-check/tree/main/infra/aws), [`.github/workflows/deploy-aws-oidc.yml`](https://github.com/Attrivishal/server-health-check/blob/main/.github/workflows/deploy-aws-oidc.yml) `[TERRAFORM SOURCE ONLY]` / `[NOT DEPLOYED]`
- **Future roadmap items:** Bounded `asyncio` workers, shared Redis/PG state, SQS/DLQ outbox, OIDC/SSO, Alertmanager, SBOM export `[FUTURE IMPROVEMENT]`.


---

# Chapter 35: Capstone: Building and Presenting the Project

Building a reliable system is only half the job of an engineer; the other half is proving it works, documenting its boundaries honestly, and explaining its design clearly to peers, reviewers, and hiring panels. Throughout this book, we traced `server-health-check` from operational first principles to a six-state synthetic monitor, dual SQLite/PostgreSQL persistence, Prometheus/Grafana observability, containerized Compose and Helm/`kind` deployments, and source-only AWS Terraform/OIDC automation.

This capstone chapter brings everything together into an end-to-end **build, verify, document, and present** playbook—showing how to run every verification layer yourself, communicate what is proven versus what is `[TERRAFORM SOURCE ONLY]` / `[NOT DEPLOYED]`, and present the project with senior-level technical rigor.

## End-to-End Local Build & Verification Playbook

A reviewer cloning `Attrivishal/server-health-check` (`main`) can verify the entire local stack in six reproducible stages:

1. **Static lint & 41-test Python unit suite (`[IMPLEMENTED AND TESTED]`):**
   ```bash
   python3 -m compileall -q src test_support tests
   python3 -m unittest discover -s tests -v
   ruff check --no-cache --config pyproject.toml src tests
   ```
   Confirm 41 passing tests in `tests/test_monitor.py` and 1 expected skip (`PostgresIntegrationTests`) when `DATABASE_URL` is unset.
2. **Docker Compose stack & observability (`[IMPLEMENTED]` / `[CI-VERIFIED]`):**
   ```bash
   docker compose --profile observability up -d --build
   ```
   Verify `GET http://127.0.0.1:8088/health` (`{"status": "ok"}`), the operator console at `http://127.0.0.1:8088/`, Prometheus at `http://127.0.0.1:9091/`, and Grafana at `http://127.0.0.1:3000/`. Use `docker compose -f compose.yaml -f compose.public.yaml --profile observability up -d --build` to probe polite public endpoints locally.
3. **Fault-injection scenario (`[IMPLEMENTED AND TESTED]` / `[CI-VERIFIED]`):**
   ```bash
   bash scripts/scenario_smoke.sh
   ```
   Observe `slowweb` (`test_support/delayed_server.py`) transition deterministically through `ready -> unhealthy -> recovered -> unhealthy` with bounded waits and automatic cleanup.
4. **Real PostgreSQL 16 integration (`[CI-VERIFIED]`):**
   ```bash
   docker compose --profile postgres-integration up --build --abort-on-container-exit --exit-code-from postgres-integration-test
   ```
   Verify `migrations/001_init.sql` applies cleanly and `tests/test_postgres_integration.py` passes against `postgres:16-alpine`.
5. **Helm & Kubernetes `kind` verification (`[CI-VERIFIED]`):**
   Run `helm lint deploy/helm/server-health-check` (and in CI or a local `kind` cluster, install with `helm install shc ...` and curl `/health`).
6. **Terraform & CI/CD verification (`[CI-VERIFIED]` static; AWS `[TERRAFORM SOURCE ONLY]` / `[NOT DEPLOYED]`):**
   Run `terraform fmt -check`, `terraform init -backend=false`, `terraform validate`, `tflint`, `trivy config infra/aws`, and `checkov -d infra/aws -d infra/bootstrap --framework terraform --compact --soft-fail`. Confirm GitHub Actions runs (`53267281225` for `CI and DevSecOps` and `53267281188` for `CodeQL SAST`) are green on `main`.

## Honest AWS Scope & Portfolio Presentation Outline

Never claim unverified cloud deployments in a resume or interview. Present the project using a crisp **4-part narrative**:

1. **The Problem (30 seconds):** Naive health checks page on single-packet blips, hide slow-but-200 degradations, and spam alerts during container startup.
2. **The Core Engineering (90 seconds):** A zero-framework Python 3.12 monitor (`urllib.request`, `socket.create_connection`, `ThreadPoolExecutor`) with a six-state lifecycle (`starting`, `ready`, `degraded`, `suspect`, `unhealthy`, `recovered`), startup grace that never re-arms after recovery, URL credential sanitization, fail-fast PostgreSQL (`psycopg_pool`), and forward-only `src.migrate`.
3. **Observability & DevSecOps (60 seconds):** One-hot Prometheus metrics (`monitor_service_status`, latency percentiles, `monitor_probe_freshness_seconds`), SLO burn-rate/alert rules, Grafana + custom Statuspage, and a 12-job CI/DevSecOps pipeline (unit/coverage, Ruff, `slowweb` fault injection, PostgreSQL 16, Helm/`kind`, Trivy SARIF, TFLint, Checkov, CodeQL).
4. **Cloud Readiness & Boundaries (30 seconds):** Explicitly state that `infra/bootstrap/`, `infra/aws/`, and `deploy-aws-oidc.yml` (VPC, ALB TLS 1.3, private ECS Fargate + RDS, S3 native locking, keyless GitHub OIDC) are **`[TERRAFORM SOURCE ONLY]` and `[NOT DEPLOYED]`** due to portfolio cost bounds—and outline the Stage 1–4 scaling path (`[FUTURE IMPROVEMENT]`) from Chapter 33.

## Production Incident Narrative: Explaining an End-to-End Outage in an Interview

When an interviewer asks *"Walk me through how your system handles a real failure,"* tell this concise story grounded in `scenario_smoke.sh`:

> *"Suppose a newly deployed web service takes 15 seconds to warm up its cache. During those 15 seconds, it returns `503`. Because `startup_grace_seconds` is 15, our monitor holds it in `starting` and suppresses false `unhealthy` pages. Once it passes warm-up and returns `200`, `ever_healthy` flips to `True` and `ready` is logged. Ten minutes later, if the service crashes and returns `503` twice consecutively, startup grace is never re-armed—it transitions `suspect -> unhealthy`, increments failure counters, fires the webhook with cooldown deduplication, updates the Statuspage active incident banner, and triggers Prometheus `ServiceUnhealthy`."*

## Portfolio Review Checklist

Before sharing your repository or presenting it in an interview, verify every box:

- [ ] `python3 -m unittest discover -s tests -v` passes all 41 unit/loopback tests cleanly.
- [ ] `ruff check --no-cache --config pyproject.toml src tests` reports zero errors.
- [ ] `bash scripts/scenario_smoke.sh` completes `ready -> unhealthy -> recovered -> unhealthy` cleanly.
- [ ] `.github/workflows/tests.yml` and `codeql.yml` are green on `main`.
- [ ] `SECURITY.md`, `docs/threat-model.md`, and `README.md` match current code and clearly mark AWS as `[TERRAFORM SOURCE ONLY]` / `[NOT DEPLOYED]`.

---

## 1. Chapter Summary
This capstone integrates every layer of `server-health-check` into a repeatable build, verification, and presentation workflow. By running the 41-test Python suite, Compose observability stack, `slowweb` fault injection, PostgreSQL 16 integration, Helm/`kind` smoke checks, and Terraform/DevSecOps scans (`[IMPLEMENTED AND TESTED]` / `[CI-VERIFIED]`)—while honestly labeling AWS ECS/RDS/OIDC as `[TERRAFORM SOURCE ONLY]` / `[NOT DEPLOYED]` and scale extensions as `[FUTURE IMPROVEMENT]`—you demonstrate senior engineering discipline and evidence-based credibility.

## 2. Key Terms
- **Evidence-Based Presentation:** Distinguishing what is locally tested, CI-verified, source-only IaC, and future roadmap without exaggerating live cloud claims.
- **Fault-Injection Proof:** Demonstrating state-machine correctness (`ready -> unhealthy -> recovered -> unhealthy`) against live containers.
- **Verification Ledger:** A structured checklist proving every component's current test and security status.

## 3. Architecture Decision
**Decision:** Build a complete, locally runnable and CI-verified monitoring platform with source-only AWS Terraform/OIDC automation rather than leaving an expensive, always-on AWS stack running for a portfolio project.
**Why:** Proves production-grade engineering (containers, Helm, Terraform, OIDC, DevSecOps, fault injection) at zero ongoing cloud cost while keeping live deployment one `bootstrap` + `apply` away.

## 4. Failure Model
- **Overclaiming live AWS:** Claiming production traffic or live RDS/ECS uptime when `infra/aws/` is `[NOT DEPLOYED]` undermines credibility in technical interviews.
- **Unreproducible demos:** Relying on external third-party URLs during a live demo risks network flakiness; `compose.yaml` + `slowweb` guarantees a deterministic local demo.
- **Stale docs:** Allowing `README.md` or test counts to drift from `tests/` and `.github/workflows/tests.yml` confuses reviewers.

## 5. Production Exercise
Execute the complete capstone verification sequence from a clean shell (Docker required for steps 2–3):

```bash
python3 -m unittest discover -s tests -v && \
ruff check --no-cache --config pyproject.toml src tests && \
bash scripts/scenario_smoke.sh
```

Prepare a 3-minute walkthrough of the architecture using the 4-part presentation outline above.

## 6. Interview Explanation
> *"I built `server-health-check` as a noise-resistant synthetic monitoring and SLO platform using Python 3.12's standard library, dual SQLite/PostgreSQL persistence, Prometheus/Grafana observability, and a custom operator statuspage. Every core claim is backed by 41 unit tests, a `slowweb` Docker Compose fault-injection suite proving `ready -> unhealthy -> recovered -> unhealthy`, a real PostgreSQL 16 integration test, Helm/`kind` smoke tests, and a 12-job CI/DevSecOps pipeline with Ruff, Trivy, TFLint, Checkov, and CodeQL. The AWS ECS Fargate, RDS, ALB, and keyless GitHub OIDC deployment stack is written in Terraform and ready to bootstrap, though intentionally left undeployed to avoid ongoing cloud costs."*

## 7. Review Questions
1. How do you explain the difference between `[CI-VERIFIED]` and `[TERRAFORM SOURCE ONLY]` / `[NOT DEPLOYED]` in a technical interview?
2. Which single command proves the six-state lifecycle (`ready -> unhealthy -> recovered -> unhealthy`) against real containers?
3. What are the first two improvements you would make if asked to scale this system from 10 targets to 5,000 targets?

## 8. Next Chapter Link
You have completed all 35 chapters of **Server Health Check: From First Principles to Production**. Return to [`book/00-table-of-contents.md`](../00-table-of-contents.md) or [`book/00-verification-status.md`](../00-verification-status.md) to review any subsystem or evidence mapping.

## 9. Sources and Evidence
- **Core application, UI, & migrations:** [`src/health_monitor.py`](https://github.com/Attrivishal/server-health-check/blob/main/src/health_monitor.py), [`src/status_ui.py`](https://github.com/Attrivishal/server-health-check/blob/main/src/status_ui.py), [`src/migrate.py`](https://github.com/Attrivishal/server-health-check/blob/main/src/migrate.py), [`migrations/001_init.sql`](https://github.com/Attrivishal/server-health-check/blob/main/migrations/001_init.sql) `[IMPLEMENTED AND TESTED]`
- **Tests & fault injection:** [`tests/test_monitor.py`](https://github.com/Attrivishal/server-health-check/blob/main/tests/test_monitor.py), [`tests/test_postgres_integration.py`](https://github.com/Attrivishal/server-health-check/blob/main/tests/test_postgres_integration.py), [`scripts/scenario_smoke.sh`](https://github.com/Attrivishal/server-health-check/blob/main/scripts/scenario_smoke.sh), [`test_support/delayed_server.py`](https://github.com/Attrivishal/server-health-check/blob/main/test_support/delayed_server.py) `[IMPLEMENTED AND TESTED]` / `[CI-VERIFIED]`
- **Containers, Helm, observability, & CI/CD:** [`Dockerfile`](https://github.com/Attrivishal/server-health-check/blob/main/Dockerfile), [`compose.yaml`](https://github.com/Attrivishal/server-health-check/blob/main/compose.yaml), [`compose.public.yaml`](https://github.com/Attrivishal/server-health-check/blob/main/compose.public.yaml), [`deploy/helm/server-health-check/`](https://github.com/Attrivishal/server-health-check/tree/main/deploy/helm/server-health-check), [`observability/`](https://github.com/Attrivishal/server-health-check/tree/main/observability), [`.github/workflows/tests.yml`](https://github.com/Attrivishal/server-health-check/blob/main/.github/workflows/tests.yml), [`.github/workflows/codeql.yml`](https://github.com/Attrivishal/server-health-check/blob/main/.github/workflows/codeql.yml) `[CI-VERIFIED]`
- **AWS IaC & OIDC deploy:** [`infra/bootstrap/`](https://github.com/Attrivishal/server-health-check/tree/main/infra/bootstrap), [`infra/aws/`](https://github.com/Attrivishal/server-health-check/tree/main/infra/aws), [`.github/workflows/deploy-aws-oidc.yml`](https://github.com/Attrivishal/server-health-check/blob/main/.github/workflows/deploy-aws-oidc.yml) `[TERRAFORM SOURCE ONLY]` / `[NOT DEPLOYED]`
- **Security & book index:** [`SECURITY.md`](https://github.com/Attrivishal/server-health-check/blob/main/SECURITY.md), [`docs/threat-model.md`](https://github.com/Attrivishal/server-health-check/blob/main/docs/threat-model.md), [`book/00-table-of-contents.md`](../00-table-of-contents.md).


---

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


---

# Appendix A: Verification Status

This appendix consolidates the Phase 1 verification registry ([`book/00-verification-status.md`](../00-verification-status.md)) and evidence-gap ledger ([`book/00-evidence-gaps.md`](../00-evidence-gaps.md)) for the compiled manuscript.

## 1. Verified and CI-Verified Capabilities (`[IMPLEMENTED AND TESTED]` / `[CI-VERIFIED]`)

- **Python compilation and 41 unit/loopback tests:** `python3 -m compileall -q src test_support tests` and `tests/test_monitor.py` (`load_configuration`, `check_service`, `evaluate_result`, `AlertManager`, `dispatch_alert`, `HistoryStore`, `PostgresHistoryStore` mock seams, `DedicatedServer`, `ShutdownController`, and `resolve_database_url`).
- **CI and DevSecOps (`main` commit `6dc11c5`, run `53267281225`):** Twelve active jobs passed: `unit-tests` (41 unit/loopback tests executed, 1 opt-in PostgreSQL test skipped, with `coverage report -m`), `ruff-lint` (`ruff==0.17.8`), `compose-config`, `compose-smoke`, `scenario-smoke` (`scripts/scenario_smoke.sh`: `ready -> unhealthy -> recovered -> unhealthy`), `postgres-integration` (real `postgres:16-alpine` + `migrations/001_init.sql` + `tests/test_postgres_integration.py`), `helm-kind-smoke` (`helm lint` + `kind` cluster `/health`), `trivy-container-scan` (SARIF + `HIGH,CRITICAL`), `trivy-terraform-scan` (SARIF + `HIGH,CRITICAL`), `terraform-validation` (`fmt -check`, `init -backend=false`, `validate`), `tflint`, and `checkov-policy-scan` (`--soft-fail`).
- **CodeQL SAST (`main` commit `6dc11c5`, run `53267281188`):** Passed across `actions` and `python`.

## 2. Implemented Capabilities (`[IMPLEMENTED]`)

- Concurrent HTTP/TCP probing, six-state lifecycle, one-time startup grace, `JsonlLogger`, Prometheus `/metrics` exposition, single-page Statuspage UI (`src/status_ui.py`), SQLite/PostgreSQL dual persistence, idempotent `src/migrate.py`, SLO recording/burn-rate rules (`observability/prometheus/slo_rules.yml`), Grafana provisioning, Helm chart, modular AWS Terraform, and archived legacy Bash scripts (`legacy/`).

## 3. Source-Only and Undeployed Infrastructure (`[TERRAFORM SOURCE ONLY]` / `[NOT DEPLOYED]`)

- `infra/bootstrap/`: KMS-encrypted S3 state bucket, GitHub OIDC provider, `github-plan` and `github-deploy` IAM roles.
- `infra/aws/`: 2-AZ VPC, ALB (TLS 1.3 + HTTP redirect), private ECS Fargate with deployment circuit breaker and one-off migration task, private encrypted RDS PostgreSQL 16 (`manage_master_user_password`, `rds.force_ssl`), VPC endpoints, ECR immutable tags, optional CloudWatch alarms, SNS, and AWS Budgets.
- `.github/workflows/deploy-aws-oidc.yml`: Manual `workflow_dispatch` OIDC deployment workflow (never executed against live AWS).
- `terraform-plan` CI job in `.github/workflows/tests.yml`: Gated on `pull_request` plus `AWS_PLAN_ROLE_ARN` and `TF_STATE_BUCKET` (`[NOT EXECUTED]`).

## 4. Remaining Verification Gaps (`[REQUIRES VERIFICATION]` / `[AMBIGUOUS]`)

1. **Observability rules and Grafana UI:** `observability/prometheus/alerts.yml` and `observability/prometheus/slo_rules.yml` have not been tested via `promtool test rules`, and Grafana dashboard panels have not been visually verified in a browser (`[REQUIRES VERIFICATION]`).
2. **GitHub platform settings:** Branch protection rulesets and GitHub native Secret Scanning / Push Protection reside in GitHub repository settings rather than repository files (`[REQUIRES VERIFICATION]`).
3. **Live AWS deployment and disaster recovery:** Live `terraform apply`, ALB `/health` checks, RDS snapshot restores, and actual AWS cost invoices remain `[NOT DEPLOYED]`.
4. **Documentation drift (`[AMBIGUOUS]`):**
   - `TESTING_SCENARIOS.md` (L68–L79) references `32` tests; the suite now contains `42` total tests (`41` unit/loopback + `1` opt-in PostgreSQL).
   - `APPLY_TO_REPOSITORY.md` references root `checkup.sh` and `install.sh`, which are now archived in `legacy/`.
   - `src/status_api.py` does not exist; `/api/status` is implemented inside `DedicatedServer` in `src/health_monitor.py`.
   - `monitor_service_failures_total` does not exist; the implemented metric is `monitor_consecutive_failures`.

## 5. Future Proposals (`[FUTURE IMPROVEMENT]`)

- Bounded `asyncio` or capped worker pools and batched DB writes for 100–10,000+ targets.
- Redis or PostgreSQL shared `ServiceState` with target partitioning and distributed leases.
- Durable SQS + Dead-Letter Queue alert outbox and Alertmanager routing.
- Enterprise OIDC/SSO (Cognito/Okta/IAP) replacing HTTP Basic Auth.
- Multi-region synthetic probing, automated local log rotation, and standalone SBOM artifact export.


---

# Appendix B: Sources and Evidence

This appendix compiles the Phase 1 repository evidence map ([`book/00-evidence-map.md`](../00-evidence-map.md)) and file index ([`book/00-file-index.md`](../00-file-index.md)), mapping every major claim in this book to its primary repository files.

## 1. Core Application, UI, and Migrations

| Component | Primary Repository Files | Verification Status |
| --- | --- | --- |
| Monitor daemon, probes, 6-state machine, pooling, metrics, alerts, shutdown | [`src/health_monitor.py`](../../src/health_monitor.py) | `[IMPLEMENTED AND TESTED]` / `[CI-VERIFIED]` |
| Statuspage operator console | [`src/status_ui.py`](../../src/status_ui.py), [`docs/images/status-dashboard.png`](../../docs/images/status-dashboard.png) | `[IMPLEMENTED AND TESTED]` |
| PostgreSQL migration runner and DDL | [`src/migrate.py`](../../src/migrate.py), [`migrations/001_init.sql`](../../migrations/001_init.sql) | `[IMPLEMENTED AND TESTED]` / `[CI-VERIFIED]` |
| Runtime configuration and dependencies | [`config/services.json`](../../config/services.json), [`config/thresholds.json`](../../config/thresholds.json), [`config/services.public.json`](../../config/services.public.json), [`config/thresholds.public.json`](../../config/thresholds.public.json), [`requirements.txt`](../../requirements.txt), [`pyproject.toml`](../../pyproject.toml) | `[IMPLEMENTED]` |

## 2. Tests and Fault-Injection Harness

| Component | Primary Repository Files | Verification Status |
| --- | --- | --- |
| 41 unit, loopback, API, migration, and shutdown tests | [`tests/test_monitor.py`](../../tests/test_monitor.py) | `[IMPLEMENTED AND TESTED]` / `[CI-VERIFIED]` |
| Opt-in PostgreSQL 16 integration test | [`tests/test_postgres_integration.py`](../../tests/test_postgres_integration.py) | `[CI-VERIFIED]` |
| Fault-injection target and Compose scenario | [`test_support/delayed_server.py`](../../test_support/delayed_server.py), [`scripts/scenario_smoke.sh`](../../scripts/scenario_smoke.sh) | `[IMPLEMENTED AND TESTED]` / `[CI-VERIFIED]` |

## 3. Containers, Kubernetes, and Observability

| Component | Primary Repository Files | Verification Status |
| --- | --- | --- |
| Hardened non-root Docker image and Compose stacks | [`Dockerfile`](../../Dockerfile), [`compose.yaml`](../../compose.yaml), [`compose.public.yaml`](../../compose.public.yaml) | `[CI-VERIFIED]` |
| Kubernetes Helm chart and `kind` smoke test | [`deploy/helm/server-health-check/Chart.yaml`](../../deploy/helm/server-health-check/Chart.yaml), [`values.yaml`](../../deploy/helm/server-health-check/values.yaml), [`templates/`](../../deploy/helm/server-health-check/templates) | `[CI-VERIFIED]` |
| Prometheus, alert/SLO rules, and Grafana provisioning | [`observability/prometheus/prometheus.yml`](../../observability/prometheus/prometheus.yml), [`alerts.yml`](../../observability/prometheus/alerts.yml), [`slo_rules.yml`](../../observability/prometheus/slo_rules.yml), [`observability/grafana/`](../../observability/grafana) | `[IMPLEMENTED]` (`compose` config `[CI-VERIFIED]`; `promtool` & Grafana UI `[REQUIRES VERIFICATION]`) |

## 4. CI/CD, Security, and AWS Infrastructure

| Component | Primary Repository Files | Verification Status |
| --- | --- | --- |
| CI and DevSecOps pipeline (12 active jobs + 1 gated) | [`.github/workflows/tests.yml`](../../.github/workflows/tests.yml) | `[CI-VERIFIED]` (`53267281225`) |
| CodeQL SAST and Dependabot | [`.github/workflows/codeql.yml`](../../.github/workflows/codeql.yml), [`.github/dependabot.yml`](../../.github/dependabot.yml) | `[CI-VERIFIED]` (`53267281188`) |
| Security policy and threat model | [`SECURITY.md`](../../SECURITY.md), [`docs/threat-model.md`](../../docs/threat-model.md) | `[DOCUMENTED]` |
| AWS bootstrap and application Terraform | [`infra/bootstrap/`](../../infra/bootstrap), [`infra/aws/`](../../infra/aws) | `[TERRAFORM SOURCE ONLY]` / `[NOT DEPLOYED]` |
| Keyless AWS OIDC deployment workflow | [`.github/workflows/deploy-aws-oidc.yml`](../../.github/workflows/deploy-aws-oidc.yml) | `[TERRAFORM SOURCE ONLY]` / `[NOT DEPLOYED]` |
| Legacy Bash scripts and secondary summaries | [`legacy/`](../../legacy), [`README.md`](../../README.md), [`TESTING_SCENARIOS.md`](../../TESTING_SCENARIOS.md), [`APPLY_TO_REPOSITORY.md`](../../APPLY_TO_REPOSITORY.md) | `[IMPLEMENTED]` / `[DOCUMENTED]` (secondary) |
