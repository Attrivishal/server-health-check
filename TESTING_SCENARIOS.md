
# Docker Compose Testing Scenarios

This document describes how to validate the Python container health monitor using the local Docker Compose environment.

The scenarios cover baseline availability, independent monitor startup, delayed service readiness, permanently unavailable services, recovery, post-recovery failures, and resource constraints.

## 1. Prerequisites

Requirements:

- Docker Desktop running.
- Docker Compose available.
- Python 3.12 or a compatible Python 3 version for local unit tests.
- Project dependencies and configuration available.

Validate the Compose configuration:

```bash
docker compose config -q
```

Build and start the environment:

```bash
docker compose up -d --build
```

Inspect the containers:

```bash
docker compose ps
```

The environment contains four services:

| Service | Purpose |
|---|---|
| `monitor` | Python health-monitoring application |
| `web` | Nginx HTTP endpoint |
| `redis` | Redis TCP endpoint |
| `slowweb` | Controllable HTTP test server |

The standalone delayed test server and repository Compose test stack default test
control off (`TEST_CONTROL_ENABLED=false`). The scenario smoke script explicitly
opts in (`TEST_CONTROL_ENABLED=true`) so controlled startup, never-ready,
recovery, and post-recovery scenarios can be exercised. slowweb does not publish
a host port. Do not enable test control in production.

Default local ports are: web 8081, metrics 9090, and status 8088. They can be
overridden with `WEB_HOST_PORT`, `METRICS_HOST_PORT`, and `STATUS_HOST_PORT`.
In local Compose defaults, metrics/status endpoints have no auth configured and
should remain on trusted local networks. Optional HTTP Basic Auth is supported
via `METRICS_AUTH_*` / `STATUS_AUTH_*`, and `STATUS_AUTH_*` is required when
cloud `DATABASE_URL` mode is enabled.

## 2. Run Python Regression Tests

Compile the updated Python files:

```bash
python3 -m py_compile \
  src/health_monitor.py \
  test_support/delayed_server.py \
  tests/test_monitor.py
```

Run the complete test suite:

```bash
python3 -m unittest discover -s tests -v
```

The current regression suite contains 32 tests (expanded from the historical
26-test baseline) covering configuration validation, HTTP and TCP checks,
startup grace periods, never-ready detection calculations, state transitions,
recovery, post-recovery failures, metrics (including one-hot
`monitor_service_status`), PostgreSQL pool/fail-fast seams, graceful shutdown,
persistence, alerts, and heartbeat behavior.

Expected result:

```text
Ran 32 tests

OK
```

The deterministic timing test uses simulated monotonic timestamps. Runtime timing must also be checked through the Docker experiments below.

## 3. Verify Independent Monitor Startup

The Compose configuration uses:

```yaml
depends_on:
  web:
    condition: service_started
  redis:
    condition: service_started
  slowweb:
    condition: service_started
```

This dependency configuration allows the monitor container to start after its dependency containers have started, without waiting for their health checks to pass.

Inspect the configuration:

```bash
docker compose config
```

For runtime verification, stop the monitor and slowweb containers:

```bash
docker compose stop monitor slowweb
```

Recreate both with a controlled startup delay:

```bash
SLOWWEB_STARTUP_DELAY_SECONDS=15 \
SLOWWEB_NEVER_READY=false \
docker compose up -d --force-recreate slowweb monitor
```

Inspect monitor logs:

```bash
docker compose logs --no-color --since=1m monitor
```

Verify that the monitor starts and begins its initial checks while slowweb is still unavailable.

The first check timestamps should be within five seconds of monitor startup.

## 4. Test the 15-Second Startup Grace Period

This experiment verifies that temporary initial failures do not cause a false unhealthy alert.

Configure a 15-second startup delay:

```bash
SLOWWEB_STARTUP_DELAY_SECONDS=15 \
SLOWWEB_NEVER_READY=false \
docker compose up -d --force-recreate slowweb monitor
```

Wait for the startup period and inspect the records:

```bash
sleep 22

docker compose logs --no-color --since=1m monitor \
  | grep '"service": "slowweb"'
```

Expected behaviour:

| Probe stage | Expected response | Expected monitor state |
|---|---|---|
| Initial probe | HTTP 503 | `starting` |
| During startup grace | HTTP 503 | `starting` |
| Service becomes ready | HTTP 200 | `healthy` |

Acceptance checks:

- The service's grace period is 15 seconds.
- Failed probes during the grace period do not increment the consecutive-failure count.
- No false `unhealthy` transition occurs during startup.
- The service becomes healthy when it starts responding successfully.

The exact first healthy probe time depends on the monitoring interval and the timing of the service startup.

## 5. Test a Permanently Unavailable Service

This experiment verifies detection of a service that never becomes ready.

Configure slowweb to remain unavailable:

```bash
SLOWWEB_STARTUP_DELAY_SECONDS=0 \
SLOWWEB_NEVER_READY=true \
docker compose up -d --force-recreate slowweb monitor
```

Wait for the monitoring cycles:

```bash
sleep 32
```

Inspect slowweb records:

```bash
docker compose logs --no-color --since=40s monitor \
  | grep '"service": "slowweb"'
```

Current experimental configuration:

```json
{
  "check_interval_seconds": 9,
  "timeout_seconds": 2,
  "max_consecutive_failures": 2
}
```

Expected state sequence:

