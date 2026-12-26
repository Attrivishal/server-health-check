# Observability & Synthetic Demo Guide

> **Synthetic telemetry only:** This Docker Compose observability stack is for
> local learning, fault injection, and portfolio demonstrations. It does **not**
> represent production traffic, live SLAs/SLOs, or a cloud deployment.

## Architecture

- **Base stack (`docker compose up -d --build`)**: runs `web`, `redis`,
  `slowweb`, and `monitor` only. Observability containers are **not** started
  by default.
- **Observability profile (`--profile observability`)**: adds:
  - **Prometheus** (`http://127.0.0.1:9091`) scraping `monitor:9090/metrics`
    every `5s` (`telemetry_source="synthetic"`).
  - **Grafana** (`http://127.0.0.1:3000`, default local login `admin` / `admin`
    via `GRAFANA_ADMIN_USER` / `GRAFANA_ADMIN_PASSWORD`) with a pre-provisioned
    Prometheus datasource and dashboard.

## Prometheus Metrics Contract

- `monitor_uptime_seconds` (gauge)
- `monitor_check_cycles_total` (counter)
- `monitor_checks_total{service,status}` (counter)
- `monitor_service_status{service,status}` (one-hot gauge: `1` for the active
  status, `0` for all other statuses across `unknown`, `starting`, `healthy`,
  `degraded`, `suspect`, `unhealthy`)
- `monitor_consecutive_failures{service}` (gauge)
- `monitor_probe_latency_ms_avg{service}` (gauge)
- `monitor_probe_latency_ms_p50{service}` (gauge)
- `monitor_probe_latency_ms_p95{service}` (gauge)
- `monitor_probe_latency_ms_p99{service}` (gauge)
- `monitor_probe_freshness_seconds{service}` (gauge)
- `monitor_state_transitions_total{service,event}` (counter)

Latency degradation (`degraded`) is tracked separately from availability
failure (`suspect` / `unhealthy`).

## Bounded Synthetic Demo Workflow

1. **Start the base stack + observability profile:**

   ```bash
   docker compose --profile observability up -d --build
   ```

2. **Open Prometheus and Grafana:**

   - Prometheus targets: `http://127.0.0.1:9091/targets`
   - Grafana dashboard: `http://127.0.0.1:3000` → **Server Health Check** →
     *Server Health Check - Noise-Resistant Monitor [SYNTHETIC DEMO]*

3. **Inject a `slowweb` failure:**

   ```bash
   docker compose exec -T monitor python -c 'import urllib.request; r=urllib.request.Request("http://slowweb:8081/control",data=b"{\"ready\":false}",headers={"Content-Type":"application/json"},method="POST"); urllib.request.urlopen(r,timeout=3).read()'
   ```

4. **Observe state, failure, and latency changes:**

   After ~18–25 seconds (two consecutive failed probes with a 9s interval),
   watch `slowweb` move to `suspect` then `unhealthy` (`monitor_service_status`,
   `monitor_consecutive_failures`, and `monitor_state_transitions_total`).

5. **Recover `slowweb`:**

   ```bash
   docker compose exec -T monitor python -c 'import urllib.request; r=urllib.request.Request("http://slowweb:8081/control",data=b"{\"ready\":true}",headers={"Content-Type":"application/json"},method="POST"); urllib.request.urlopen(r,timeout=3).read()'
   ```

6. **Observe recovery:**

   Confirm `slowweb` returns to `healthy`, `monitor_consecutive_failures`
   resets to `0`, and `recovered` increments in `monitor_state_transitions_total`.

7. **Tear down and remove demo volumes:**

   ```bash
   docker compose --profile observability down -v
   ```

## Evidence & Limitations

- Local Grafana/Prometheus credentials are for `127.0.0.1` demo use only.
- No screenshots or live hosted URLs are claimed in this document.
- Prometheus retention is capped at `24h` for lightweight local execution.
