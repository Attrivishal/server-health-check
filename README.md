> [!NOTE]
> GitHub Actions run [51436696985](https://github.com/Attrivishal/server-health-check/actions/runs/51436696985)
> for commit `0debe31` passed `unit-tests`, `compose-smoke`, `scenario-smoke`,
> and `terraform-validation`. This evidence does not claim that all configured
> CI jobs or a newer branch state passed.

# Server Health Check — Noise-Resistant Synthetic Health & SLO Monitoring Platform

git --version
docker --version
docker info
aws --version
gh --version
jq --version
ruff --version
tflint --version
trivy --version
tfenv --version
terraform versionA lightweight, containerized **synthetic health & SLO monitoring prototype** built for **Cloud Engineering, DevOps, and SRE** learning and portfolio demonstrations.

> **30-second pitch:** Naive uptime monitors cause **alert fatigue** during cold starts and miss **silent latency degradation** when an endpoint still returns `HTTP 200`. Server Health Check runs concurrent HTTP/TCP probes with per-service startup grace, consecutive-failure thresholds, latency degradation detection, alert cooldown/deduplication, dual SQLite/PostgreSQL persistence, Prometheus + Grafana observability, graceful `SIGTERM` shutdown, DevSecOps CI definitions, and hardened AWS ECS/RDS/ALB Terraform source.

### The Real Industry Problem
1. **Alert fatigue (false alarms):** Services often need 10–30 seconds to warm up on deploy or restart. Monitors without startup grace fire false `DOWN` alerts.
2. **Silent latency degradation:** An endpoint returning `HTTP 200` in 1,800 ms looks "green" to naive checks while users experience timeouts. This monitor tracks `degraded` separately from availability failures (`suspect` / `unhealthy`).

### High-Level Architecture (Portfolio View)

```mermaid
flowchart LR
  subgraph Local["Local Docker Compose (Verified)"]
    Monitor["Python Monitor\n(SIGTERM, Pool, 6-State Machine)"]
    Web["Nginx (HTTP)"]
    Redis["Redis (TCP)"]
    SlowWeb["Delayed Test Server\n(Fault Injection)"]
    SQLite[("SQLite History")]
    Monitor --> Web
    Monitor --> Redis
    Monitor --> SlowWeb
    Monitor --> SQLite
  end

  subgraph Obs["Optional Profile: --profile observability"]
    Prom["Prometheus :9091\n(scrapes :9090/metrics)"]
    Graf["Grafana :3000\n(Provisioned Dashboard)"]
    Prom --> Monitor
    Graf --> Prom
  end

  subgraph AWS["AWS Reference Terraform (NOT Deployed)"]
    ECS["ECS Fargate"]
    RDS[("RDS PostgreSQL 16")]
    ALB["ALB"]
    SM["Secrets Manager / ECR"]
    ECS --> RDS
    ALB --> ECS
    ECS --> SM
  end
```

### Quick Start (Base Stack — Lightweight)

```bash
docker compose up -d --build
curl -fsS http://127.0.0.1:8088/health
curl -fsS http://127.0.0.1:9090/metrics | grep monitor_service_status
docker compose down -v --remove-orphans
```

### Observability Profile & Synthetic Demo Workflow

> **Synthetic telemetry only:** All data from `slowweb` and the Grafana dashboard is local fault-injection data—not production traffic or real SLAs/SLOs.

```bash
# 1. Start base stack + Prometheus + Grafana
docker compose --profile observability up -d --build

# 2. Open UIs (local only)
#    Prometheus targets: http://127.0.0.1:9091/targets
#    Grafana dashboard:  http://127.0.0.1:3000 (default local login: admin / admin)

# 3. Inject a synthetic slowweb failure (watch suspect -> unhealthy after ~18-25s)
docker compose exec -T monitor python -c 'import urllib.request; r=urllib.request.Request("http://slowweb:8081/control",data=b"{\"ready\":false}",headers={"Content-Type":"application/json"},method="POST"); urllib.request.urlopen(r,timeout=3).read()'

# 4. Recover slowweb (watch consecutive_failures reset to 0 + recovered transition)
docker compose exec -T monitor python -c 'import urllib.request; r=urllib.request.Request("http://slowweb:8081/control",data=b"{\"ready\":true}",headers={"Content-Type":"application/json"},method="POST"); urllib.request.urlopen(r,timeout=3).read()'

# 5. Tear down and remove demo volumes
docker compose --profile observability down -v --remove-orphans
```

See [observability/README.md](observability/README.md) for the full Prometheus metrics contract (`monitor_service_status` one-hot 0/1 gauge, p50/p95/p99 latency, freshness, and transitions).

### Verified vs. Not-Yet-Verified Status

| Area | Status | Notes |
|---|---|---|
| Python unit tests & compile check | **Verified locally** | `32/32` tests pass (`python3 -m unittest discover -s tests -v`) |
| Docker build & `psycopg_pool` import | **Verified locally** | `psycopg: 3.3.11`, `psycopg_pool: 3.3.4` inside built image |
| Graceful `SIGTERM` shutdown | **Verified locally** | Stopped in `0.6s`, logged `monitor_stopped` with `signal: 15` |
| Bounded fault/recovery scenario | **Verified locally** | `bash scripts/scenario_smoke.sh` passed (`ready -> unhealthy -> recovered -> unhealthy`) |
| Compose config (base + `observability`) | **Verified locally** | `docker compose config -q` passes for both |
| Terraform `fmt` / `init -backend=false` / `validate` | **Verified locally** | Valid configuration (`hashicorp/aws v5.100.0`, `hashicorp/random v3.9.1`) |
| Ruff / Trivy / TFLint scans | **Not yet verified** | Configured in CI; tools not installed locally |
| GitHub Actions CI run | **Not yet verified** | Workflows updated; requires a GitHub-hosted push/PR run |
| Live Prometheus/Grafana container/API scrape | **Verified (API/container)** | Verified using `GRAFANA_HOST_PORT=3002`; no browser-visual screenshot claimed |
| Live AWS deployment / URLs | **Not deployed** | Blocked until a non-root IAM/SSO role is configured |

### AWS Planned-Later Status & Intentionally Out of Scope

- **AWS status:** `infra/aws/` contains hardened Terraform source (immutable ECR tags + lifecycle policy, remote S3 backend template, optional disabled-by-default CloudWatch alarms, SNS topic, and `$25` AWS Budget). **No live AWS resources are deployed or claimed.** See [docs/aws-architecture.md](docs/aws-architecture.md) and [docs/aws-account-admin-handoff.md](docs/aws-account-admin-handoff.md).
- **Intentionally out of scope:** Kubernetes, high availability/multi-region probes, multi-tenancy, managed identity provider (OIDC/SSO app auth), durable SQS alerting queues, and enterprise SaaS features.

---

## Detailed Reference Documentation

The repository contains two separate implementations:

1. **Linux host monitoring** — the original Bash-based checker (`checkup.sh` and `install.sh`).
2. **Container service monitoring** — a Python monitor that runs in Docker Compose and checks configured HTTP and TCP endpoints.

The current development work focuses on the Python container-monitoring implementation. It evaluates service availability and response latency, tolerates temporary failures during configured startup grace periods, detects sustained failures, tracks recovery, and writes structured JSONL events.

Docker Compose provides a controlled environment for exercising delayed startup, permanently unavailable services, recovery, and failures that occur after recovery. This is an engineering test project, not a complete observability platform, a production alerting system, or a replacement for dedicated host-monitoring agents.

---

## 1. Project Overview

### The problem

A service can be running while the application it provides is unavailable or responding too slowly. Checking only whether a process or container exists does not necessarily establish that the service is ready to accept requests.

A useful health-monitoring system should be able to:

- Check whether a service is reachable.
- Verify the expected response from an HTTP endpoint.
- Check whether a TCP connection can be established.
- Measure response latency.
- Identify slow but successful responses.
- Distinguish temporary startup failures from sustained failures.
- Track whether a service has ever become healthy.
- Recognize when a previously failing service recovers.
- Detect a new failure after recovery without reapplying the initial startup grace period.
- Record monitoring results for troubleshooting and analysis.
- Operate within defined CPU and memory constraints.

### Project objective

The objective is to build a lightweight monitor that repeatedly checks configured services and reports their operational state. The Python monitor performs concurrent HTTP and TCP checks, evaluates availability and latency, applies per-service startup grace periods, and generates structured JSONL events.

The current acceptance targets for the container implementation are:

| Requirement | Target |
|---|---:|
| Initial service checks | Begin within 5 seconds of monitor startup |
| Startup grace | No false `unhealthy` alert during a configured 15-second startup window |
| Never-ready service | Detect within 30 seconds of its first failed probe |
| Recovery | Reset the consecutive-failure count and emit a recovery event |
| Post-recovery failure | Apply normal failure detection; do not restart the initial startup grace period |

These targets are specific to the current task configuration and test environment. They are not universal service-level objectives.

### Monitored services

| Service | Monitoring method | Purpose |
|---|---|---|
| Nginx (`web`) | HTTP | Checks whether the web endpoint returns the expected HTTP status. |
| Redis (`redis`) | TCP | Checks whether the Redis TCP port accepts connections. |
| Slow HTTP server (`slowweb`) | HTTP | Exercises delayed startup, delayed responses, permanent unavailability, and recovery. |

The delayed HTTP server is a controlled test dependency. It allows startup and readiness behaviour to be changed without relying on an external service.

---

## 2. Project Architecture

The repository contains two distinct monitoring paths.

### A. Original Linux host-monitoring implementation

The original implementation uses Bash scripts to inspect Linux host services and system resources.

Main files:

- `checkup.sh`
- `install.sh`
- `config/service.txt`
- `config/thresholds.txt`

This implementation is Linux-oriented and relies on Linux-specific utilities and service-management commands. It is separate from the Python container monitor and is not covered by the Python unit-test suite described below.

### B. Python container-monitoring implementation

The container implementation uses Python and Docker Compose to monitor services on a private Compose network.

Main components:

- Python monitoring application (`src/health_monitor.py`).
- JSON service configuration (`config/services.json`).
- JSON monitoring thresholds (`config/thresholds.json`).
- Docker image (`Dockerfile`).
- Docker Compose environment (`compose.yaml`).
- Nginx HTTP service.
- Redis TCP service.
- Controllable delayed HTTP test server (`test_support/delayed_server.py`).
- Python regression tests (`tests/test_monitor.py`).
- JSONL monitoring output (`logs/monitor.jsonl`).
- Experiment evidence (`evidence/`).

### High-level architecture

```mermaid
flowchart TB
    Operator["Developer / Operator"]
    subgraph Compose["Docker Compose Environment"]
        Monitor["Python Health Monitor"]
        subgraph Targets["Monitored Services"]
            Web["Nginx - HTTP"]
            Redis["Redis - TCP"]
            SlowWeb["Controllable Python HTTP Server"]
        end
        Monitor -->|"HTTP GET /"| Web
        Monitor -->|"TCP connection :6379"| Redis
        Monitor -->|"HTTP GET /slow"| SlowWeb
    end
    Config["services.json"] --> Monitor
    Thresholds["thresholds.json"] --> Monitor
    Monitor -->|"JSONL events"| DockerLogs["Docker Container Logs"]
    Monitor -->|"Append events"| LogFile["logs/monitor.jsonl"]
    Monitor -->|"Update heartbeat"| Heartbeat["Heartbeat File"]
    Heartbeat --> DockerHealth["Monitor Container Health Check"]
    Operator -->|"Docker Compose commands"| Compose
```

### Architecture responsibilities

| Component | Responsibility |
|---|---|
| Python Monitor | Dispatches service checks concurrently, evaluates availability and latency, maintains per-service state, and records events. |
| Service Configuration | Defines monitored services, endpoints, check types, latency objectives, and startup grace periods. |
| Threshold Configuration | Defines the monitoring interval, request timeout, and consecutive-failure threshold. |
| Dockerfile | Builds the monitor image and configures its runtime environment. |
| Docker Compose | Creates the environment and starts the monitor and its dependencies. |
| Nginx | Provides an HTTP service for availability testing. |
| Redis | Provides a TCP service for connection testing. |
| Delayed HTTP Server | Simulates startup delay, never-ready behaviour, response delay, and controllable recovery/failure. |
| Unit Tests | Validate configuration, network checks, startup grace, state transitions, and recovery behaviour. |
| GitHub Actions | Runs the Python unit-test suite automatically. |
| Evidence Directory | Stores experiment data, observations, and validation results. |

### Independent monitor startup

The Compose configuration uses `condition: service_started` for the monitor's dependencies (`web`, `redis`, and `slowweb`). This allows the monitor container to start after the dependency containers have started; Compose does not wait for their health checks to become healthy first.

This dependency condition is part of the starting Compose configuration and is retained and validated by the current work. It should not be described as a newly introduced change.

The monitor's startup grace period is separate from Docker's own health-check `start_period`. The Python monitor uses `startup_grace_seconds` to determine how its service-state logic treats failed probes during initial readiness. Docker's `start_period` affects Docker's container health-check accounting.

---

## 3. How the Monitoring System Works

The monitoring application runs repeated cycles. Within each cycle, it submits the configured service checks concurrently using a `ThreadPoolExecutor`, collects the results, evaluates each service independently, writes events, updates the heartbeat, and waits for the remaining interval.

### Execution flow

```mermaid
flowchart TD
    A["Start Monitor"] --> B["Load services.json"]
    B --> C["Load thresholds.json"]
    C --> D["Initialize per-service state"]
    D --> E["Start monitoring cycle"]
    E --> F["Dispatch checks concurrently"]
    F --> G["HTTP requests and TCP connections"]
    G --> H["Collect check results"]
    H --> I["Evaluate each service"]
    I --> J{"Check successful?"}
    J -->|"Yes"| K{"Latency within objective?"}
    K -->|"Yes"| L["Healthy"]
    K -->|"No"| M["Degraded"]
    J -->|"No"| N{"Ever healthy?"}
    N -->|"No"| O{"Within startup grace?"}
    O -->|"Yes"| P["Starting"]
    O -->|"No"| Q["Count consecutive failures"]
    N -->|"Yes"| Q
    Q --> R{"Failure threshold reached?"}
    R -->|"No"| S["Suspect"]
    R -->|"Yes"| T["Unhealthy"]
    L --> U["Write JSONL events"]
    M --> U
    P --> U
    S --> U
    T --> U
    U --> V["Update heartbeat"]
    V --> W["Wait remaining interval"]
    W --> E
```

### Step-by-step execution

1. The monitor starts inside its Docker container.
2. It loads monitored services from `config/services.json`.
3. It loads global thresholds from `config/thresholds.json`.
4. It initializes an independent state object for each service.
5. At the beginning of each cycle, it records the probe-start timestamp and submits all service checks to a thread pool.
6. HTTP checks send requests to their configured URLs; TCP checks attempt socket connections.
7. Each check measures its own execution latency.
8. The monitor collects each result and evaluates it against the relevant service configuration and state.
9. For a service that has never been healthy, a failed probe is treated as `starting` while its configured startup grace period remains active.
10. Startup failures during that grace period do not increment the consecutive-failure counter.
11. After grace expires, subsequent failed probes increment the counter. A service becomes `suspect` before it reaches the configured failure threshold, then `unhealthy` when the threshold is reached.
12. Once a service has been healthy, the initial startup grace period is not applied again to later failures.
13. A successful probe resets the consecutive-failure counter. A transition from `suspect` or `unhealthy` to `healthy` emits a `recovered` event.
14. The monitor writes structured JSONL records, updates its heartbeat after completing the cycle, and waits for the remaining configured interval.

### Concurrent checks and timing

All probes in a cycle are submitted before the monitor waits for individual results. This prevents a slow service from delaying the *start* of checks for later services in the configuration.

The monitor records `check_started_at` and `seconds_since_monitor_start` so initial probe timing can be inspected. Actual completion and collection still depend on each endpoint's response time and configured timeout.

---

## 4. Monitoring Methods

### HTTP health checks

HTTP checks verify that a configured endpoint returns the expected status code.

Current endpoints:

```text
web:     http://web:80/
slowweb: http://slowweb:8081/slow
```

The monitor records:

- Service name.
- Actual and expected HTTP status in the detail field.
- Request latency.
- Monitoring state.
- Consecutive failures.
- Probe start time and elapsed startup time.
- Whether the service has ever been healthy.
- Result details and timestamp.

A successful HTTP response does not automatically mean the service is healthy. Measured latency is also compared with the service's configured objective.

### TCP health checks

TCP checks verify whether a connection can be established to a configured hostname and port.

Current endpoint:

```text
Host: redis
Port: 6379
```

A successful connection indicates that the TCP endpoint is reachable. It does not verify Redis authentication, Redis commands, or application-level functionality.

### Response latency monitoring

Every probe measures its execution time. Each service has its own `max_latency_ms` objective.

For example, if a service returns its expected HTTP status in 1,700 ms and its configured objective is 1,500 ms, the check succeeds at the protocol level but the service is classified as `degraded`.

A timeout or unexpected HTTP status is a failed check, not a slow successful response.

---

## 5. Service State Management

The Python monitor uses six states.

| State | Meaning |
|---|---|
| `unknown` | The monitor has not yet evaluated the service in the current monitor process. |
| `starting` | The service has not yet been healthy and a failed probe occurred within its configured startup grace period. Startup failures in this state do not increment the consecutive-failure counter. |
| `healthy` | The check succeeded and latency is within the configured objective. |
| `degraded` | The check succeeded, but response latency exceeded its objective. |
| `suspect` | A check failed after startup grace, or after the service was previously healthy, but the consecutive-failure threshold has not been reached. |
| `unhealthy` | The configured number of consecutive checks failed. |

### Startup grace-period handling

Each service can define `startup_grace_seconds` independently in `config/services.json`.

The monitor records `first_check_at` using a monotonic clock. If a service has not yet been healthy and a failed probe occurs before the configured grace period expires, the monitor assigns the `starting` state and leaves the consecutive-failure counter at zero.

When the grace period expires, failed probes are counted normally. Successful probes set `ever_healthy` to `true` and move the service to `healthy` or `degraded`, depending on latency.

The startup grace period is an initial-readiness allowance. It is not a recurring outage allowance. Once `ever_healthy` is true, a later outage is evaluated immediately using the normal consecutive-failure threshold.

### Failure handling

The current configuration requires two consecutive failed checks after startup grace has expired (or after a previously healthy service fails).

With a 9-second monitoring interval and two consecutive failures, the expected never-ready sequence is:

```text
First failed probe (0 s)      -> starting
Second failed probe (9 s)     -> starting
Third failed probe (18 s)    -> suspect
Fourth failed probe (27 s)   -> unhealthy
```

The actual observed Docker timing is recorded in the validation evidence and may vary slightly with scheduling and endpoint response time.

### Recovery handling

When a successful check occurs, the consecutive-failure counter is reset to zero and `first_failure_at` is cleared. A successful check after a `suspect` or `unhealthy` state transitions the service to `healthy` (provided latency is within the objective) and emits a separate `recovered` event.

The `ever_healthy` flag remains true after recovery. Therefore, if the service fails again, it does not return to the initial `starting` state or receive another startup grace period. Its subsequent failures are evaluated using the regular failure threshold.

### Degraded state

Availability and performance are separate measurements. A service can return HTTP 200 and still perform poorly.

Example:

```text
Expected status: 200
Actual status:   200
Latency:         1,708 ms
Latency target:  1,500 ms
Resulting state: degraded
```

A slow successful response does not increment the consecutive-failure counter.

### State transition diagram

```mermaid
stateDiagram-v2
    [*] --> unknown
    unknown --> starting: Failed probe within startup grace
    unknown --> healthy: Successful check within latency objective
    unknown --> degraded: Successful check above latency objective
    starting --> starting: Failed probe during grace
    starting --> suspect: Grace expired and a probe fails
    starting --> healthy: Successful check within latency objective
    starting --> degraded: Successful check above latency objective
    healthy --> degraded: Latency exceeds objective
    degraded --> healthy: Latency returns within objective
    healthy --> suspect: Failed check
    degraded --> suspect: Failed check
    suspect --> unhealthy: Failure threshold reached
    suspect --> healthy: Successful check / recovered
    unhealthy --> healthy: Successful check / recovered
    unhealthy --> unhealthy: Additional failed check
```

State is held in memory and is not restored from previous JSONL records after a monitor restart. A restarted monitor initializes new state objects and establishes current service states through fresh checks.

---

## 6. Configuration Management

The Python monitor uses two JSON configuration files.

### A. `config/services.json`

This file defines monitored services, endpoints, expected HTTP statuses, latency objectives, and per-service startup grace periods.

Current configuration:

```json
{
  "services": [
    {
      "name": "web",
      "type": "http",
      "url": "http://web:80/",
      "expected_status": 200,
      "max_latency_ms": 1500,
      "startup_grace_seconds": 15
    },
    {
      "name": "redis",
      "type": "tcp",
      "host": "redis",
      "port": 6379,
      "max_latency_ms": 500,
      "startup_grace_seconds": 15
    },
    {
      "name": "slowweb",
      "type": "http",
      "url": "http://slowweb:8081/slow",
      "expected_status": 200,
      "max_latency_ms": 1500,
      "startup_grace_seconds": 15
    }
  ]
}
```

Supported check types:

- `http`
- `tcp`

HTTP configuration fields:

| Field | Description |
|---|---|
| `name` | Unique service identifier. |
| `type` | HTTP check type. |
| `url` | HTTP or HTTPS endpoint. |
| `expected_status` | Expected HTTP response status, from 100 through 599. |
| `max_latency_ms` | Finite positive maximum acceptable response latency. |
| `startup_grace_seconds` | Finite non-negative initial readiness grace period in seconds. |

TCP configuration fields:

| Field | Description |
|---|---|
| `name` | Unique service identifier. |
| `type` | TCP check type. |
| `host` | Hostname or IP address. |
| `port` | TCP port, from 1 through 65535. |
| `max_latency_ms` | Finite positive maximum acceptable connection latency. |
| `startup_grace_seconds` | Finite non-negative initial readiness grace period in seconds. |

The configuration loader validates service definitions, unique service names, supported check types, endpoint information, ports, latency values, and startup grace values. A missing startup grace value defaults to zero for compatibility with older service configurations.

### B. `config/thresholds.json`

This file defines global monitoring thresholds.

Current configuration:

```json
{
  "check_interval_seconds": 9,
  "timeout_seconds": 2,
  "max_consecutive_failures": 2
}
```

| Setting | Current value | Purpose |
|---|---:|---|
| `check_interval_seconds` | 9 seconds | Target interval between monitoring cycles. |
| `timeout_seconds` | 2 seconds | Timeout for an individual HTTP request or TCP connection attempt. |
| `max_consecutive_failures` | 2 | Failed checks required before a service becomes unhealthy. |

These values represent the current experimental configuration. They are not universal production defaults. The 9-second interval was selected to give the configured two-failure policy margin under the current 30-second never-ready detection target.

---

## 7. Logging and Observability

The monitor produces structured JSON Lines logs. Each line is an independent JSON event.

### Main event types

| Event | Purpose |
|---|---|
| `monitor_started` | Records monitor startup, service names, interval, timeout, and per-service startup grace configuration. |
| `service_check` | Records an individual result, status, latency, failure count, startup timing, and readiness history. |
| `starting` | Records entry into the startup state. |
| `degraded` | Records entry into the degraded state. |
| `unhealthy` | Records entry into the unhealthy state. |
| `recovered` | Records recovery to a healthy state. |
| `monitor_stopped` | Records graceful shutdown. |

The `suspect` state is recorded in a `service_check` event; it is not emitted as a separate transition event in the current implementation.

### Additional timing and state fields

A `service_check` record can include:

| Field | Meaning |
|---|---|
| `check_started_at` | UTC timestamp when the probe was dispatched. |
| `seconds_since_monitor_start` | Elapsed monotonic time from monitor startup to probe dispatch. |
| `startup_grace_seconds` | Configured grace period for that service. |
| `startup_elapsed_seconds` | Time since the service's first probe. |
| `ever_healthy` | Whether the service has ever passed a successful check. |
| `failure_elapsed_seconds` | Time since the first failed probe in the current failure episode, when present. |
| `consecutive_failures` | Current consecutive-failure count. |
| `status` | Evaluated service state. |

### Log destinations

The monitor writes events to:

1. Standard output, accessible through Docker logs.
2. A JSONL file in the `monitor-log` named volume at
   `/var/log/server-health-check/monitor.jsonl`.

The log file is opened in append mode and flushed after each event. Repeated experiments can therefore append to the same file; use timestamps or a separate copied evidence file to distinguish runs.

### Useful log commands

Follow container logs:

```bash
docker compose logs -f monitor
```

Inspect the JSONL file:

```bash
docker compose exec monitor tail -n 20 /var/log/server-health-check/monitor.jsonl
```

Filter events for slowweb:

```bash
docker compose exec monitor sh -c "grep '\"service\": \"slowweb\"' /var/log/server-health-check/monitor.jsonl | tail -n 20"
```

Find unhealthy transitions:

```bash
docker compose exec monitor sh -c "grep '\"event\": \"unhealthy\"' /var/log/server-health-check/monitor.jsonl"
```

Find recovery events:

```bash
docker compose exec monitor sh -c "grep '\"event\": \"recovered\"' /var/log/server-health-check/monitor.jsonl"
```

The current implementation does not provide log rotation, retention management, or centralized log collection.

---

## 8. Docker Architecture and Resource Management

The Python monitor runs inside a custom Docker image.

### Dockerfile responsibilities

The Dockerfile:

- Uses Python 3.12 slim as the base image.
- Copies the monitoring application and configuration.
- Creates a non-root runtime user.
- Runs the application as UID/GID `10001`.
- Configures a container health check using the monitor heartbeat.

### Container resource limits

The monitor container has these configured limits:

| Resource | Limit |
|---|---:|
| Memory | 128 MiB |
| CPU | 0.50 CPU |
| Runtime user | `10001:10001` |
| Restart policy | `unless-stopped` |

These are configured limits, not measurements of actual consumption. Actual CPU and memory use depends on target count, check interval, response time, and the container runtime environment.

Check resource use:

```bash
docker stats --no-stream
```

Verify configured limits:

```bash
docker inspect "$(docker compose ps -q monitor)" \
  --format 'Memory={{.HostConfig.Memory}} NanoCPUs={{.HostConfig.NanoCpus}}'
```

Expected configured values:

```text
Memory=134217728 NanoCPUs=500000000
```

### Docker health check

The monitor updates a heartbeat file after completing a monitoring cycle:

```text
/tmp/monitor-heartbeat
```

Docker uses this heartbeat to evaluate the monitor container's liveness. This is different from the health state that the Python monitor calculates for Nginx, Redis, and slowweb.

A container marked unhealthy by a Docker health check is not automatically restarted by the Compose restart policy alone. The `unless-stopped` policy handles process/container exits; it is not a health-based remediation controller.

### Service health versus container health

These are separate concepts:

- **Application service health:** calculated by the Python monitor for Nginx, Redis, and slowweb.
- **Monitor container health:** determined by the heartbeat-based Docker health check.
- **Nginx container health:** determined by its own HTTP health check.
- **Redis container health:** determined by `redis-cli ping`.
- **Slowweb container health:** determined by its own `/healthz` HTTP health check and Docker's configured `start_period`.

Docker's `start_period` and the Python monitor's `startup_grace_seconds` are independent mechanisms.

---

## 9. Controllable Delayed HTTP Test Server

The project includes `test_support/delayed_server.py`, a Python HTTP server used to simulate startup and availability scenarios.

### Environment variables

| Variable | Default | Purpose |
|---|---:|---|
| `PORT` | `8081` | HTTP listening port. |
| `STARTUP_DELAY_SECONDS` | `0` | Delay before the server reports ready automatically. |
| `RESPONSE_DELAY_SECONDS` | `1.7` | Delay applied to successful `/slow` responses. |
| `NEVER_READY` | `false` | When true, the server remains unavailable unless manually overridden through the control endpoint. |

The server validates that delay values are finite and non-negative and that the port is within the valid TCP range.

### Endpoints

| Endpoint | Method | Behaviour |
|---|---|---|
| `/healthz` | GET | Returns HTTP 200 when ready, otherwise HTTP 503. |
| `/slow` | GET | Returns HTTP 200 after the configured response delay when ready; returns HTTP 503 while unavailable. |
| `/state` | GET | Returns JSON describing readiness, configured delays, elapsed time, and manual override state. |
| `/control` | POST | Changes the local test server's readiness override. |

The `/control` endpoint accepts a JSON body with one `ready` field:

```json
{"ready": true}
```

forces readiness; `false` forces unavailability; and `null` restores the automatic startup configuration. This unauthenticated control endpoint is intended only for the isolated local test environment. It must not be exposed as a production control interface.

The Compose health check uses `/healthz`. The Python monitor's configured slowweb check uses `/slow`, which also allows response-latency experiments.

---

## 10. Validation and Experiment Results

Validation is divided into deterministic Python unit tests and Docker-based integration experiments. Timing results below are observations from the recorded local test runs, not guarantees for every host or workload.

### A. Python regression tests

Run:

```bash
python3 -m py_compile src/health_monitor.py test_support/delayed_server.py tests/test_monitor.py
python3 -m unittest discover -s tests -v
```

The current suite contains 32 tests (expanded from the historical 26-test baseline in `evidence/`). It covers:

| Test area | Behaviour |
|---|---|
| Configuration | Loads HTTP and TCP services and their thresholds. |
| Configuration | Defaults a missing startup grace period to zero. |
| Configuration | Rejects invalid startup grace values. |
| Configuration | Rejects unsupported check types. |
| HTTP | Accepts the expected HTTP status. |
| TCP | Connects to a listening TCP socket. |
| TCP | Reports a refused connection. |
| Startup grace | Keeps failed initial probes in `starting` during the grace period. |
| Startup grace | Begins counting failures after grace expires. |
| Startup grace | Validates never-ready detection timing with a deterministic clock. |
| Startup readiness | Moves to healthy when a service becomes ready during startup. |
| Recovery | Resets failures after successful recovery. |
| Post-recovery failure | Does not reapply initial startup grace after a service has been healthy. |
| State management | First failure becomes suspect. |
| State management | Second consecutive failure becomes unhealthy. |
| Recovery | Successful check after failure emits recovery. |
| Latency | Slow successful response becomes degraded. |

The deterministic never-ready unit test verifies state-transition timing using an injected monotonic timestamp. The Docker experiment below provides separate runtime evidence.

### B. Docker Compose configuration and baseline

Validate the Compose configuration:

```bash
docker compose config -q
```

Build and start the stack:

```bash
docker compose up -d --build
```

Inspect container status:

```bash
docker compose ps
```

The monitor dependencies use `condition: service_started`, so the monitor can start without waiting for the dependencies to become healthy. Initial probe start timestamps in the observed run were recorded at approximately 0.0 seconds after monitor startup, within the 5-second target.

### C. Delayed startup experiment

Configure slowweb with a 15-second startup delay while keeping the never-ready flag false:

```bash
SLOWWEB_STARTUP_DELAY_SECONDS=15 SLOWWEB_NEVER_READY=false \
  docker compose up -d --force-recreate slowweb monitor
```

Inspect monitor records after the delay:

```bash
sleep 22
docker compose logs --no-color --since=1m monitor \
  | grep '"service": "slowweb"'
```

Observed run:

| Time since monitor start | Response | Monitor state |
|---:|---|---|
| 0 seconds | HTTP 503 | `starting` |
| 10 seconds | HTTP 503 | `starting` |
| 20 seconds | HTTP 200 | `healthy` |

The two failed initial probes did not increment the consecutive-failure counter and did not produce a false `unhealthy` transition. The service became healthy after its configured startup delay. The observation reflects a 10-second check cadence during that particular run; the final configured cadence is 9 seconds.

### D. Permanently unavailable service experiment

Configure slowweb to remain unavailable:

```bash
SLOWWEB_STARTUP_DELAY_SECONDS=0 SLOWWEB_NEVER_READY=true \
  docker compose up -d --force-recreate slowweb monitor
```

After the monitor has started, inspect its records:

```bash
sleep 32
docker compose logs --no-color --since=40s monitor \
  | grep '"service": "slowweb"'
```

With the final 9-second monitoring interval and two-failure threshold, the observed run was:

| Time since first failed probe | Monitor state | Consecutive failures |
|---:|---|---:|
| 0 seconds | `starting` | 0 |
| 9 seconds | `starting` | 0 |
| 18 seconds | `suspect` | 1 |
| 27 seconds | `unhealthy` | 2 |

The monitor emitted an `unhealthy` transition at 27.0 seconds after the first failed probe, within the 30-second target.

### E. Recovery experiment

Force the test service to become ready without restarting the monitor:

```bash
docker compose exec -T monitor python -c 'import urllib.request; req=urllib.request.Request("http://slowweb:8081/control", data=b"{\"ready\":true}", headers={"Content-Type":"application/json"}, method="POST"); print(urllib.request.urlopen(req, timeout=3).read().decode())'
```

Inspect the monitor log:

```bash
sleep 11
docker compose logs --no-color --since=30s monitor \
  | grep -E '"service": "slowweb"|"event": "recovered"'
```

Observed behaviour:

- The endpoint returned HTTP 200.
- The state changed to `healthy`.
- The consecutive-failure counter reset to zero.
- The monitor emitted a `recovered` event.
- `ever_healthy` remained true.

### F. Failure after recovery

Force the test service to become unavailable again:

```bash
docker compose exec -T monitor python -c 'import urllib.request; req=urllib.request.Request("http://slowweb:8081/control", data=b"{\"ready\":false}", headers={"Content-Type":"application/json"}, method="POST"); print(urllib.request.urlopen(req, timeout=3).read().decode())'
```

Inspect the next probes:

```bash
sleep 12
docker compose logs --no-color --since=25s monitor \
  | grep -E '"service": "slowweb"|"event": "unhealthy"'
```

Observed behaviour:

| Time from first post-recovery failed probe | State | Consecutive failures |
|---:|---|---:|
| 0 seconds | `suspect` | 1 |
| 9.01 seconds | `unhealthy` | 2 |

The monitor did not reapply the initial 15-second startup grace period after recovery.

### G. Restore normal test environment

Restore automatic readiness for slowweb:

```bash
SLOWWEB_STARTUP_DELAY_SECONDS=0 SLOWWEB_NEVER_READY=false \
  docker compose up -d --force-recreate slowweb
```

After the next checks, verify the service is healthy:

```bash
sleep 10
docker compose ps
```

The observed run emitted a `recovered` event and subsequent HTTP 200 checks for slowweb.

### H. Validation summary

The repository has prior recorded local experiments and a final 2026-12-23
local/container pass from this release-readiness review:

| Validation | Observed result | Outcome |
|---|---:|---|
| Python regression suite (2026-12-23 historical snapshot) | 26 tests | Passed (current suite: 32 tests) |
| Python syntax compilation | All three updated Python files | Passed |
| Docker Compose configuration | `docker compose config -q` | Passed |
| Initial probe dispatch | 0.0 seconds after monitor start in the observed run | Within 5-second target |
| Delayed startup | HTTP 503 probes remained `starting`; later HTTP 200 became healthy | Passed |
| Never-ready detection | 27.0 seconds from first failed probe | Within 30-second target |
| Recovery | Healthy state, failure count reset, `recovered` event | Passed |
| Post-recovery failure | Unhealthy after 9.01 seconds | Passed |
| Restored environment | All four containers reported healthy | Passed |

The recorded historical measurements are not a substitute for re-running
scenarios in the target environment. Final runtime startup and endpoint checks
from this pass observed all four containers healthy and the monitor metrics/status
endpoints responsive.

GitHub Actions run
[51436696985](https://github.com/Attrivishal/server-health-check/actions/runs/51436696985),
triggered by commit `0debe31` on `main`, completed successfully. The
`unit-tests`, `compose-smoke`, `scenario-smoke`, and `terraform-validation`
jobs passed. This verifies the workflow on GitHub-hosted runners; future
workflow or dependency changes require a new run.

---

## 11. Continuous Integration

The repository includes a GitHub Actions workflow at:

```text
.github/workflows/tests.yml
```

The workflow runs Python unit tests, Compose smoke build/start checks,
bounded scenario smoke tests, and Terraform validation on pushes and pull
requests using Python 3.12 and GitHub-hosted runners.

---

## 12. Running the Project Locally

### Requirements

- Docker Desktop with Docker Compose.
- Python 3.12 or a compatible Python 3 version for local unit tests.
- Git.

### Step 1: Clone the repository

```bash
git clone <repository-url>
cd server-health-check
```

### Step 2: Validate Compose configuration

```bash
docker compose config -q
```

### Step 3: Build and start the services

```bash
docker compose up --build -d
```

### Step 4: Check container status

```bash
docker compose ps
```

Expected services:

| Service | Expected status |
|---|---|
| `monitor` | Up, healthy |
| `web` | Up, healthy |
| `redis` | Up, healthy |
| `slowweb` | Up, healthy after its configured startup period |

### Step 5: Test the Nginx endpoint

From the host machine:

```bash
curl -I http://localhost:8081
```

Expected response includes:

```text
HTTP/1.1 200 OK
```

The monitor uses Compose service names such as `web`, `redis`, and `slowweb` for internal communication. Do not replace these with `localhost`; inside the monitor container, `localhost` refers to the monitor container itself.

### Step 6: Inspect monitoring logs

```bash
docker compose logs --tail=50 monitor
tail -n 20 logs/monitor.jsonl
```

### Step 7: Run unit tests

```bash
python3 -m py_compile src/health_monitor.py test_support/delayed_server.py tests/test_monitor.py
python3 -m unittest discover -s tests -v
```

### Step 8: Inspect resource usage

```bash
docker stats --no-stream
```

### Step 9: Stop the environment

```bash
docker compose down
```

This stops and removes the Compose containers and default network. The
`monitor-log` and `monitor-data` named volumes remain unless removed explicitly
with `docker compose down -v`.

---

## 13. Repository Structure

```text
server-health-check/
├── .github/
│   └── workflows/
│       └── tests.yml
├── config/
│   ├── service.txt
│   ├── services.json
│   ├── thresholds.json
│   └── thresholds.txt
├── evidence/
│   └── experiment logs, measurements, and validation reports
├── logs/
│   └── .gitkeep
├── src/
│   ├── __init__.py
│   └── health_monitor.py
├── test_support/
│   └── delayed_server.py
├── tests/
│   └── test_monitor.py
├── .dockerignore
├── .gitignore
├── Dockerfile
├── compose.yaml
├── checkup.sh
├── install.sh
├── APPLY_TO_REPOSITORY.md
├── TESTING_SCENARIOS.md
└── README.md
```

Runtime-generated JSONL logs are excluded from Git by the project configuration; the `.gitkeep` file preserves the logs directory. Local IDE metadata and virtual environments are development-environment files and should not be included in a clean source deliverable.

---

## 14. Key Engineering Decisions

### Why HTTP and TCP checks?

HTTP checks verify that an endpoint returns the configured status. TCP checks verify that a connection can be established to a host and port. These two methods cover common service interfaces without adding external Python dependencies.

A successful TCP connection does not prove that the application protocol or service functionality is working correctly.

### Why per-service startup grace periods?

Services do not necessarily become ready at the same time as their containers start. A configurable grace period prevents temporary initial failures from being classified as an outage before the service has had a reasonable opportunity to become ready.

The grace period is per service because different dependencies can have different startup characteristics. It is applied only until the service has first become healthy.

### Why track whether a service has ever been healthy?

Initial startup failure and failure after successful operation are different situations. The `ever_healthy` flag allows the monitor to apply startup grace only to initial readiness. Once a service has been healthy, subsequent failures are evaluated using the ordinary failure threshold.

### Why consecutive-failure thresholds?

A single failed request can be transient. The monitor therefore uses a configurable number of consecutive failures before declaring a service unhealthy. This reduces sensitivity to isolated failures, while the selected check interval and threshold determine the resulting detection time.

### Why concurrent monitoring?

Dispatching checks concurrently prevents a slow or timing-out service from delaying the start of checks for later services in the configuration. Results are still evaluated and logged per service. The worker count is bounded by the number of configured services.

### Why a degraded state?

Availability and performance are different measurements. A service can return a successful response while responding too slowly. The degraded state records this separately from an unavailable service.

### Why JSON Lines?

JSONL allows each monitoring result to be stored as an independent structured record. It is append-friendly, easy to inspect using command-line tools, and can be processed by external log systems.

### Why Docker resource limits?

The monitor runs under explicit CPU and memory constraints. This permits resource consumption to be observed under the configured workload and reduces the risk of unrestricted resource use in the container environment.

---

## 15. Current Limitations

The current implementation has a deliberately limited scope:

- HTTP checks validate the expected status code; they do not validate response-body contents.
- TCP checks validate connection establishment; they do not execute application-level commands or transactions.
- Per-service state is held in memory and resets when the monitor restarts.
- Alert delivery currently supports one configurable webhook channel with
  per-service/per-event cooldowns. Email, Slack, and PagerDuty adapters are not
  included.
- Prometheus-compatible metrics are available on the dedicated metrics port;
  Grafana and an external Prometheus deployment are not included.
- JSONL log rotation, retention management, and centralized log collection are not implemented.
- The `/control` endpoint on the delayed test server is unauthenticated and
  test-only; the standalone server defaults it disabled, while the Compose test
  stack enables it intentionally and publishes no slowweb host port.
- The Compose environment is a local test setup, not a cloud deployment.
- The GitHub Actions workflow has unit and Compose smoke jobs, but GitHub-hosted
  execution was not available for this pass. Docker failure/recovery scenario
  automation is also separate from the Compose smoke job.
- The original Bash host checker is separate from the Python monitor and is not covered by the Python unit-test suite.
- Runtime timing can vary with host scheduling, container resource availability, endpoint response time, and network conditions.

---

## 16. Future Improvements

Potential improvements should be driven by operational requirements and measured limitations.

| Area | Possible improvement |
|---|---|
| Monitoring scalability | Add configurable worker limits and evaluate behaviour with larger service inventories. |
| Configuration | Expand boundary-case validation and configuration reload support. |
| Testing | Automate Docker Compose failure and recovery scenarios in CI. |
| Observability | Expose metrics in a Prometheus-compatible format. |
| Visualization | Build Grafana dashboards for service health and response latency. |
| Alerting | Add notification delivery for sustained service failures. |
| Logging | Implement log rotation and retention policies. |
| Security | Restrict test-control endpoints and add container image scanning. |
| Deployment | Deploy the monitoring stack to a cloud environment. |
| Reliability | Evaluate behaviour under load and during monitor restarts. |

These are potential future directions, not capabilities currently implemented.

---

## 17. Quick Command Reference

```bash
# Validate Compose configuration
docker compose config -q

# Build and start the environment
docker compose up --build -d

# Rebuild and recreate containers after source/configuration changes
docker compose up -d --build --force-recreate

# Check running containers
docker compose ps

# Follow monitor logs
docker compose logs -f monitor

# Inspect persistent monitoring output
docker compose exec monitor tail -f /var/log/server-health-check/monitor.jsonl

# Run Python syntax checks
python3 -m py_compile src/health_monitor.py test_support/delayed_server.py tests/test_monitor.py

# Run Python unit tests
python3 -m unittest discover -s tests -v

# View container resource consumption
docker stats --no-stream

# Stop the environment
docker compose down
```

---

## Project Summary

Server Health Check combines a legacy Linux Bash checker with a Python-based Docker Compose monitoring implementation. The container monitor performs concurrent HTTP and TCP checks, evaluates response latency, applies configurable per-service startup grace periods, tracks initial readiness, detects sustained failures, and records recovery and subsequent failure transitions.

The implementation is supported by Python regression tests and Docker-based experiments covering initial check timing, delayed startup, permanently unavailable services, recovery, and failure after recovery. The project emphasizes measurable service-health behaviour in a controlled local environment while documenting the limits of its current checks and deployment scope.

## Foundation observability and local status

The monitor exposes Prometheus-compatible text metrics on a dedicated port
(default `9090`) and a read-only status page/API on a separate port (default
`8088`). These ports are intentionally separate from the monitored web service.
The status API is `http://localhost:8088/api/status`; the minimal page is
`http://localhost:8088/`.

Metrics include monitor uptime/check cycles, checks by service/status,
consecutive failures, probe latency, and state transitions. SQLite persists
check history and transitions at `/var/lib/server-health-check/history.sqlite3`
inside the monitor container. The Compose `monitor-data` volume survives
container recreation. History is pruned using `HISTORY_RETENTION_DAYS` (default
30, maximum 3650).

Set `ALERT_WEBHOOK_URL` to a webhook HTTPS URL to receive structured JSON
incident/recovery notifications. `ALERT_COOLDOWN_SECONDS` (default 300) limits
duplicate per-service/per-event deliveries. Secrets must be supplied through
environment/secret tooling and must not be committed.

## State semantics

Persistent probe statuses are `starting`, `healthy`, `suspect`, `unhealthy`, and
`degraded`. `starting` suppresses failures during initial startup grace;
`suspect` means failures are below the sustained-failure threshold; `unhealthy`
means the threshold was reached; `degraded` means the probe succeeded but latency
exceeded the configured objective. `ready` and `recovered` are transition events,
not persistent statuses: `ready` is first successful availability, while
`recovered` follows a suspect/unhealthy/degraded state. Startup grace is not
re-enabled after a service has recovered.

## Compose port and endpoint configuration

The monitored Nginx host port defaults to `8081` and can be overridden:

```bash
WEB_HOST_PORT=18081 docker compose up -d
```

The slowweb service always listens on container port `8081`; this is independent
of `WEB_HOST_PORT`. Metrics/status host ports are separately configurable with
`METRICS_HOST_PORT` and `STATUS_HOST_PORT` (defaults 9090 and 8088). The
container-side dedicated ports may be changed with `METRICS_PORT` and
`STATUS_PORT`, but when overridden Compose mappings must use matching values.

The status and metrics listeners are local/container-network endpoints with
optional HTTP Basic Auth (`STATUS_AUTH_USER`/`STATUS_AUTH_PASSWORD` and
`METRICS_AUTH_USER`/`METRICS_AUTH_PASSWORD`). Local Compose defaults to no auth,
while cloud `DATABASE_URL` mode fails fast unless `STATUS_AUTH_USER` and
`STATUS_AUTH_PASSWORD` are set. Do not expose them to untrusted networks without
stronger auth/TLS (e.g., managed IdP/OIDC). The slowweb `POST /control` endpoint
is test-only. The standalone test server
defaults `TEST_CONTROL_ENABLED=false` outside Compose. The repository Compose
test stack intentionally sets `TEST_CONTROL_ENABLED=true` for scenario automation;
slowweb has no published host port in the Compose file. Do not add this endpoint
or enable test control in production monitor images/deployments.

Webhook delivery is an in-process best-effort hook: there is no durable retry
queue or redelivery guarantee. Publish or firewall status/metrics listeners only
in a trusted network context; Basic Auth is optional locally and `STATUS_AUTH_*`
is required in cloud `DATABASE_URL` mode.

## Enterprise/scale roadmap

Authentication/authorization, HA, Kubernetes, multi-region probes, centralized
logging, and secret-manager integration are not implemented as partial enterprise
features. They require dedicated security and deployment validation and should
be planned separately.

## AWS: planned later

AWS/us-east-1 is reserved as a future provider target, and Terraform files under
`infra/aws` are reference/local-validation work only. They are not evidence of
AWS deployment or cloud readiness. No AWS resource creation, assume-role operation,
DNS/TLS change, or live AWS URL was performed.

Only planning ranges should be used: Fargate roughly \$10-30/month, RDS
db.t3.micro roughly \$15-25/month, ALB roughly \$20-25/month plus usage;
logs, storage, ECR, secrets, and transfer vary. These are not quotes or invoices.

Future AWS deployment would require a verified non-root identity, remote encrypted
state, explicit approval, and (for public HTTPS) DNS and ACM. Cleanup and rollback
documentation must be validated before deployment.