| Time after first failed probe | Expected state | Consecutive failures |
|---:|---|---:|
| 0 seconds | `starting` | 0 |
| 9 seconds | `starting` | 0 |
| 18 seconds | `suspect` | 1 |
| 27 seconds | `unhealthy` | 2 |

Acceptance criterion:

The monitor must detect the never-ready service within 30 seconds of its first failed probe.

Record the actual timestamps and measured detection time. Do not substitute the expected values for observed results.

## 6. Test Service Recovery

After the never-ready experiment, force slowweb to become ready without restarting the monitor.

Execute:

```bash
docker compose exec -T monitor python -c 'import urllib.request; req=urllib.request.Request("http://slowweb:8081/control", data=b"{\"ready\":true}", headers={"Content-Type":"application/json"}, method="POST"); print(urllib.request.urlopen(req, timeout=3).read().decode())'
```

Expected response:

```json
{
  "manual_override": true,
  "message": "Service readiness updated",
  "ready": true
}
```

Wait for the next monitoring cycle:

```bash
sleep 11
```

Inspect the logs:

```bash
docker compose logs --no-color --since=30s monitor \
  | grep -E '"service": "slowweb"|"event": "recovered"'
```

Expected behaviour:

- Slowweb returns HTTP 200.
- Its state changes to `healthy`.
- The consecutive-failure count resets to zero.
- The `ever_healthy` field becomes true.
- The monitor emits a `recovered` event.
- The monitor process does not need to restart.

## 7. Test Failure After Recovery

This experiment verifies that the initial startup grace period is not applied again after the service has already become healthy.

Force slowweb to become unavailable:

```bash
docker compose exec -T monitor python -c 'import urllib.request; req=urllib.request.Request("http://slowweb:8081/control", data=b"{\"ready\":false}", headers={"Content-Type":"application/json"}, method="POST"); print(urllib.request.urlopen(req, timeout=3).read().decode())'
```

Wait for two monitoring cycles:

```bash
sleep 12
```

Inspect the results:

```bash
docker compose logs --no-color --since=25s monitor \
  | grep -E '"service": "slowweb"|"event": "unhealthy"'
```

Expected behaviour:

| Probe | Expected state |
|---|---|
| First failed probe | `suspect` |
| Second failed probe | `unhealthy` |

Acceptance checks:

- `ever_healthy` remains true.
- The failure counter starts from the new failure episode.
- The service does not return to `starting`.
- The second consecutive failed probe produces an `unhealthy` transition.
- The detection time is measured from the first failed probe after recovery.

## 8. Restore the Normal Test Environment

Restore automatic readiness and remove the permanent-unavailability setting:

```bash
SLOWWEB_STARTUP_DELAY_SECONDS=0 \
SLOWWEB_NEVER_READY=false \
docker compose up -d --force-recreate slowweb
```

Wait for the next checks:

```bash
sleep 10
```

Verify container status:

```bash
docker compose ps
```

Inspect the recovery event:

```bash
docker compose logs --no-color --since=1m monitor \
  | grep -E '"service": "slowweb"|"event": "recovered"'
```

Slowweb should return to healthy operation and subsequent checks should report HTTP 200.

## 9. Verify Resource Constraints

Inspect the monitor container's configured resource limits:

```bash
CONTAINER_ID=$(docker compose ps -q monitor)

docker inspect "$CONTAINER_ID" \
  --format 'MemoryBytes={{.HostConfig.Memory}} NanoCPUs={{.HostConfig.NanoCpus}}'
```

Expected configured values:

```text
MemoryBytes=134217728 NanoCPUs=500000000
```

Inspect current resource consumption:

```bash
docker stats --no-stream
```

Configured limits are not measurements of actual resource consumption. Record observed usage separately.

## 10. Inspect Monitoring Evidence

Inspect recent JSONL records:

```bash
docker compose exec monitor tail -n 30 /var/log/server-health-check/monitor.jsonl
```

Inspect records for slowweb:

```bash
docker compose exec monitor sh -c "grep '\"service\": \"slowweb\"' /var/log/server-health-check/monitor.jsonl | tail -n 30"
```

Find unhealthy transitions:

```bash
docker compose exec monitor sh -c "grep '\"event\": \"unhealthy\"' /var/log/server-health-check/monitor.jsonl"
```

Find recovery transitions:

```bash
docker compose exec monitor sh -c "grep '\"event\": \"recovered\"' /var/log/server-health-check/monitor.jsonl"
```

Useful evidence fields include:

- `timestamp`
- `event`
- `service`
- `status`
- `latency_ms`
- `consecutive_failures`
- `startup_grace_seconds`
- `ever_healthy`
- `detail`

For repeatable experiments, preserve the command used, test configuration, relevant timestamps, and actual observed results in a separate experiment record.

## 11. Clean Up

Stop and remove the Compose containers and default network:

```bash
docker compose down
```

This command does not remove named Docker volumes. Use
`docker compose down -v` only when removal of `monitor-log` and `monitor-data`
is intentional.

## 12. Validation Record

For each experiment, record:

| Field | Description |
|---|---|
| Experiment name | Scenario being tested |
| Configuration | Relevant environment variables and thresholds |
| Start time | Time the test began |
| First failed probe | First unsuccessful service check, where applicable |
| Detection time | Time between the first failed probe and unhealthy transition |
| Recovery time | Time between restoring readiness and the recovered event |
| Final state | Observed service state |
| Evidence | Relevant log output or saved measurement file |

All reported outcomes must come from actual test observations.

The 30-second detection requirement and other acceptance criteria should be reported as passed only when the corresponding runtime evidence confirms them.
