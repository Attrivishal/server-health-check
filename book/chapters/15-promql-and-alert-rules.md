# Chapter 15: PromQL and Alert Rules

Collecting metrics into Prometheus is only useful if you can query them to answer questions and evaluate conditions automatically. **PromQL (Prometheus Query Language)** lets operators filter, aggregate, and compute rates across time series, while **alert rules** evaluate PromQL expressions every few seconds to detect outages, slowdowns, and stale monitors. This chapter explains PromQL from first principles, walks through every rule in [`observability/prometheus/alerts.yml`](https://github.com/Attrivishal/server-health-check/blob/main/observability/prometheus/alerts.yml), and clarifies what Prometheus does versus what Alertmanager does in this repository.

## PromQL Fundamentals: Selectors, Vectors, and Functions

PromQL works with two core data shapes:
- **Instant vector:** The single latest value for each matching time series at the current evaluation timestamp—for example, `monitor_service_status{status="unhealthy"}`. Curly braces `{...}` are **label selectors** that filter which series match.
- **Range vector:** A window of samples over time, written with square brackets—for example, `monitor_checks_total[5m]`, which selects all samples from the last five minutes.

Because counters only grow (and reset on process restart), you pass range vectors into functions:
- **`rate(x[5m])`:** Calculates the per-second average rate of increase over `5` minutes, automatically handling counter resets.
- **`increase(x[5m])`:** Calculates the total increase over `5` minutes (for example, how many webhook deliveries failed in the last 5 minutes).
- **`sum()` / `avg()`:** Aggregate across labels (for example, `sum by (service) (...)` totals checks per service).
- **`clamp_min(x, 1e-9)`:** Ensures a denominator never equals `0` so division does not produce `NaN` when a monitor first boots (used in `slo_rules.yml`).
- **Comparisons (`== 1`, `> 30`, `> 0`):** Filter instant vectors down to series currently violating a threshold.

## Recording Rules vs. Alert Rules and `for` Clauses

In [`observability/prometheus/prometheus.yml`](https://github.com/Attrivishal/server-health-check/blob/main/observability/prometheus/prometheus.yml#L2-L10), Prometheus evaluates rules every `evaluation_interval: 5s` across two files:
- **Recording rules (`slo_rules.yml`):** Pre-compute expensive PromQL expressions into new saved time series (covered in Chapter 16).
- **Alert rules (`alerts.yml`):** Evaluate a boolean condition; when true, the alert becomes `Pending`. Once it stays true continuously for the **`for` duration**, it transitions to `Firing`. The `for` clause is another layer of **alert hysteresis**—preventing a brief 5-second spike from firing an alert.

## Walking Through All Four Rules in `observability/prometheus/alerts.yml`

1. **`MonitorStale` (`severity: critical`, `for: 30s`):**
   `expr: monitor_probe_freshness_seconds > 30`
   Fires if no completed check has occurred for a service in over `30` seconds (more than three `9`-second cycles)—catching a frozen probe loop.
2. **`ServiceUnhealthy` (`severity: critical`, `for: 15s`):**
   `expr: monitor_service_status{status="unhealthy"} == 1`
   Fires when a target remains `unhealthy` for `15` seconds, indicating a sustained outage after startup grace and `max_consecutive_failures`.
3. **`ServiceDegraded` (`severity: warning`, `for: 1m`):**
   `expr: monitor_service_status{status="degraded"} == 1`
   Fires as a warning (not critical) if a target stays slow (`> max_latency_ms`) for a full minute.
4. **`AlertDeliveryFailed` (`severity: warning`, `for: 0m`):**
   `expr: increase(monitor_alerts_sent_total{outcome="failed"}[5m]) > 0`
   Fires immediately (`0m`) if any background webhook alert failed after all retries in the last 5 minutes.

## Symptom-Based vs. Cause-Based Alerts

**Symptom-based alerts** (`ServiceUnhealthy`, `ServiceDegraded`) tell operators *what users experience* (an endpoint is down or slow). **Cause-based alerts** (`MonitorStale`, `AlertDeliveryFailed`) tell operators *why telemetry or notifications are broken*. Separating `critical` downtime/staleness from `warning` degradation reduces **alert fatigue** while preserving visibility.

## Prometheus vs. Alertmanager (What Is Implemented Here)

In a full production Prometheus stack, **Prometheus** evaluates alert rules and sends firing alerts to **Alertmanager**, which handles **deduplication**, **grouping**, **silencing**, **routing** (PagerDuty, Slack, email), and **resolution notifications**.

In this repository, **Alertmanager is NOT implemented or deployed** in `compose.yaml` (`[FUTURE IMPROVEMENT]`). Prometheus evaluates `alerts.yml` and `slo_rules.yml` and displays `Pending` / `Firing` state on `http://127.0.0.1:9091/alerts`, while webhook deduplication (`ALERT_COOLDOWN_SECONDS`) and delivery are handled directly inside Python's `AlertManager` (`src/health_monitor.py`). Furthermore, `alerts.yml` has not been unit-tested via `promtool test rules` in CI (`[REQUIRES VERIFICATION]`).

## Production Scenario: Avoiding a False Page on a 20-Second Latency Spike

During a garbage-collection pause, `example-com` takes `1,800 ms` on one check (exceeding `1500 ms`), flipping `monitor_service_status{service="example-com",status="degraded"}` to `1`. Prometheus marks `ServiceDegraded` as `Pending`. Nine seconds later, latency returns to `250 ms` and the gauge returns to `0`. Because `ServiceDegraded` requires `for: 1m`, it resets cleanly without ever firing—preventing alert fatigue from a one-off spike.

---

## 1. Chapter Summary
**PromQL** queries time series using instant vectors, range vectors (`[5m]`), label selectors, and functions (`rate()`, `increase()`, `sum()`, `clamp_min()`). [`observability/prometheus/alerts.yml`](https://github.com/Attrivishal/server-health-check/blob/main/observability/prometheus/alerts.yml) defines four rules—`MonitorStale`, `ServiceUnhealthy`, `ServiceDegraded`, and `AlertDeliveryFailed`—using `for` clauses to suppress transient noise. Prometheus evaluates these rules on `:9091/alerts`, while Alertmanager routing remains a `[FUTURE IMPROVEMENT]`.

## 2. Key Terms
- **Instant Vector vs. Range Vector:** Latest sample per series versus a window of samples (`[5m]`).
- **`rate()` / `increase()`:** Counter functions that compute per-second growth or total growth across resets.
- **`for` Clause:** How long an alert condition must remain true (`Pending`) before `Firing`.
- **Alertmanager:** External Prometheus component for routing, grouping, and silencing firing alerts (not deployed here).

## 3. Architecture Decision
**Decision:** Split `alerts.yml` into `critical` (`ServiceUnhealthy`, `MonitorStale`) and `warning` (`ServiceDegraded`, `AlertDeliveryFailed`) rules with `for` hysteresis, while keeping webhook delivery in Python's `AlertManager` locally.
**Why:** Gives operators PromQL rule evaluation in Compose `--profile observability` without adding an extra Alertmanager container to the lightweight local stack.

## 4. Failure Model
- **Transient `< 1m` latency spike:** `ServiceDegraded` stays `Pending` and clears without firing.
- **Frozen probe loop (`> 30s`):** `MonitorStale` fires `critical` after `30s`.
- **No Alertmanager:** Firing Prometheus alerts appear on `:9091/alerts` but do not externally route via Alertmanager.

## 5. Production Exercise
Validate the Compose observability configuration (which mounts `prometheus.yml`, `alerts.yml`, and `slo_rules.yml`) and inspect `alerts.yml`:

```bash
docker compose --profile observability config -q && cat observability/prometheus/alerts.yml
```

Trace why `AlertDeliveryFailed` uses `increase(...[5m]) > 0` with `for: 0m` instead of `for: 1m`.

## 6. Interview Explanation
> *"PromQL separates instant vectors for current state from range vectors like `[5m]` for counter functions such as `rate()` and `increase()`. In `alerts.yml`, we combine `for` clauses with severity tiers—critical for `ServiceUnhealthy` (15s) and `MonitorStale` (30s), warning for `ServiceDegraded` (1m) and `AlertDeliveryFailed`—while noting that Alertmanager routing is left as a future improvement outside the local Compose stack."*

## 7. Review Questions
1. What is the difference between `Pending` and `Firing` in a Prometheus alert rule with `for: 1m`?
2. Why does `AlertDeliveryFailed` use `increase(monitor_alerts_sent_total{outcome="failed"}[5m])` instead of querying the raw counter?
3. What is missing in `compose.yaml` if you wanted Prometheus itself to route `alerts.yml` to Slack or PagerDuty?

## 8. Next Chapter Link
Next: **Chapter 16: SLO and Burn-Rate Alerts** (`16-slo-and-burn-rate-alerts.md`), where we examine `observability/prometheus/slo_rules.yml`, `99.9%` availability, `0.1%` error budgets, and multi-window burn rates (`14.4x` and `6x`).

## 9. Sources and Evidence
- **Alert rules & Prometheus config:** [`observability/prometheus/alerts.yml`](https://github.com/Attrivishal/server-health-check/blob/main/observability/prometheus/alerts.yml), [`observability/prometheus/prometheus.yml`](https://github.com/Attrivishal/server-health-check/blob/main/observability/prometheus/prometheus.yml) `[IMPLEMENTED]`
- **Recording rules using `sum`, `rate`, `clamp_min`:** [`observability/prometheus/slo_rules.yml`](https://github.com/Attrivishal/server-health-check/blob/main/observability/prometheus/slo_rules.yml) `[IMPLEMENTED]`
- **Compose observability mount & CI config validation:** [`compose.yaml`](https://github.com/Attrivishal/server-health-check/blob/main/compose.yaml#L85-L89), [`.github/workflows/tests.yml`](https://github.com/Attrivishal/server-health-check/blob/main/.github/workflows/tests.yml) (`compose-config`, run `53267281225`) `[CI-VERIFIED]`
- **Alertmanager routing:** `[FUTURE IMPROVEMENT]` (not implemented in `compose.yaml` or `infra/aws/`).
- **Cloud infrastructure status:** [`infra/aws/`](https://github.com/Attrivishal/server-health-check/tree/main/infra/aws) and [`infra/bootstrap/`](https://github.com/Attrivishal/server-health-check/tree/main/infra/bootstrap) are `[TERRAFORM SOURCE ONLY]` and `[NOT DEPLOYED]`.
- **Not verified:** Automated `promtool test rules` unit testing of `alerts.yml` and `slo_rules.yml` (`[REQUIRES VERIFICATION]`).
