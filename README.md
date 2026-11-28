# Server Health Check

A lightweight server-monitoring project with two separate implementations:

1. **Container service monitoring** — a Python monitor that checks HTTP and TCP endpoints in Docker Compose.
2. **Linux host checks** — the original Bash-based `checkup.sh` and `install.sh` scripts.

The container implementation is the actively tested path. It measures service availability and response latency, records state changes, and provides a repeatable local environment for failure and recovery experiments.

> This project is a monitoring experiment, not a production observability platform or alerting system.

## Table of contents

- [Container architecture](#container-architecture)
- [Monitored services](#monitored-services)
- [Service states](#service-states)
- [Configuration](#configuration)
- [Run locally](#run-locally)
- [Logs and health checks](#logs-and-health-checks)
- [Testing](#testing)
- [Legacy Linux scripts](#legacy-linux-scripts)
- [Repository layout](#repository-layout)
- [Limitations](#limitations)

## Container architecture

```mermaid
flowchart LR
    operator[Developer or operator]

    subgraph compose[Docker Compose network]
        monitor[Python health monitor]
        web[Nginx web service]
        redis[Redis service]
        slowweb[Delayed HTTP test server]

        monitor -->|HTTP GET /| web
        monitor -->|TCP connect :6379| redis
        monitor -->|HTTP GET /slow| slowweb
    end

    operator -->|docker compose| compose
    monitor -->|JSON Lines| stdout[Container logs]
    monitor -->|Append JSON Lines| logfile[logs/monitor.jsonl]
    monitor -->|Touch every cycle| heartbeat[/tmp/monitor-heartbeat]
    heartbeat --> dockerhealth[Docker HEALTHCHECK]
```

### Component responsibilities

| Component | Responsibility |
|---|---|
| [`src/health_monitor.py`](src/health_monitor.py) | Loads configuration, performs checks, evaluates state, writes JSON Lines events, and updates the heartbeat. |
| [`config/services.json`](config/services.json) | Declares the services and their HTTP or TCP check settings. |
| [`config/thresholds.json`](config/thresholds.json) | Defines the check interval, request timeout, and consecutive-failure threshold. |
| [`Dockerfile`](Dockerfile) | Builds the monitor image and runs it as UID/GID `10001`. |
| [`compose.yaml`](compose.yaml) | Starts the monitored services and monitor with resource limits and restart policies. |
| [`test_support/delayed_server.py`](test_support/delayed_server.py) | Provides a controllable delayed HTTP response for latency experiments. |
| [`tests/test_monitor.py`](tests/test_monitor.py) | Covers configuration, network checks, and state transitions. |
| [`.github/workflows/tests.yml`](.github/workflows/tests.yml) | Runs the Python unit tests in GitHub Actions. |
| [`evidence/`](evidence/) | Stores experiment data and observations. |

## Monitored services

| Name | Check type | Address | Success condition | Latency objective |
|---|---|---|---|---|
| `web` | HTTP | `http://web:80/` | HTTP `200` | 1,500 ms |
| `redis` | TCP | `redis:6379` | TCP connection succeeds | 500 ms |
| `slowweb` | HTTP | `http://slowweb:8081/slow` | HTTP `200` | 1,500 ms |

Addresses use Docker Compose service names; `localhost` inside the monitor container refers to the monitor itself.

`slowweb` is a test dependency. Its configured response delay is `0.2` seconds and can be changed through `RESPONSE_DELAY_SECONDS` in `compose.yaml`.

## Service states

| State | Meaning |
|---|---|
| `unknown` | No check result has been evaluated yet. |
| `healthy` | The check succeeded within the latency objective. |
| `degraded` | The check succeeded, but latency exceeded the objective. |
| `suspect` | The first failed check occurred, or the failure threshold has not yet been reached. |
| `unhealthy` | The configured number of consecutive failures has been reached. |

```mermaid
stateDiagram-v2
    [*] --> unknown
    unknown --> healthy: Successful, within target
    unknown --> degraded: Successful, over target
    unknown --> suspect: First failure
    healthy --> suspect: Failure
    degraded --> suspect: Failure
    suspect --> unhealthy: Failure threshold reached
    suspect --> healthy: Success / recovered
    unhealthy --> healthy: Success / recovered
    healthy --> degraded: Slow success
    degraded --> healthy: Latency returns to target
```

Behavior details:

- A failed check increments `consecutive_failures`.
- A successful check resets `consecutive_failures` to zero.
- A successful slow response is `degraded`, but is not counted as a failure.
- The monitor emits `unhealthy` when it first reaches the unhealthy state.
- The monitor emits `recovered` after returning from `suspect`, `unhealthy`, or `degraded` to `healthy`.
- State is held in memory and resets to `unknown` when the monitor process restarts.

## Configuration

### HTTP service

```json
{
  "name": "web",
  "type": "http",
  "url": "http://web:80/",
  "expected_status": 200,
  "max_latency_ms": 1500
}
```

| Field | Required | Description |
|---|---|---|
| `name` | Yes | Unique service name used in events. |
| `type` | Yes | Must be `http`. |
| `url` | Yes | HTTP or HTTPS URL reachable from the monitor container. |
| `expected_status` | No | Expected status code; defaults to `200`. |
| `max_latency_ms` | No | Latency objective; defaults to `1000`. |

### TCP service

```json
{
  "name": "redis",
  "type": "tcp",
  "host": "redis",
  "port": 6379,
  "max_latency_ms": 500
}
```

| Field | Required | Description |
|---|---|---|
| `name` | Yes | Unique service name used in events. |
| `type` | Yes | Must be `tcp`. |
| `host` | Yes | Hostname or IP address reachable from the monitor container. |
| `port` | Yes | Port number from `1` to `65535`. |
| `max_latency_ms` | No | Latency objective; defaults to `1000`. |

The loader rejects duplicate names, unsupported types, malformed endpoints, invalid ports, invalid statuses, and non-positive latency objectives.

### Thresholds

The current [`config/thresholds.json`](config/thresholds.json) settings are:

| Setting | Value | Description |
|---|---|---|
| `check_interval_seconds` | `10` | Target interval between monitoring cycles. |
| `timeout_seconds` | `2` | Maximum individual HTTP or TCP operation time. |
| `max_consecutive_failures` | `2` | Consecutive failures required to become unhealthy. |

These are initial experiment values, not universal production defaults.

## Run locally

### Requirements

- Docker Desktop or another Docker Engine installation with Docker Compose v2
- Python 3.12 or a compatible Python 3 release for local unit tests
- Git, if working from a clone

### Start the environment

From the repository root:

```bash
docker compose config -q
docker compose up --build -d
docker compose ps
```

Open <http://localhost:8080> to confirm the Nginx service is reachable.

### Inspect the monitor

```bash
docker compose logs --tail=50 monitor
tail -n 20 logs/monitor.jsonl
```

Filter events for one service:

```bash
grep '"service": "web"' logs/monitor.jsonl | tail -n 20
```

### Stop the environment

```bash
docker compose down
```

Stopping the Compose stack does not delete `logs/monitor.jsonl`.

## Logs and health checks

### JSON Lines events

The monitor writes one JSON object per line to standard output and `logs/monitor.jsonl`. Each event includes a UTC timestamp.

| Event | Purpose |
|---|---|
| `monitor_started` | Records startup and loaded service names. |
| `service_check` | Records the result, status, latency, failure count, and detail. |
| `degraded` | Records entry into the degraded state. |
| `unhealthy` | Records entry into the unhealthy state. |
| `recovered` | Records recovery to a healthy state. |
| `monitor_stopped` | Records graceful shutdown. |

The implementation appends and flushes every record. It does not implement log rotation or retention.

### Container health

The monitor container has a Docker health check that succeeds while the heartbeat file exists and is less than 30 seconds old.

Heartbeat age is a liveness signal for the monitor process. It is separate from the HTTP, TCP, Nginx, and Redis service states.

The Compose restart policy restarts an exited container; Docker's health status alone does not add remediation behavior. The monitor runs with:

| Setting | Value |
|---|---|
| Memory limit | `128m` (134,217,728 bytes) |
| CPU quota | `0.50` CPU |
| User | `10001:10001` |
| Restart policy | `unless-stopped` |

Use `docker stats` or Docker Desktop to measure actual resource use. Configuration values are limits, not measured usage.

## Testing

### Python unit tests

```bash
python3 -m unittest discover -s tests -v
```

The suite covers nine cases:

- Loading HTTP and TCP services and thresholds
- Rejecting unsupported check types
- Accepting an expected HTTP status
- Connecting to a listening TCP socket
- Reporting a refused TCP connection
- Classifying the first failure as suspect
- Transitioning to unhealthy after the configured failure count
- Recognizing recovery
- Classifying a slow successful HTTP response as degraded

The tests use the Python standard library and do not require Docker Compose.

### Compose experiments

Follow [`TESTING_SCENARIOS.md`](TESTING_SCENARIOS.md) for controlled Redis, Nginx, slow-response, timeout, resource, and process-restart scenarios.

Before making detection-time or performance claims, record timestamps and observed values in a separate run report.

### Continuous integration

The GitHub Actions workflow runs `python3 -m unittest discover -s tests -v` on pushes and pull requests. It does not build the Docker image or run the Compose failure scenarios.

## Legacy Linux scripts

The repository retains the original host-checking path:

- [`checkup.sh`](checkup.sh) collects host information, CPU, memory, disk, services, network, and other Linux checks.
- [`install.sh`](install.sh) installs the script under `/usr/local/bin`, copies configuration, creates a log directory, and configures a cron job.
- [`config/`](config/) contains legacy text configuration as well as JSON configuration for the container monitor.

This path is separate from the Python container monitor. The container does not execute `checkup.sh` or inspect host-level systemd, process, or network state.

The Bash scripts assume a Linux host and are not covered by the current Python unit-test suite.

## Repository layout

```text
server-health-check/
├── .github/
│   └── workflows/
│       └── tests.yml
├── config/
│   ├── services.json
│   ├── thresholds.json
│   ├── service.txt
│   └── thresholds.txt
├── evidence/
├── logs/
├── src/
│   ├── __init__.py
│   └── health_monitor.py
├── test_support/
│   └── delayed_server.py
├── tests/
│   └── test_monitor.py
├── checkup.sh
├── install.sh
├── Dockerfile
├── compose.yaml
├── TESTING_SCENARIOS.md
└── README.md
```

## Limitations

- HTTP checks validate status and latency, not response body content.
- TCP checks validate connection establishment, not application protocol behavior.
- Checks run sequentially, so a slow target can delay later checks.
- State is process-local and resets on restart.
- No alert delivery is implemented.
- No metrics endpoint or centralized log integration is implemented.
- JSONL logs are not rotated or retained automatically.
- The Compose environment is for local experiments, not a high-availability deployment.
- The CI workflow does not run Docker integration scenarios.

Reasonable next steps are to automate Compose experiments, add configuration boundary tests, introduce log rotation, expose metrics, and add alert delivery only after operational requirements are defined.
