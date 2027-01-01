# Server Health Check

**Noise-resistant synthetic health & SLO monitoring platform** built with Python, Docker Compose, Prometheus, Grafana, PostgreSQL/SQLite, GitHub Actions, and hardened AWS ECS/RDS/ALB Terraform source.

> **Status at a glance:** Local runtime, unit tests (`40/40` unit tests passing; `1` PostgreSQL integration test skipped unless configured), Ruff (`0.17.8`), bounded fault-injection smoke tests, and Terraform + TFLint + Trivy (`0` HIGH/CRITICAL) validation are verified locally. GitHub Actions run [53170748722](https://github.com/Attrivishal/server-health-check/actions/runs/53170748722) passed all 12 active jobs on `main` (`unit-tests`, `ruff-lint`, `compose-config`, `compose-smoke`, `scenario-smoke`, `postgres-integration`, `helm-kind-smoke`, `trivy-container-scan`, `trivy-terraform-scan`, `tflint`, `terraform-validation`, `checkov-policy-scan`). AWS infrastructure under `infra/aws/` and `infra/bootstrap/` is hardened Terraform source only — **no live AWS deployment is claimed**.

---

## Why This Project Exists

A running process or container does not guarantee a healthy application. Naive uptime checks create two costly production problems:

1. **Alert fatigue (false alarms):** Services often take 10–30 seconds to warm up during deployments or restarts. Monitors without startup grace fire false `DOWN` alerts immediately.
2. **Silent latency degradation:** An endpoint returning `HTTP 200` in `1,800 ms` looks "green" to basic availability checks while users experience slowdowns and timeouts.

Server Health Check addresses both problems with:
- Concurrent HTTP and TCP probing so slow targets never block the start of other checks.
- Per-service startup grace periods that are **never re-armed** after a service becomes healthy.
- Explicit separation between **availability failures** (`suspect` / `unhealthy`) and **latency degradation** (`degraded`).
- Sustained consecutive-failure thresholds and webhook alert cooldown/deduplication.
- Probe freshness metrics so a stuck or crashed monitor cannot masquerade as healthy.
- Dual persistence: local SQLite and fail-fast pooled PostgreSQL (`psycopg_pool.ConnectionPool`).
- Event-driven graceful `SIGTERM`/`SIGINT` shutdown (`0.6s` stop observed locally).

> **Synthetic telemetry notice:** All Docker Compose scenarios, `slowweb` responses, and Grafana dashboards use local synthetic fault-injection data — not production traffic or live SLAs/SLOs.

---

## Live Dashboard & Observability Preview

![Live Status Dashboard](docs/images/status-dashboard.png)

![Prometheus Scrape Target](docs/images/prometheus-targets.png)

---

## Table of Contents

1. [System Architecture](#1-system-architecture)
2. [Execution Flow & State Machine](#2-execution-flow--state-machine)
3. [Quick Start (Local & Observability)](#3-quick-start-local--observability)
4. [Synthetic Fault-Injection Demo](#4-synthetic-fault-injection-demo)
5. [Metrics Contract & Logging](#5-metrics-contract--logging)
6. [Configuration & Security Model](#6-configuration--security-model)
7. [Testing & CI/DevSecOps Pipeline](#7-testing--cidevsecops-pipeline)
8. [Verification Status (Verified vs. Planned)](#8-verification-status-verified-vs-planned)
9. [AWS Reference Architecture & Cost Estimates](#9-aws-reference-architecture--cost-estimates)
10. [Key Engineering Decisions & Trade-offs](#10-key-engineering-decisions--trade-offs)
11. [Repository Structure](#11-repository-structure)
12. [Current Limitations & Out of Scope](#12-current-limitations--out-of-scope)

---

## 1. System Architecture

The repository contains two separate implementations:
- **Primary focus — Python container monitor** (`src/health_monitor.py`): Docker Compose, HTTP/TCP probes, Prometheus/Grafana observability, SQLite/PostgreSQL persistence, DevSecOps CI, and AWS Terraform reference source.
- **Legacy Linux host monitor** (`legacy/checkup.sh`, `legacy/install.sh`, `legacy/config/service.txt`, `legacy/config/thresholds.txt`): Bash-based Linux host checker retained separately (not covered by Python unit tests).

```mermaid
flowchart TB
    Operator["Developer / Operator"]

    subgraph Compose["Docker Compose — Base Stack"]
        Monitor["Python Health Monitor\n(Non-root UID 10001 | 128 MiB | 0.5 CPU)"]
        Web["Nginx (web)\nHTTP GET / :80"]
        Redis["Redis (redis)\nTCP :6379"]
        SlowWeb["Delayed Test Server (slowweb)\nHTTP GET /slow :8081"]
        SQLite[("SQLite History\nmonitor-data volume")]
        JSONL["JSONL Events\nmonitor-log volume"]

        Monitor -->|"HTTP probe"| Web
        Monitor -->|"TCP probe"| Redis
        Monitor -->|"HTTP probe"| SlowWeb
        Monitor --> SQLite
        Monitor --> JSONL
        Monitor -->|"Heartbeat /tmp"| HealthCheck["Docker HEALTHCHECK"]
    end

    subgraph Obs["Optional Profile: --profile observability"]
        Prom["Prometheus (:9091)\nscrapes :9090/metrics"]
        Graf["Grafana (:3000 / GRAFANA_HOST_PORT)\nProvisioned Dashboard"]
        Prom --> Monitor
        Graf --> Prom
    end

    subgraph Cloud["AWS Reference Terraform (infra/aws — NOT Deployed)"]
        ALB["Application Load Balancer"]
        ECS["ECS Fargate\n(psycopg_pool + SIGTERM)"]
        RDS[("RDS PostgreSQL 16\nPrivate, Encrypted")]
        ECR["ECR\n(Immutable Tags + Lifecycle)"]
        SM["Secrets Manager"]
        CW["CloudWatch Logs\n(+ Optional Alarms/SNS/Budget)"]

        ALB --> ECS
        ECS --> RDS
        ECS --> SM
        ECS --> CW
        ECR --> ECS
    end

    Operator -->|"compose up / curl / demo"| Compose
    Operator -->|"optional --profile observability"| Obs
```

---

## 2. Execution Flow & State Machine

Each cycle dispatches all configured checks concurrently via `ThreadPoolExecutor`, evaluates results independently, records metrics/history/JSONL events, updates the heartbeat file, and waits via `threading.Event` so `SIGTERM`/`SIGINT` wakes the process immediately.

### Probe Cycle Flowchart

```mermaid
flowchart TD
    A["Start Monitor"] --> B["Load services.json & thresholds.json"]
    B --> C["Initialize Storage (SQLite or Fail-Fast PostgreSQL Pool)"]
    C --> D["Start Dedicated HTTP Servers (:9090 /metrics, :8088 /api/status)"]
    D --> E["Start Monitoring Cycle"]
    E --> F["Submit HTTP & TCP Probes Concurrently"]
    F --> G["Collect Results & Measure Latency"]
    G --> H{"Probe succeeded?"}
    H -->|"Yes"| I{"latency <= max_latency_ms?"}
    I -->|"Yes"| J["healthy"]
    I -->|"No"| K["degraded"]
    H -->|"No"| L{"ever_healthy?"}
    L -->|"No"| M{"elapsed < startup_grace_seconds?"}
    M -->|"Yes"| N["starting (failures = 0)"]
    M -->|"No"| O["consecutive_failures += 1"]
    L -->|"Yes"| O
    O --> P{"failures >= max_consecutive_failures?"}
    P -->|"No"| Q["suspect"]
    P -->|"Yes"| R["unhealthy"]
    J & K & N & Q & R --> S["Update Metrics, History, JSONL & Webhook Alerts"]
    S --> T["Update Heartbeat & Wait Remaining Interval (interruptible)"]
    T -->|"not stopping"| E
    T -->|"SIGTERM / SIGINT"| U["Stop HTTP Servers, Close DB Pool, Log monitor_stopped"]
```

### Service State Transition Diagram

```mermaid
stateDiagram-v2
    [*] --> unknown
    unknown --> starting: Failed probe within startup grace
    unknown --> healthy: Probe OK within latency target (emits ready)
    unknown --> degraded: Probe OK above latency target
    starting --> starting: Failed probe during grace (failures = 0)
    starting --> suspect: Grace expired and probe fails
    starting --> healthy: Probe OK within latency target (emits ready)
    starting --> degraded: Probe OK above latency target
    healthy --> degraded: Latency exceeds target
    degraded --> healthy: Latency returns within target (emits recovered)
    healthy --> suspect: Failed probe (ever_healthy stays true)
    degraded --> suspect: Failed probe
    suspect --> unhealthy: Failure threshold reached (emits unhealthy)
    suspect --> healthy: Probe OK within latency target (emits recovered)
    unhealthy --> healthy: Probe OK within latency target (emits recovered)
    unhealthy --> unhealthy: Subsequent failed probe
```

- **Persistent statuses:** `unknown`, `starting`, `healthy`, `degraded`, `suspect`, `unhealthy`.
- **Transition events:** `ready` (first healthy availability), `recovered` (return from `suspect`, `unhealthy`, or `degraded`), `starting`, `degraded`, `unhealthy`.
- **Post-recovery strictness:** Once `ever_healthy` is `true`, startup grace is never reapplied to future outages.

---

## 3. Quick Start (Local & Observability)

### Prerequisites
- Docker Desktop with Docker Compose
- Python 3.12+ (for local unit tests)
- Git

### Base Stack (Lightweight — No Prometheus/Grafana)

```bash
docker compose config -q
docker compose up -d --build
docker compose ps

curl -fsS http://127.0.0.1:8088/health
curl -fsS http://127.0.0.1:8088/api/status
curl -fsS http://127.0.0.1:9090/metrics | grep -E 'monitor_check_cycles_total|monitor_service_status'

docker compose down -v --remove-orphans
```

### Full Observability Profile (Prometheus + Grafana)

```bash
cp .env.example .env  # set GRAFANA_ADMIN_PASSWORD before starting observability
docker compose --profile observability config -q
docker compose --profile observability up -d --build
```

- **Prometheus targets:** `http://127.0.0.1:9091/targets` (override with `PROMETHEUS_HOST_PORT`)
- **Grafana dashboard:** `http://127.0.0.1:3000` (override with `GRAFANA_HOST_PORT`, e.g., `GRAFANA_HOST_PORT=3002`; set `GRAFANA_ADMIN_PASSWORD` in `.env` or environment, defaults to `change-me-local-only` locally)
- Dashboard path: **Dashboards -> Server Health Check -> `Server Health Check - Noise-Resistant Monitor [SYNTHETIC DEMO]`**

See [observability/README.md](observability/README.md) for full provisioning details.

---

## 4. Synthetic Fault-Injection Demo

`test_support/delayed_server.py` (`slowweb`) simulates startup delay, latency spikes, permanent unavailability, and runtime recovery without external dependencies. `TEST_CONTROL_ENABLED` defaults to `false` standalone and is enabled only inside the isolated Compose test stack (no host port published).

```bash
# 1. Start the stack with observability
docker compose --profile observability up -d --build

# 2. Inject a synthetic outage on slowweb
docker compose exec -T monitor python -c 'import urllib.request; r=urllib.request.Request("http://slowweb:8081/control",data=b"{\"ready\":false}",headers={"Content-Type":"application/json"},method="POST"); urllib.request.urlopen(r,timeout=3).read()'

# 3. Wait ~18-25s (2 consecutive failures at 9s interval) -> observe suspect -> unhealthy

# 4. Recover slowweb -> observe consecutive_failures reset to 0 and recovered event
docker compose exec -T monitor python -c 'import urllib.request; r=urllib.request.Request("http://slowweb:8081/control",data=b"{\"ready\":true}",headers={"Content-Type":"application/json"},method="POST"); urllib.request.urlopen(r,timeout=3).read()'

# 5. Clean teardown (removes demo volumes)
docker compose --profile observability down -v --remove-orphans
```

Automated end-to-end verification (`ready` -> `unhealthy` -> `recovered` -> post-recovery `unhealthy` + teardown):

```bash
bash scripts/scenario_smoke.sh
```

---

## 5. Metrics Contract & Logging

### Prometheus Metrics (`/metrics`, port `9090`)

| Metric | Type | Purpose |
|---|---|---|
| `monitor_uptime_seconds` | gauge | Process uptime in seconds |
| `monitor_check_cycles_total` | counter | Completed probe cycles |
| `monitor_checks_total{service,status}` | counter | Total probes grouped by service and status |
| `monitor_service_status{service,status}` | gauge | One-hot encoding: `1` for current status, `0` for all other 5 statuses |
| `monitor_consecutive_failures{service}` | gauge | Active consecutive failure count |
| `monitor_probe_latency_ms_avg{service}` | gauge | Rolling window average latency (ms) |
| `monitor_probe_latency_ms_p50{service}` | gauge | Rolling window p50 latency (ms) |
| `monitor_probe_latency_ms_p95{service}` | gauge | Rolling window p95 latency (ms) |
| `monitor_probe_latency_ms_p99{service}` | gauge | Rolling window p99 latency (ms) |
| `monitor_probe_freshness_seconds{service}` | gauge | Seconds since last completed check (detects frozen monitor) |
| `monitor_state_transitions_total{service,event}` | counter | Explicit transitions (`starting`, `degraded`, `suspect`, `unhealthy`, `ready`, `recovered`) |

### Structured JSONL Events

Events are flushed line-by-line to stdout (Docker logs) and `/var/log/server-health-check/monitor.jsonl`:
- `monitor_started`, `service_check`, `starting`, `degraded`, `unhealthy`, `ready`, `recovered`, `monitor_stopped`.

---

## 6. Configuration & Security Model

### Monitored Services (`config/services.json`)

| Service | Type | Target | Latency Target | Startup Grace |
|---|---|---|---:|---:|
| `web` | HTTP | `http://web:80/` (`200`) | `1,500 ms` | `15 s` |
| `redis` | TCP | `redis:6379` | `500 ms` | `15 s` |
| `slowweb` | HTTP | `http://slowweb:8081/slow` (`200`) | `1,500 ms` | `15 s` |

### Thresholds (`config/thresholds.json`)

| Key | Value | Purpose |
|---|---:|---|
| `check_interval_seconds` | `9` | Target interval between cycles |
| `timeout_seconds` | `2` | Per-probe timeout |
| `max_consecutive_failures` | `2` | Consecutive failures after grace before `unhealthy` |

### Persistence & Authentication

| Mode | Trigger | Behavior |
|---|---|---|
| **Local (SQLite)** | `DATABASE_URL` unset | Stores checks/transitions in SQLite with `HISTORY_RETENTION_DAYS` (default `30`). |
| **Cloud (PostgreSQL)** | `DATABASE_URL` set | Uses `psycopg_pool.ConnectionPool`, requires `migrations/001_init.sql` tables, requires `STATUS_AUTH_USER` & `STATUS_AUTH_PASSWORD`, and **never silently falls back to SQLite**. |

- **Status/metrics auth:** Optional HTTP Basic Auth (`STATUS_AUTH_*`, `METRICS_AUTH_*`). Local Compose defaults to no auth on `127.0.0.1`; do not expose listeners to untrusted networks without TLS and stronger auth (e.g., managed IdP/OIDC).
- **Container hardening:** Non-root UID/GID `10001:10001`, `128 MiB` memory / `0.50 CPU` limits, `psycopg[binary,pool]>=3.2,<4`, heartbeat `HEALTHCHECK`, `restart: unless-stopped`.
- **Alert webhook:** Optional `ALERT_WEBHOOK_URL` with `ALERT_COOLDOWN_SECONDS` (default `300`); currently best-effort in-process delivery (no durable retry queue).

---

## 7. Testing & CI/DevSecOps Pipeline

### Local Verification Commands

```bash
python3 -m compileall -q src test_support tests
python3 -m unittest discover -s tests -v
ruff --version && ruff check --no-cache --config pyproject.toml src tests
bash -n scripts/scenario_smoke.sh
docker compose config -q && docker compose --profile observability config -q
terraform -chdir=infra/aws fmt -check
terraform -chdir=infra/aws init -backend=false
terraform -chdir=infra/aws validate
```

### GitHub Actions Workflows

- **[.github/workflows/tests.yml](.github/workflows/tests.yml)** defines 13 jobs separating static/security checks from Docker, Kubernetes, and PostgreSQL integration:
  - `unit-tests` (with `coverage` report), `ruff-lint` (`ruff==0.17.8` with [pyproject.toml](pyproject.toml)), `compose-config`, `compose-smoke`, `scenario-smoke`, `trivy-container-scan` (SARIF artifact + `HIGH,CRITICAL` fail policy), `terraform-validation`, `tflint`, `trivy-terraform-scan` (SARIF artifact + `HIGH,CRITICAL` fail policy), `postgres-integration`, `terraform-plan` (PR-only OIDC when configured), `helm-kind-smoke` (Helm lint + `kind` cluster deploy), and `checkov-policy-scan`.
- **[.github/workflows/deploy-aws-oidc.yml](.github/workflows/deploy-aws-oidc.yml)** is a **manual, `workflow_dispatch`-only** OIDC deployment workflow (`AWS ECS OIDC deployment`). It enforces non-root role ARNs via GitHub OIDC (`id-token: write`, zero long-lived access keys), scans with Trivy, pushes an immutable `sha-*` ECR tag, runs the one-off `migrate` ECS task, deploys the updated task definition to ECS Fargate with automatic circuit-breaker rollback, and optionally smoke-tests the ALB `/health` endpoint. See [docs/deployment.md](docs/deployment.md).
- Opt-in PostgreSQL integration test: [tests/test_postgres_integration.py](tests/test_postgres_integration.py) (runs when `SHC_RUN_POSTGRES_INTEGRATION=1` and `DATABASE_URL` are set).

---

## 8. Verification Status (Verified vs. Planned)

| Check / Capability | Status | Evidence / Notes |
|---|---|---|
| Python unit test suite | **Verified locally** | `40/40` unit tests passing (`tests/test_monitor.py`); `1` PostgreSQL integration test skipped unless configured |
| Ruff lint (`0.17.8` + `pyproject.toml`) | **Verified locally** | `All checks passed!` (`E501` ignored for SQL/metric strings; `TRY` excluded to preserve `ValueError` contract) |
| Docker build & `psycopg_pool` import | **Verified locally** | `psycopg: 3.3.11`, `psycopg_pool: 3.3.4` inside non-root container |
| Graceful `SIGTERM` shutdown | **Verified locally** | Stopped in `0.6s`, emitted `{"event": "monitor_stopped", "signal": 15}` |
| Bounded fault/recovery scenario | **Verified locally** | `bash scripts/scenario_smoke.sh` passed (`ready` -> `unhealthy` -> `recovered` -> post-recovery `unhealthy` + teardown) |
| Prometheus/Grafana live scrape | **Verified (API/container)** | Verified using `GRAFANA_HOST_PORT=3002`; no browser-visual screenshot claimed |
| Terraform `fmt` / `init -backend=false` / `validate` | **Verified locally** | Valid config (`Terraform v1.17.3`, `aws v5.100.0`, `random v3.9.1`); plain `init -input=false` fails fast on missing `backend "s3" {}` values |
| GitHub Actions CI/DevSecOps (`main`) | **CI verified** | Run [53170748722](https://github.com/Attrivishal/server-health-check/actions/runs/53170748722) passed all 12 active jobs (`terraform-plan` skipped without AWS OIDC vars) |
| Live AWS deployment / public URL | **Not deployed** | Source-only Terraform; blocked until non-root IAM/SSO role and remote state exist |

---

## 9. AWS Reference Architecture & Cost Estimates

`infra/aws/` defines a hardened reference topology (2-AZ VPC, ALB, ECS Fargate, private encrypted RDS PostgreSQL 16, Secrets Manager, CloudWatch Logs, immutable ECR tags with lifecycle policy, active partial `backend "s3" {}` using `use_lockfile = true`, and optional disabled-by-default CloudWatch alarms, SNS topic, and `$25` AWS Budget).

See [docs/aws-architecture.md](docs/aws-architecture.md), [docs/aws-account-admin-handoff.md](docs/aws-account-admin-handoff.md), and [docs/production-requirements.md](docs/production-requirements.md) for prerequisites, go/no-go gates, and `terraform destroy` cleanup steps.

**Planning-only estimate (`us-east-1`, NOT a quote or invoice):**
- ECS Fargate (0.25 vCPU / 0.5 GiB, 24/7): ~\$9/mo
- RDS PostgreSQL (`db.t3.micro`, Single-AZ, 20 GiB): ~\$15–\$18/mo
- Application Load Balancer: ~\$18–\$22/mo
- CloudWatch Logs/Alarms, ECR, SNS: ~\$0–\$3/mo
- **Estimated total if left running 24/7:** ~\$42–\$52/mo (same-day demo + `terraform destroy` is typically under \$1–\$2).

---

## 10. Key Engineering Decisions & Trade-offs

| Decision | Why | Trade-off |
|---|---|---|
| One-hot `monitor_service_status` gauge (`0/1`) | Makes PromQL counts/alerts trivial with no magic enum integers | 6 series per service (negligible at small scale) |
| `ever_healthy` flag prevents re-arming grace | Catches real post-recovery outages immediately | Restarting the monitor process resets in-memory state |
| Separate `degraded` vs. `unhealthy` | Surfaces silent latency regressions without paging as downtime | Requires tuning `max_latency_ms` per endpoint |
| `psycopg_pool.ConnectionPool` + fail-fast cloud mode | Reuses DB connections and prevents silent data loss to SQLite | Requires migrations (`001_init.sql`) before startup |
| `threading.Event` shutdown controller | Wakes immediately on `SIGTERM` (`0.6s` vs. waiting up to `9s`) | In-flight probes still wait up to `timeout_seconds` (`2s`) |
| Immutable ECR tags + `use_lockfile = true` | Reproducible rollbacks and simpler locking without DynamoDB | Requires unique tags (`sha-*` / `v*`) and Terraform >= 1.10 |
| Optional Compose `observability` profile | Keeps base CI/smoke tests fast and lightweight | Extra flag required for Grafana/Prometheus demos |

More interview Q&A and truthful resume bullets are in [docs/resume-and-interview.md](docs/resume-and-interview.md).

---

## 11. Repository Structure

```text
server-health-check/
├── .github/workflows/
│   ├── tests.yml                 # 9-job CI & DevSecOps pipeline
│   └── deploy-aws-oidc.yml       # Manual OIDC ECR template (stops before ECS)
├── config/
│   ├── services.json             # HTTP/TCP targets, latency & grace settings
│   ├── services.public.json      # Sanitized public endpoint example targets
│   ├── thresholds.json           # Interval, timeout, failure threshold
│   └── thresholds.public.json    # Sanitized public endpoint thresholds
├── docs/
│   ├── aws-account-admin-handoff.md
│   ├── aws-architecture.md
│   ├── production-requirements.md
│   ├── resume-and-interview.md
│   ├── runbook.md
│   └── threat-model.md
├── evidence/                     # Historical experiment logs & measurements
├── infra/aws/
│   ├── .tflint.hcl               # AWS TFLint ruleset config
│   ├── backend.hcl.example       # Remote S3 backend template (use_lockfile = true)
│   ├── main.tf
│   ├── outputs.tf
│   ├── variables.tf
│   └── versions.tf               # Active partial backend "s3" {} block
├── legacy/
│   ├── checkup.sh                # Legacy Linux Bash host monitor
│   ├── install.sh                # Legacy Linux Bash installer
│   └── config/                   # Legacy Bash checker config
├── migrations/
│   └── 001_init.sql              # PostgreSQL schema
├── observability/
│   ├── grafana/provisioning/     # Datasource & committed dashboard JSON
│   ├── prometheus/alerts.yml     # Prometheus alert rules
│   ├── prometheus/prometheus.yml # Scrape config (telemetry_source: synthetic)
│   └── README.md
├── scripts/
│   └── scenario_smoke.sh         # Bounded fault-injection & recovery test
├── src/
│   ├── health_monitor.py         # Core monitor, metrics, storage, shutdown
│   └── status_ui.py              # Live HTML status dashboard
├── test_support/
│   └── delayed_server.py         # Controllable test target (slowweb)
├── tests/
│   ├── test_monitor.py           # 37 deterministic & loopback unit tests
│   └── test_postgres_integration.py
├── .env.example                  # Local Compose environment template
├── Dockerfile
├── compose.public.yaml           # Optional override for public endpoints
├── compose.yaml
├── pyproject.toml                # Ruff 0.17.8 configuration
├── requirements.txt              # Pinned Python runtime dependencies
├── TESTING_SCENARIOS.md
└── README.md
```

---

## 12. Current Limitations & Out of Scope

- HTTP checks validate status codes only (no response-body assertions); TCP checks validate socket connection only (no Redis auth/command checks).
- Per-service state is held in memory and resets on monitor restart.
- Webhook alerting is best-effort in-process delivery (no durable retry/SQS/dead-letter queue).
- Local `/api/status` and `/metrics` use optional Basic Auth (not a managed identity provider / OIDC).
- Log rotation, centralized log shipping, and multi-region checks are not implemented locally.
- **Intentionally out of scope:** Kubernetes, HA active-active multi-region deployment, multi-tenancy, and enterprise SaaS features.
- The legacy Bash host checker (`legacy/checkup.sh` / `legacy/install.sh`) is separate and not covered by the Python unit-test suite.
