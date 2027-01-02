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
