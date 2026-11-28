# Server Health Check

A brownfield server-monitoring project with two execution paths:

- **Existing Linux host check:** the original `checkup.sh` and `install.sh` are retained as the legacy host-monitoring implementation.
- **Container service monitoring:** a new Python monitor checks HTTP and TCP services on a Docker Compose network, records JSON Lines events, and exposes its own process health through a Docker health check.

The container mode is deliberately separate from the legacy host script. A normal container cannot automatically inspect the Docker Desktop macOS host's `systemd`, `journal`, process table, or host network listeners. The new monitor therefore checks explicitly configured service endpoints instead of pretending to have host-level visibility.

## Container architecture

```text
Docker Compose network
  ├── web (nginx)  ── HTTP check ──┐
  ├── redis        ── TCP check ───┤
  └── monitor (Python) <───────────┘
         ├── JSON Lines to stdout (`docker compose logs`)
         ├── JSON Lines to `./logs/monitor.jsonl`
         └── heartbeat file used by Docker HEALTHCHECK
```

The monitor checks `web` and `redis` every 10 seconds. A service is marked unhealthy after two consecutive failed checks. A successful response slower than that service's `max_latency_ms` target is marked degraded. These values are initial experiment settings, not measured performance claims.

## Run with Docker Desktop

Requirements: Docker Desktop with Docker Compose v2.

```bash
docker compose up --build -d
docker compose ps
docker compose logs -f monitor
```

Open `http://localhost:8080` to confirm the sample web service is reachable.

View persisted monitoring events:

```bash
 tail -f logs/monitor.jsonl
```

Stop the environment:

```bash
docker compose down
```

## Configuration

- `config/services.json` defines each HTTP or TCP target and its latency objective.
- `config/thresholds.json` defines the check interval, network timeout, and consecutive-failure threshold.

The monitor validates configuration at startup and exits with a clear error if a required field is invalid.

## Initial resource constraints

The monitor service is configured with a 128 MB memory limit and 0.50 CPU limit in `compose.yaml`. These are starting constraints for controlled experiments. Confirm the effective limits in Docker Desktop and record actual observations before making performance claims.

## Automated tests

The configuration and state-transition tests use only the Python standard library:

```bash
python3 -m unittest discover -s tests -v
```

## Scope and limitations

- This first container iteration monitors configured service endpoints; it does not inspect macOS host metrics or Docker daemon internals.
- `nginx` and `redis` are representative test dependencies, not a production application stack.
- Service checks are sequential. The measured detection and recovery times must be validated experimentally.
- The original Bash host monitor remains in the repository and is not silently run inside the container.

## Original Linux host implementation

The original `checkup.sh`, `install.sh`, and text configuration files remain available for the Linux/WSL2 host-monitoring path. Their existing configuration and installer inconsistencies are recorded as brownfield issues for a later remediation pass.

See [TESTING_SCENARIOS.md](TESTING_SCENARIOS.md) for repeatable failure/recovery checks and resource-limit verification.
