# Server Health Check

A service-health monitoring project with two separate implementations:

1. **Linux host monitoring** — the original Bash-based checker (`checkup.sh` and `install.sh`).
2. **Container service monitoring** — a Python-based monitor that runs in Docker Compose and checks configured HTTP and TCP endpoints.

The current development work focuses on the container implementation. It monitors services, evaluates their availability and response latency, records state changes, and provides a repeatable environment for failure and recovery testing.

This project focuses on practical infrastructure monitoring and reliability experiments. It is not a complete observability platform, production alerting system, or replacement for dedicated host-monitoring agents.

---

## 1. Project Overview

### The problem

A service can be running while the application it provides is unavailable or responding too slowly. Simply checking whether a process exists does not necessarily tell us whether users can successfully access that service.

A useful health-monitoring system should be able to:

- Check whether a service is reachable.
- Verify the expected response from an HTTP endpoint.
- Check whether a TCP connection can be established.
- Measure response latency.
- Identify slow but successful responses.
- Distinguish temporary failures from sustained failures.
- Recognize when a previously failing service recovers.
- Record monitoring results for troubleshooting and analysis.
- Operate with defined CPU and memory constraints.

### Project objective

The objective is to build a lightweight monitoring system that repeatedly checks configured services and reports their operational state.

The Python monitor performs these checks, evaluates their results, and generates structured JSONL events.

Docker Compose provides a controlled environment in which different service failures, response delays, timeouts, and recovery conditions can be tested.

### What the project currently monitors

| Service | Monitoring method | Purpose |
|---|---|---|
| Nginx (`web`) | HTTP | Checks whether the web endpoint returns the expected HTTP status. |
| Redis (`redis`) | TCP | Checks whether the Redis TCP port accepts connections. |
| Slow HTTP server (`slowweb`) | HTTP | Tests response latency, degraded states, and timeout handling. |

The delayed HTTP server is a controlled test dependency. It allows response delays to be introduced without relying on an external service.

---

## 2. Project Architecture

The project has two distinct monitoring paths.

### A. Original Linux host-monitoring implementation

The original implementation uses Bash scripts to inspect Linux host services and system resources.

Main files:

- `checkup.sh`
- `install.sh`
- `config/service.txt`
- `config/thresholds.txt`

This implementation was the starting point of the repository.

It is Linux-oriented and relies on Linux-specific utilities and service-management commands. It is separate from the newer Python container monitor.

### B. Python container-monitoring implementation

The newer implementation uses Python and Docker Compose to monitor services running inside a container network.

Main components:

- Python monitoring application.
- JSON-based service configuration.
- JSON-based monitoring thresholds.
- Docker image.
- Docker Compose environment.
- Nginx service.
- Redis service.
- Delayed HTTP test server.
- Python unit tests.
- GitHub Actions test workflow.

### High-level architecture

```mermaid
flowchart TB
    Operator["Developer / Operator"]

    subgraph Compose["Docker Compose Environment"]
        Monitor["Python Health Monitor"]

        subgraph Targets["Monitored Services"]
            Web["Nginx - HTTP"]
            Redis["Redis - TCP"]
            SlowWeb["Delayed Python HTTP Server"]
        end

        Monitor -->|"HTTP GET /"| Web
        Monitor -->|"TCP connection :6379"| Redis
        Monitor -->|"HTTP GET /slow"| SlowWeb
    end

    Config["services.json"]
    Thresholds["thresholds.json"]

    Config --> Monitor
    Thresholds --> Monitor

    Monitor -->|"JSONL events"| DockerLogs["Docker Container Logs"]
    Monitor -->|"Append events"| LogFile["logs/monitor.jsonl"]
    Monitor -->|"Update heartbeat"| Heartbeat["Heartbeat File"]

    Heartbeat --> DockerHealth["Docker Health Check"]

    Operator -->|"Docker Compose commands"| Compose
```

### Architecture responsibilities

