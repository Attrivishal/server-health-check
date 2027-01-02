# Chapter 16: SLO and Burn-Rate Alerts

Alerting on every single failed check creates noise, yet waiting until a monthly reliability target is already broken means you noticed too late. **Service-Level Objectives (SLOs)** and **error-budget burn-rate alerts** bridge that gap by measuring *how fast* a service is consuming its allowable downtime. This chapter explains SLOs, error budgets, and multi-window burn rates from first principles and walks through [`observability/prometheus/slo_rules.yml`](https://github.com/Attrivishal/server-health-check/blob/main/observability/prometheus/slo_rules.yml).

## 99.9% Availability and the 0.1% Error Budget

A **Service-Level Indicator (SLI)** is the ratio of good events to total events. In `slo_rules.yml`, the availability SLI counts probes that succeeded at the HTTP or TCP level (`healthy` or `degraded`) divided by all probes in `monitor_checks_total`.

A **99.9% SLO** over a 30-day window means the service is allowed **0.1% (`0.001`) unreliability**—its **error budget**:
- **Worked 30-day time budget:** `30 days × 24 hours × 60 minutes = 43,200 minutes`. `0.1%` of `43,200` minutes equals **`43.2 minutes`** of total allowed outage per 30 days.
- **Worked 30-day probe budget (at a 9-second interval):** `43,200 minutes × 60 / 9 = 288,000` probes per service per 30 days. `0.1%` allows **`288` failed probes** before the 30-day budget is exhausted.

Notice an important detail of `slo_rules.yml`: because `status=~"healthy|degraded"` is counted as available, this file models an **availability SLO only**, not a latency SLO. If a service stays slow (`degraded`) for hours, `ServiceDegraded` (`alerts.yml`) warns operators, while the 99.9% availability budget remains intact (`[IMPLEMENTED]`).

## What Burn Rate Means (`14.4x` and `6x`)

**Burn rate** measures how fast the error budget is being spent relative to a steady 30-day pace:
- **`1x` burn rate:** Consuming `0.1%` errors steadily—exhausting 100% of the 30-day budget in exactly 30 days.
- **`14.4x` burn rate:** Consuming the budget 14.4 times faster than sustainable—which burns **2% of the entire 30-day budget in 1 hour** (and would exhaust the full month in ~50 hours).
- **`6x` burn rate:** Consuming the budget 6 times faster—which burns **5% of the 30-day budget in 6 hours** (exhausting the month in 5 days).

In `slo_rules.yml`, recording rules pre-compute availability ratios (`shc:service_availability:ratio_rate{5m,30m,1h,6h}`) and convert them into burn rates:

```yaml
- record: shc:service_error_budget_burn:rate5m
  expr: (1 - shc:service_availability:ratio_rate5m) / 0.001
```

If `5%` of probes failed in 5 minutes (`availability = 0.95`), `(1 - 0.95) / 0.001 = 50x` burn rate!

## Multi-Window Alerting (`5m`/`1h` and `30m`/`6h`)

Why does `slo_rules.yml` check *two* windows at once (`rate1h > 14.4 and rate5m > 14.4` for `ServiceErrorBudgetBurnFast`, and `rate6h > 6 and rate30m > 6` for `ServiceErrorBudgetBurnSlow`)?
- **Long window (`1h` / `6h`)** prevents brief 30-second blips from paging.
- **Short window (`5m` / `30m`)** ensures the outage is **still happening right now**. Without the short window, a 10-minute outage that already recovered 20 minutes ago would keep the 1-hour average above `14.4x` and keep paging for an hour after recovery!

Together with `for: 2m` (critical fast burn) and `for: 15m` (warning slow burn), both rules maximize **alert actionability** and minimize false positives.

## Assumptions, Limitations, and Verification Gaps

1. **Constant synthetic rate:** Unlike user-traffic SLIs (where midnight has 10x less traffic than noon), `Server Health Check` probes at a steady 9-second rate (`~6.67` probes/min), so every minute of downtime consumes equal budget.
2. **Minimum sample window:** On a fresh container with < 5 minutes of data, `rate(...[1h])` has few samples; `clamp_min(..., 1e-9)` prevents division-by-zero `NaN`.
3. **Verification status:** `slo_rules.yml` is `[IMPLEMENTED]` and mounted in `compose.yaml` (`[CI-VERIFIED]` config syntax), but has **not** been unit-tested with `promtool test rules` (`[REQUIRES VERIFICATION]`), and Prometheus is not connected to Alertmanager (`[FUTURE IMPROVEMENT]`).

## Production Scenario: Catching a 2% Partial Outage Before Budget Exhaustion

Suppose an API experiences intermittent `HTTP 502` errors on roughly `1.5%` of requests for several hours—not enough to keep `ServiceUnhealthy` (`max_consecutive_failures: 2`) continuously firing, because every second or third check succeeds. However, a `1.5%` failure rate against a `0.1%` budget is a **`15x` burn rate**. Within minutes, both `shc:service_error_budget_burn:rate5m` and `rate1h` exceed `14.4`, firing `ServiceErrorBudgetBurnFast` so operators investigate the flapping upstream before the 30-day error budget is wiped out.

---

## 1. Chapter Summary
[`observability/prometheus/slo_rules.yml`](https://github.com/Attrivishal/server-health-check/blob/main/observability/prometheus/slo_rules.yml) implements recording rules and multi-window burn-rate alerts for a **99.9% availability SLO** (`0.1%` error budget = `43.2` minutes / `288` failed 9s probes per 30 days). By pairing long and short windows (`5m`+`1h` at `14.4x` critical; `30m`+`6h` at `6x` warning), burn-rate alerts catch both sudden and chronic reliability drops without staying stuck firing after recovery.

## 2. Key Terms
- **SLI / SLO:** Measured reliability ratio (`healthy|degraded` over total probes) and its target (`99.9%`).
- **Error Budget:** Allowed unreliability (`1 - SLO = 0.001` or `0.1%`).
- **Burn Rate:** Speed of error-budget consumption relative to a sustainable 30-day rate (`1x`).
- **Multi-Window Alert:** Requiring both a long window and a recent short window to exceed the burn threshold.

## 3. Architecture Decision
**Decision:** Use pre-computed recording rules and Google SRE-style multi-window burn-rate alerts (`14.4x` 5m/1h and `6x` 30m/6h) on `monitor_checks_total{status=~"healthy|degraded"}`.
**Why:** Detects slow, flapping outages that evade consecutive-failure alerts while ensuring alerts clear promptly once a service recovers.

## 4. Failure Model
- **Sudden 100% outage:** `rate5m` and `rate1h` cross `14.4x` quickly, firing `ServiceErrorBudgetBurnFast` (`critical`).
- **Chronic 1% flapping:** Evades `ServiceUnhealthy`, but crosses `6x` on `30m`+`6h`, firing `ServiceErrorBudgetBurnSlow` (`warning`).
- **Missing rule test:** `slo_rules.yml` lacks `promtool test rules` verification (`[REQUIRES VERIFICATION]`).

## 5. Production Exercise
Inspect [`observability/prometheus/slo_rules.yml`](https://github.com/Attrivishal/server-health-check/blob/main/observability/prometheus/slo_rules.yml) and compute by hand:
1. If `shc:service_availability:ratio_rate5m` is `0.985` (`98.5%`), what is `shc:service_error_budget_burn:rate5m`?
2. Does that burn rate exceed `14.4x`? What would happen if the `1h` window is still `0.9995` (`0.5x`)?

## 6. Interview Explanation
> *"For a 99.9% availability SLO, our error budget is 0.1%—about 43.2 minutes per 30 days. In `slo_rules.yml`, recording rules compute availability ratios across 5m, 30m, 1h, and 6h windows and convert them to burn rates. Requiring both a long and short window (`14.4x` over 5m & 1h; `6x` over 30m & 6h) catches both severe and chronic flapping outages while clearing immediately after recovery."*

## 7. Review Questions
1. Why does `ServiceErrorBudgetBurnFast` require **both** the `1h` and `5m` burn rates to exceed `14.4`?
2. Why does `slo_rules.yml` count `degraded` inside `status=~"healthy|degraded"`?
3. How many minutes of downtime does a `99.9%` SLO allow in a 30-day month?

## 8. Next Chapter Link
Next: **Chapter 17: Grafana** (`17-grafana.md`), where we inspect datasource provisioning, dashboard JSON, credential handling, and why Grafana and the Statuspage UI serve different roles.

## 9. Sources and Evidence
- **SLO recording & burn-rate rules:** [`observability/prometheus/slo_rules.yml`](https://github.com/Attrivishal/server-health-check/blob/main/observability/prometheus/slo_rules.yml) `[IMPLEMENTED]` (mounted in [`observability/prometheus/prometheus.yml`](https://github.com/Attrivishal/server-health-check/blob/main/observability/prometheus/prometheus.yml) and [`compose.yaml`](https://github.com/Attrivishal/server-health-check/blob/main/compose.yaml))
- **Compose config CI validation:** [`.github/workflows/tests.yml`](https://github.com/Attrivishal/server-health-check/blob/main/.github/workflows/tests.yml) (`compose-config`, run `53267281225`) `[CI-VERIFIED]`
- **Cloud infrastructure status:** [`infra/aws/`](https://github.com/Attrivishal/server-health-check/tree/main/infra/aws) and [`infra/bootstrap/`](https://github.com/Attrivishal/server-health-check/tree/main/infra/bootstrap) are `[TERRAFORM SOURCE ONLY]` and `[NOT DEPLOYED]`.
- **Not verified:** `promtool test rules` evaluation of `slo_rules.yml` (`[REQUIRES VERIFICATION]`), latency SLOs (`[FUTURE IMPROVEMENT]`), and Alertmanager routing (`[FUTURE IMPROVEMENT]`).
