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