| Component | Responsibility |
|---|---|
| Python Monitor | Performs service checks, measures latency, evaluates states, and records monitoring events. |
| Service Configuration | Defines monitored services, endpoints, check types, and latency objectives. |
| Threshold Configuration | Defines monitoring frequency, request timeout, and consecutive-failure threshold. |
| Dockerfile | Builds the monitor image and configures its runtime environment. |
| Docker Compose | Creates the monitoring environment and starts the monitor and its dependencies. |
| Nginx | Provides an HTTP service for availability testing. |
| Redis | Provides a TCP service for connection testing. |
| Delayed HTTP Server | Introduces controllable response delays for performance and timeout experiments. |
| Unit Tests | Validate configuration handling, network checks, and monitoring-state behavior. |
| GitHub Actions | Executes the Python unit-test suite automatically. |
| Evidence Directory | Stores experiment data, observations, and test results. |

---

## 3. How the Monitoring System Works

The monitoring application follows a repeated monitoring cycle.

### Execution flow

```mermaid
flowchart TD
    A["Start Monitor"] --> B["Load services.json"]
    B --> C["Load thresholds.json"]
    C --> D["Initialize Monitoring State"]
    D --> E["Start Monitoring Cycle"]

    E --> F["Select Next Service"]
    F --> G{"Check Type?"}

    G -->|"HTTP"| H["Send HTTP Request"]
    G -->|"TCP"| I["Attempt TCP Connection"]

    H --> J["Measure Response Latency"]
    I --> J

    J --> K["Evaluate Availability"]
    K --> L{"Check Successful?"}

    L -->|"No"| M["Increment Failure Counter"]
    L -->|"Yes"| N{"Latency Within Objective?"}

    N -->|"Yes"| O["Healthy"]
    N -->|"No"| P["Degraded"]

    M --> Q{"Failure Threshold Reached?"}
    Q -->|"No"| R["Suspect"]
    Q -->|"Yes"| S["Unhealthy"]

    O --> T["Write JSONL Event"]
    P --> T
    R --> T
    S --> T

    T --> U{"More Services?"}
    U -->|"Yes"| F
    U -->|"No"| V["Update Heartbeat"]
    V --> W["Wait Remaining Interval"]
    W --> E
```

### Step-by-step execution

1. The monitor starts inside its Docker container.
2. It loads the monitored services from `config/services.json`.
3. It loads monitoring thresholds from `config/thresholds.json`.
4. It initializes the monitoring state for each configured service.
5. It checks each service in configuration order.
6. HTTP checks send requests to the configured URL.
7. TCP checks attempt to establish a socket connection.
8. The monitor measures the duration of each check.
9. The result is evaluated against availability and latency criteria.
10. The service state and consecutive-failure counter are updated.
11. A structured JSONL event is written.
12. The monitor updates its heartbeat after completing the cycle.
13. It waits for the remaining configured interval and starts another cycle.

The current implementation performs checks sequentially rather than concurrently.

---

## 4. Monitoring Methods

### HTTP health checks

HTTP checks verify that a configured endpoint returns the expected HTTP status code.

Current monitored endpoint:

```text
http://web:80/
```

Expected response:

```text
HTTP 200
```

The monitor records:

- Service name.
- HTTP status.
- Request latency.
- Monitoring state.
- Consecutive failures.
- Result details.
- Timestamp.

A successful HTTP response does not automatically mean the service is healthy. Its measured latency is also evaluated.

### TCP health checks

TCP checks verify whether a connection can be established to a configured hostname and port.

Current monitored endpoint:

```text
Host: redis
Port: 6379
```

The monitor attempts a TCP connection and measures the time required.

A successful connection indicates that the TCP endpoint is reachable. It does not verify Redis authentication, Redis commands, or application-level functionality.

### Response latency monitoring

Every check measures its execution time.

For example:

| Response latency | Expected interpretation |
|---|---|
| 100 ms | Healthy |
| 450 ms | Healthy for the current Nginx endpoint |
| 1,700 ms | Degraded if the objective is 1,500 ms |
| Request timeout | Failed check |

Latency objectives are configured separately for each service.

---

## 5. Service State Management

The monitoring application uses five states.

| State | Meaning |
|---|---|
| `unknown` | The monitor has not evaluated the service yet in the current process. |
| `healthy` | The check succeeded and latency is within the configured objective. |
| `degraded` | The check succeeded, but response latency exceeded its objective. |
| `suspect` | A check failed, but the consecutive-failure threshold has not been reached. |
| `unhealthy` | The configured number of consecutive checks failed. |

