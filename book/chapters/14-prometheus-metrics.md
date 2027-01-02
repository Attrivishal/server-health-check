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
