# Chapter 2: Monitoring Fundamentals

Before examining Python code, containers, or cloud infrastructure, an engineer needs a shared vocabulary for how networked services are tested and measured. Terms like *reachability*, *availability*, *p95 latency*, *liveness*, and *error budget* are often used loosely in casual conversation, yet each describes a distinct layer of system behavior. This chapter builds those fundamentals from first principles and connects each concept directly to how **Server Health Check** operates.

## Reachability Versus Availability

**Reachability** means that network packets can travel from a client to a server's IP address and port and receive a response—for example, completing a TCP connection. **Availability** is stronger: it means the service is not only reachable on the network, but is actually functioning correctly from the user's perspective. A web server that accepts a network connection and immediately returns `HTTP 500 Internal Server Error` is *reachable*, yet it is *unavailable*.

In this repository, [`config/services.json`](https://github.com/Attrivishal/server-health-check/blob/main/config/services.json) exercises both levels: TCP targets such as `redis:6379` test port reachability, while HTTP targets such as `http://web:80/` test application-level availability against an expected status code (`200`).

## The Network Layers Behind Every Probe: DNS, TCP, TLS, and HTTP

When a monitor checks a URL such as `https://www.githubstatus.com/api/v2/status.json` (configured in [`config/services.public.json`](https://github.com/Attrivishal/server-health-check/blob/main/config/services.public.json)), four sequential steps occur beneath the surface:

1. **DNS (Domain Name System):** Translates the human-readable hostname (`www.githubstatus.com`) into an IP address. If DNS fails or stalls, the check fails before any packet reaches the target server.
2. **TCP (Transmission Control Protocol):** Establishes a reliable byte-stream connection to a specific port (`443` for HTTPS, `80` for HTTP, `6379` for Redis) using a three-way handshake (`SYN`, `SYN-ACK`, `ACK`).
3. **TLS (Transport Layer Security):** For `https://` targets, encrypts the connection and verifies the server's certificate before any HTTP data is sent.
4. **HTTP (Hypertext Transfer Protocol):** Sends a `GET` request and receives a response containing a **status code** (`200` OK, `404` Not Found, `503` Service Unavailable) and optional headers and body.

In `Server Health Check`, `check_service()` in [`src/health_monitor.py`](https://github.com/Attrivishal/server-health-check/blob/main/src/health_monitor.py#L569-L596) runs all four steps for `http` services and only step 2 (plus DNS if a hostname is used) for `tcp` services.

## Latency, Uptime, and Percentiles

**Uptime** measures the percentage of time or probes during which a service was available. **Latency** measures how long a single probe took, recorded in milliseconds using a monotonic clock.

Because latency varies across requests, relying only on an **average** is misleading: one `3,000 ms` outlier among nine `20 ms` responses produces a `318 ms` average that hides the painful spike. Engineers therefore use **percentiles**:
- **`p50` (median):** Half of all probes were faster than this value, and half were slower.
- **`p95`:** 95% of probes were faster than this value; only the slowest 5% were slower.
- **`p99`:** 99% of probes were faster than this value, exposing rare tail-latency spikes.

`Metrics` in [`src/health_monitor.py`](https://github.com/Attrivishal/server-health-check/blob/main/src/health_monitor.py#L140-L176) computes `avg`, `p50`, `p95`, and `p99` across a rolling window of recent probe latencies per service, while [`src/status_ui.py`](https://github.com/Attrivishal/server-health-check/blob/main/src/status_ui.py) surfaces `latest`, `p95`, `max`, and `Uptime %` in the operator console.

## Active, Passive, Synthetic, and Black-Box Monitoring

Monitoring strategies fall into two broad families:
- **Passive monitoring** observes real user traffic as it passes through a load balancer or application server. It reflects real user load, but sees nothing when traffic is low (such as 3:00 AM).
- **Active (synthetic) monitoring** generates scheduled test probes on purpose, whether real users are present or not.
- **Black-box monitoring** tests a service strictly from the outside—inspecting network ports and HTTP responses without reading internal code or memory state.

**Server Health Check** is an **active, synthetic, black-box monitor**. It generates its own probes every `9` seconds ([`config/thresholds.json`](https://github.com/Attrivishal/server-health-check/blob/main/config/thresholds.json)) and evaluates targets externally.

## Health Checks: Liveness Versus Readiness

Modern container platforms distinguish two operational questions:
- **Liveness:** *"Is this process still alive and unblocked, or should the platform kill and restart it?"* In this repository, `/health` (`{"status":"ok"}`) and the Docker `HEALTHCHECK` on `/tmp/monitor-heartbeat` ([`Dockerfile`](https://github.com/Attrivishal/server-health-check/blob/main/Dockerfile#L25-L26)) answer liveness.
- **Readiness:** *"Is this service warmed up and ready to receive traffic?"* During startup, a service may be *live* (process running) while not yet *ready*. The monitor's `ready` transition event and `startup_grace_seconds` model this exact distinction.

## Timing, Retries, Hysteresis, and Startup Grace

Four timing controls prevent **false positives** (noisy alerts) and **false negatives** (missed outages):
- **Monitoring interval (`check_interval_seconds: 9`):** Sets how frequently probes run.
- **Timeout (`timeout_seconds: 2`):** Bounds how long a hung socket or HTTP request may block before being declared failed.
- **Startup grace (`startup_grace_seconds: 15`):** Absorbs expected boot failures before a service's first healthy check (`ever_healthy == false`).
- **Alert hysteresis (`max_consecutive_failures: 2` and `ALERT_COOLDOWN_SECONDS: 300`):** Requires two consecutive failures (`suspect` → `unhealthy`) before alerting, and suppresses duplicate webhook pages during the cooldown window. Meanwhile, `AlertManager` retries transient webhook failures (`5xx` or network errors) up to 3 times with exponential backoff while stopping immediately on client `4xx` errors.

## SLIs, SLOs, SLAs, and Error Budgets

| Concept | Definition | Example in This Repository |
|---|---|---|
| **SLI (Service-Level Indicator)** | A quantitative measurement of service behavior. | Proportion of `healthy` or `degraded` probes out of total probes (`monitor_checks_total`). |
| **SLO (Service-Level Objective)** | The internal reliability target for an SLI over time. | `99.9%` availability target in [`observability/prometheus/slo_rules.yml`](https://github.com/Attrivishal/server-health-check/blob/main/observability/prometheus/slo_rules.yml) `[IMPLEMENTED]`. |
| **Error Budget** | The allowed unreliability (`100% - SLO`). | `0.1%` allowed failure budget (~43.2 minutes over 30 days) for a `99.9%` SLO. |
| **SLA (Service-Level Agreement)** | A formal business contract with external consequences if missed. | Not claimed by this repository (portfolio/synthetic prototype only). |

## Production Scenario: When Latency Hides Inside HTTP 200

During a peak traffic window, a public API target in `config/services.public.json` (`httpbin-slow`, configured to delay 2 seconds against a `1500 ms` target) consistently returns `HTTP 200`. A naive monitor checking only TCP reachability or HTTP `200` marks it healthy. However, synthetic black-box probing measures `latency_ms` at `~2,080 ms`—well above `max_latency_ms: 1500`. The monitor flags the service as `degraded`, records `p95` latency above `2,000 ms`, and illuminates the latency budget bar at `100%` in red without falsely paging engineers for total downtime.

---

## 1. Chapter Summary
Monitoring combines **reachability** (DNS/TCP/TLS) with **availability** (valid HTTP responses) and **performance** (latency percentiles such as `p50`, `p95`, `p99`). **Server Health Check** acts as an active, synthetic, black-box monitor that balances detection speed against **false positives** and **false negatives** using intervals, timeouts, startup grace, consecutive-failure hysteresis, and webhook retries, while modeling reliability targets through SLIs, SLOs, and error budgets.

## 2. Key Terms
- **Reachability:** Network-level ability to connect to a host and port.
- **Availability:** Application-level ability to return valid responses.
- **DNS / TCP / TLS / HTTP:** Name resolution, transport connection, encryption, and application request/response layers.
- **Percentiles (`p50`, `p95`, `p99`):** Thresholds below which 50%, 95%, or 99% of latency samples fall.
- **Synthetic / Black-Box Monitoring:** Scheduled external probing without relying on internal app instrumentation.
- **Liveness vs. Readiness:** Whether a process is alive versus whether it is ready to serve requests.
- **Alert Hysteresis:** Requiring sustained failures and cooldowns so alerts do not flap.
- **SLI / SLO / Error Budget:** Measured indicator, target objective, and allowable failure margin (`100% - SLO`).

## 3. Architecture Decision
**Decision:** Perform active black-box HTTP and TCP probing from outside the target services on a 9-second interval with a 2-second timeout and 2-failure hysteresis.
**Why:** Black-box probing works against any HTTP or TCP target (such as third-party APIs, Nginx, or Redis) without modifying target code, while hysteresis prevents transient blips from paging operators.

## 4. Failure Model
- **DNS/TCP failure:** Probe fails immediately or at the `2s` socket timeout, incrementing `consecutive_failures` (after startup grace).
- **HTTP `5xx` or wrong status code:** Treated as an availability failure (`ok=False`).
- **HTTP `200` exceeding `max_latency_ms`:** Treated as `degraded` performance rather than `unhealthy` downtime.

## 5. Production Exercise
Inspect [`config/services.public.json`](https://github.com/Attrivishal/server-health-check/blob/main/config/services.public.json) and compare `httpbin-ok` (`max_latency_ms: 2000`) with `httpbin-slow` (`max_latency_ms: 1500`).
1. Run `docker compose -f compose.yaml -f compose.public.yaml up -d` for 30 seconds, then inspect `curl -fsS http://127.0.0.1:8088/api/status`.
2. Observe why `httpbin-slow` enters `degraded` while `cloudflare-dns-tcp` (`1.1.1.1:443`) stays `healthy`, then run `docker compose -f compose.yaml -f compose.public.yaml down -v`.

## 6. Interview Explanation
> *"Reachability only proves a TCP port is open, whereas availability proves the application returns a valid response. In Server Health Check, we run active synthetic black-box probes over HTTP and TCP every 9 seconds, track p50/p95/p99 latency separately from availability, and use startup grace plus consecutive-failure hysteresis to eliminate false positives while measuring SLI/SLO error budgets."*

## 7. Review Questions
1. Why is an average latency metric dangerous compared to `p95` or `p99`?
2. What is the difference between a TCP check succeeding on port `6379` and Redis actually being ready to serve queries?
3. If an SLO is `99.9%` over 30 days, what is the error budget percentage, and why does `slo_rules.yml` use it?

## 8. Next Chapter Link
Next: **Chapter 3: The Server Health Check Mental Model** (`03-the-server-health-check-mental-model.md`), where we map the entire repository runtime and cloud architecture end to end.

## 9. Sources and Evidence
- **HTTP/TCP probing, latency, percentiles, and retries:** [`src/health_monitor.py`](https://github.com/Attrivishal/server-health-check/blob/main/src/health_monitor.py) (`check_service`, `Metrics`, `AlertManager`, `DedicatedServer`) `[IMPLEMENTED AND TESTED]`
- **Target & threshold configs:** [`config/services.json`](https://github.com/Attrivishal/server-health-check/blob/main/config/services.json), [`config/services.public.json`](https://github.com/Attrivishal/server-health-check/blob/main/config/services.public.json), [`config/thresholds.json`](https://github.com/Attrivishal/server-health-check/blob/main/config/thresholds.json) `[IMPLEMENTED AND TESTED]`
- **99.9% SLO recording & burn-rate rules:** [`observability/prometheus/slo_rules.yml`](https://github.com/Attrivishal/server-health-check/blob/main/observability/prometheus/slo_rules.yml) `[IMPLEMENTED]` (not unit-tested with `promtool test rules`)
- **Container liveness healthcheck:** [`Dockerfile`](https://github.com/Attrivishal/server-health-check/blob/main/Dockerfile#L25-L26) `[CI-VERIFIED]`
- **Tests & CI:** [`tests/test_monitor.py`](https://github.com/Attrivishal/server-health-check/blob/main/tests/test_monitor.py) (`41` unit tests), [`.github/workflows/tests.yml`](https://github.com/Attrivishal/server-health-check/blob/main/.github/workflows/tests.yml) (run `53267281225`) `[CI-VERIFIED]`
- **Cloud infrastructure status:** [`infra/aws/`](https://github.com/Attrivishal/server-health-check/tree/main/infra/aws) and [`infra/bootstrap/`](https://github.com/Attrivishal/server-health-check/tree/main/infra/bootstrap) are `[TERRAFORM SOURCE ONLY]` and `[NOT DEPLOYED]`.
- **Not verified:** Live production SLAs, `promtool test rules` evaluation of `slo_rules.yml`, and live AWS deployment behavior.