### Failure handling

The monitor does not immediately classify a service as unhealthy after one failed check.

The current configuration requires two consecutive failures.

Example:

```text
First failed check
        |
        v
     SUSPECT
        |
        v
Second failed check
        |
        v
    UNHEALTHY
```

This helps avoid treating one transient failure as a sustained outage.

### Recovery handling

When a successful check occurs, the consecutive-failure counter is reset to zero.

If a previously suspect or unhealthy service returns to a successful response within its latency objective, it transitions to `healthy`.

The monitor records a separate `recovered` event.

### Degraded state

A service can return HTTP 200 and still perform poorly.

For example:

```text
Expected status: 200
Actual status:   200
Latency:         1,708 ms
Latency target:  1,500 ms
```

The monitor classifies this result as:

```text
degraded
```

A slow successful response does not increment the consecutive-failure counter.

### State transition diagram

```mermaid
stateDiagram-v2
    [*] --> unknown

    unknown --> healthy: Successful check
    unknown --> degraded: Slow successful check
    unknown --> suspect: Failed check

    healthy --> degraded: Latency exceeds objective
    degraded --> healthy: Latency returns within objective

    healthy --> suspect: Failed check
    degraded --> suspect: Failed check

    suspect --> unhealthy: Failure threshold reached
    suspect --> healthy: Successful check / recovered

    unhealthy --> healthy: Successful check / recovered
    unhealthy --> unhealthy: Additional failed check
```

The state is maintained in memory. It is not restored from previous JSONL records after a monitor restart. Therefore, the monitor begins with `unknown` states after restarting and establishes the current states through new checks.

---

## 6. Configuration Management

The Python monitor uses two JSON configuration files.

### A. `config/services.json`

This file defines the services being monitored.

Current configuration:

```json
{
  "services": [
    {
      "name": "web",
      "type": "http",
      "url": "http://web:80/",
      "expected_status": 200,
      "max_latency_ms": 1500
    },
    {
      "name": "redis",
      "type": "tcp",
      "host": "redis",
      "port": 6379,
      "max_latency_ms": 500
    },
    {
      "name": "slowweb",
      "type": "http",
      "url": "http://slowweb:8081/slow",
      "expected_status": 200,
      "max_latency_ms": 1500
    }
  ]
}
```

Supported check types:

- `http`
- `tcp`

HTTP configuration includes:

| Field | Description |
|---|---|
| `name` | Unique service identifier. |
| `type` | HTTP check type. |
| `url` | HTTP or HTTPS endpoint. |
| `expected_status` | Expected HTTP response status. |
| `max_latency_ms` | Maximum acceptable response latency. |

TCP configuration includes:

| Field | Description |
|---|---|
| `name` | Unique service identifier. |
| `type` | TCP check type. |
| `host` | Hostname or IP address. |
| `port` | TCP port. |
| `max_latency_ms` | Maximum acceptable connection latency. |

The configuration loader validates service definitions, supported check types, endpoint information, service names, ports, and latency values.

### B. `config/thresholds.json`

This file defines global monitoring thresholds.

Current configuration:

```json
{
  "check_interval_seconds": 10,
  "timeout_seconds": 2,
  "max_consecutive_failures": 2
}
```

| Setting | Current value | Purpose |
|---|---:|---|
| `check_interval_seconds` | 10 seconds | Target interval between monitoring cycles. |
| `timeout_seconds` | 2 seconds | Timeout for an individual request or TCP connection attempt. |
| `max_consecutive_failures` | 2 | Failed checks required before the service becomes unhealthy. |

These values represent the current experimental configuration. They are not universal production defaults.

---

## 7. Logging and Observability

The monitor produces structured JSON Lines logs.

Each line represents one independent JSON event.

### Main event types

| Event | Purpose |
|---|---|
| `monitor_started` | Records monitor startup and configured services. |
| `service_check` | Records individual monitoring results. |
| `degraded` | Records entry into the degraded state. |
| `unhealthy` | Records entry into the unhealthy state. |
| `recovered` | Records recovery to a healthy state. |
| `monitor_stopped` | Records graceful shutdown. |

The `suspect` state is recorded in the `service_check` event. It is not emitted as a separate state-transition event in the current implementation.

### Example monitoring event

```json
{
  "consecutive_failures": 0,
  "detail": "HTTP 200; expected 200",
  "event": "service_check",
  "latency_ms": 9.2,
  "service": "web",
  "status": "healthy",
  "timestamp": "2026-11-28T19:21:57+00:00"
}
```

### Log destinations

The monitor writes events to two locations:

1. Standard output, which can be accessed through Docker logs.
2. A persistent host-mounted JSONL file.

Log file:

```text
logs/monitor.jsonl
```

The file is opened in append mode and flushed after each event.

### Useful log commands

Follow container logs:

```bash
docker compose logs -f monitor
```

Inspect the JSONL file:

```bash
tail -n 20 logs/monitor.jsonl
```

Filter events for Nginx:

```bash
grep '"service": "web"' logs/monitor.jsonl | tail -n 20
```

Find unhealthy transitions:

```bash
grep '"event": "unhealthy"' logs/monitor.jsonl
```

Find recovery events:

```bash
grep '"event": "recovered"' logs/monitor.jsonl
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

The monitor container has the following configured limits:

| Resource | Limit |
|---|---:|
| Memory | 128 MiB |
| CPU | 0.50 CPU |
| Runtime user | 10001:10001 |
| Restart policy | `unless-stopped` |

These values are configured limits, not measurements of actual consumption.

Actual CPU and memory consumption depends on the number of targets, monitoring interval, response times, and host environment.

Check resource usage:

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

The monitor updates a heartbeat file after completing a monitoring cycle.

```text
/tmp/monitor-heartbeat
```

Docker checks whether this heartbeat exists and has been updated within the configured time window.

This is a monitor-process liveness check. It is not the same as the health state of the monitored services.

A Docker container marked unhealthy by its health check is not automatically restarted by the Compose restart policy alone. The `unless-stopped` policy handles process/container exits; it is not a health-based remediation controller.

### Service health versus container health

These are separate concepts:

- **Application service health:** calculated by the Python monitor for Nginx, Redis, and slowweb.
- **Monitor container health:** determined by the heartbeat-based Docker health check.
- **Nginx container health:** determined by its own HTTP health check.
- **Redis container health:** determined by `redis-cli ping`.

---

## 9. Slow Dependency Testing

The project includes a small Python HTTP server:

```text
test_support/delayed_server.py
```

It is used to simulate a service that responds slowly.

The delay is controlled through the Compose environment variable:

```yaml
RESPONSE_DELAY_SECONDS: "0.2"
```

Normal response delay:

```text
0.2 seconds
```

The server exposes:

```text
/slow
/healthz
```

The monitor checks `/slow`.

### Experiment A: Slow successful response

Set the response delay to:

```text
1.7 seconds
```

The configured latency objective is:

```text
1,500 ms
```

The request timeout is:

```text
2 seconds
```

Expected behavior:

- The HTTP request succeeds.
- The response status is 200.
- Measured latency exceeds 1,500 ms.
- The monitor classifies the service as degraded.
- The consecutive-failure counter remains zero.

### Experiment B: Request timeout

Set the response delay to:

```text
2.5 seconds
```

The request timeout remains two seconds.

Expected behavior:

- The HTTP request times out.
- The result is classified as a failed check.
- The first consecutive failure results in suspect.
- The second consecutive failure results in unhealthy.

### Experiment C: Recovery

Restore the normal response delay:

```text
0.2 seconds
```

Expected behavior:

- The HTTP request succeeds.
- The failure counter resets.
- The monitor returns the service to healthy.
- A recovered event is recorded.

These experiments demonstrate the distinction between availability failures and latency degradation.

---

## 10. Testing Strategy

The project uses unit tests and manual container-level experiments.

### A. Python unit tests

Run:

```bash
python3 -m unittest discover -s tests -v
```

The current suite contains nine tests covering:

| Test area | Behavior |
|---|---|
| Configuration | Loads HTTP and TCP services and thresholds. |
| Configuration | Rejects unsupported check types. |
| HTTP | Accepts the expected HTTP status. |
| TCP | Connects to a listening TCP socket. |
| TCP | Reports a refused connection. |
| State management | First failure becomes suspect. |
| State management | Second consecutive failure becomes unhealthy. |
| Recovery | Successful check after failure triggers recovery. |
| Latency | Slow successful response becomes degraded. |

The unit tests use Python's standard library and do not require the Docker Compose environment.

### B. Container integration experiments

The following scenarios have been tested and documented in `evidence/`:

1. Baseline service availability.
2. Nginx service outage and recovery.
3. Redis connection failure and recovery.
4. Slow successful HTTP response.
5. HTTP request timeout.
6. Recovery after restoring normal response latency.
7. Monitoring interval comparison.
8. Resource sampling at different check frequencies.
9. Controlled monitor process failure and automatic Docker restart.

The recorded timings are observations from manual experiments. They are not guaranteed service-level objectives.

### C. Docker restart experiment

The monitor's `unless-stopped` restart policy was tested using a temporary Compose override.

The test process waited five seconds and exited with status code 42.

Docker inspection reported:

```text
RestartPolicy=unless-stopped
RestartCount=1
```

This demonstrated that Docker restarted the exited process.

The original monitor configuration was then restored. The monitor returned to healthy, and its host-mounted log file remained available.

The experiment is documented in:

```text
evidence/monitor-restart-results.md
```

### D. Continuous integration

The repository includes:

```text
.github/workflows/tests.yml
```

The GitHub Actions workflow runs the Python unit tests on pushes and pull requests using Python 3.12.

The current workflow does not build the Docker image or run the Compose failure experiments.

---

## 11. Running the Project Locally

### Requirements

- Docker Desktop.
- Docker Compose.
- Python 3.12 or a compatible Python 3 version for local unit tests.
- Git.

### Step 1: Clone the repository

```bash
git clone <repository-url>
cd server-health-check
```

### Step 2: Validate Docker Compose configuration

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
| monitor | Up, healthy |
| web | Up, healthy |
| redis | Up, healthy |
| slowweb | Up |

### Step 5: Test the Nginx endpoint

From the host machine:

```bash
curl -I http://localhost:8080
```

Expected response:

```text
HTTP/1.1 200 OK
```

The monitor uses Compose service names such as `web`, `redis`, and `slowweb` for internal communication. Do not replace these with `localhost`, because inside the monitor container, `localhost` refers to the monitor container itself.

### Step 6: Inspect monitoring logs

```bash
docker compose logs --tail=50 monitor
```

Inspect the persistent JSONL log:

```bash
tail -n 20 logs/monitor.jsonl
```

### Step 7: Run unit tests

```bash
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

This stops and removes the Compose containers and default network.

The host-mounted `logs/` directory remains on disk.

---

## 12. Repository Structure

```text
server-health-check/
│
├── .github/
│   └── workflows/
│       └── tests.yml
│
├── config/
│   ├── service.txt
│   ├── services.json
│   ├── thresholds.json
│   └── thresholds.txt
│
├── evidence/
│   ├── compose-before-slow-test.yaml
│   ├── detection-10s.txt
│   ├── detection-1s.txt
│   ├── detection-1s-results.md
│   ├── detection-comparison.md
│   ├── failure-test-results.md
│   ├── frequency-comparison.md
│   ├── high-frequency-results.md
│   ├── monitor-restart-results.md
│   ├── repeatability-1s-results.md
│   ├── repeatability-10s-results.md
│   ├── resource-baseline.md
│   ├── resource-baseline-samples.csv
│   ├── resource-controlled-baseline.csv
│   ├── resource-high-frequency-samples.csv
│   ├── slow-response-results.md
│   ├── slow-response-timeout-results.md
│   └── slow-response-recovery-results.md
│
├── logs/
│   └── .gitkeep
│
├── src/
│   ├── __init__.py
│   └── health_monitor.py
│
├── test_support/
│   └── delayed_server.py
│
├── tests/
│   └── test_monitor.py
│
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

Runtime-generated JSONL logs are excluded from Git. The `.gitkeep` file preserves the logs directory.

---

## 13. Key Engineering Decisions

### Why HTTP and TCP checks?

HTTP checks verify that an endpoint returns the configured status. TCP checks verify that a connection can be established to a host and port.

These two methods cover common service interfaces without adding external Python dependencies.

A successful TCP connection does not prove that the application protocol or service functionality is working correctly.

### Why consecutive failure thresholds?

A single failed request can be transient.

The monitor therefore uses a configurable number of consecutive failures before declaring a service unhealthy.

This reduces sensitivity to isolated failures, but it increases the time required to detect a sustained outage.

### Why a degraded state?

Availability and performance are different measurements.

A service can return a successful response while responding too slowly.

The degraded state records this situation separately from an unavailable service.

### Why sequential monitoring?

The implementation currently performs health checks sequentially.

This keeps execution order predictable and simplifies state management.

However, a slow or timing-out service delays checks of services later in the configuration. This approach may not be suitable for a large number of services or strict detection-time requirements.

### Why JSON Lines?

JSONL allows each monitoring result to be stored as an independent structured record.

It is append-friendly, easy to inspect using command-line tools, and can be processed by external log systems.

The current implementation does not yet include centralized log collection or retention management.

### Why Docker resource limits?

The monitor runs under explicit CPU and memory constraints.

This makes it possible to observe its resource consumption and compare behavior under different monitoring intervals.

The limits also prevent the monitor from having unrestricted access to host resources within the configured container runtime constraints.

---

## 14. Current Limitations

The current implementation has a deliberately limited scope.

- Health checks are sequential, not concurrent.
- Only HTTP status and TCP connection establishment are checked.
- HTTP response bodies are not validated.
- Redis commands and authentication are not tested.
- Database queries and application-level transactions are not tested.
- TLS certificate details are not separately evaluated.
- Per-service state is stored in memory and resets when the monitor restarts.
- There is no email, Slack, PagerDuty, or other alert delivery.
- There is no Prometheus metrics endpoint or Grafana dashboard.
- JSONL log rotation and retention are not implemented.
- The Compose environment is a local test setup, not a cloud deployment.
- The CI workflow runs unit tests but does not run the full container failure experiments.
- The original Bash host checker is separate from the Python monitor and is not covered by the Python unit-test suite.

---

## 15. Future Improvements

Potential improvements should be driven by actual operational requirements and measured limitations.

| Area | Possible improvement |
|---|---|
| Monitoring performance | Add concurrent health checks and compare against the sequential baseline. |
| Configuration | Expand validation and boundary-case test coverage. |
| Testing | Automate Docker Compose failure and recovery scenarios. |
| Observability | Expose metrics in a Prometheus-compatible format. |
| Visualization | Build Grafana dashboards for service health and response latency. |
| Alerting | Add notification delivery for sustained service failures. |
| Logging | Implement log rotation and retention policies. |
| Security | Add container image scanning and tighter network permissions. |
| Deployment | Deploy the monitoring stack to a cloud environment. |
| Reliability | Evaluate behavior with a larger service inventory and controlled load. |

These are potential future directions, not capabilities currently implemented.

---

## 16. Quick Command Reference

```bash
# Validate Compose configuration
docker compose config -q

# Build and start the environment
docker compose up --build -d

# Check running containers
docker compose ps

# Follow monitor logs
docker compose logs -f monitor

# Inspect persistent monitoring output
tail -f logs/monitor.jsonl

# Run Python unit tests
python3 -m unittest discover -s tests -v

# View container resource consumption
docker stats --no-stream

# Stop the environment
docker compose down
```

---

## Project Summary

Server Health Check is a practical infrastructure-monitoring project that explores service availability, response latency, failure detection, and recovery behavior.

It combines a legacy Linux Bash checker with a newer Python-based container monitoring implementation.

The container implementation uses HTTP and TCP checks, configurable monitoring thresholds, consecutive-failure tracking, structured JSONL logging, Docker resource limits, and a repeatable Docker Compose test environment.

The project emphasizes understanding how monitoring systems behave when services become unavailable, respond slowly, exceed configured timeouts, and recover from failures.