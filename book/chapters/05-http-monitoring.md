# Chapter 5: HTTP Monitoring

In the previous chapter, we saw how Python 3.12 runs the monitoring process using its standard library. Now we zoom in on the first of the two probe types executed inside that process: **HTTP monitoring**. When an operator configures an HTTP target such as `https://www.githubstatus.com/api/v2/status.json`, a single `urlopen()` call triggers a chain of network protocols—DNS, TCP, TLS, and HTTP—before a single status code is ever compared. Understanding each link in that chain explains why HTTP monitoring is far richer than checking an open port, and why `HTTP 200` alone still has limits.

## From URL to Response: The Four Network Steps

When `check_service()` in [`src/health_monitor.py`](https://github.com/Attrivishal/server-health-check/blob/main/src/health_monitor.py#L569-L596) probes an `http` service, four distinct events happen in sequence:

1. **DNS resolution:** If the URL uses a hostname (such as `web` in Docker Compose or `example.com` on the internet), the operating system queries DNS to resolve that name to an IP address. If DNS fails or times out, the HTTP probe fails immediately before any connection to the server is attempted.
2. **TCP connection establishment:** The client opens a socket to the resolved IP and port (`80` for `http://`, `443` for `https://`, or an explicit port like `:8081`) using a three-way handshake.
3. **TLS negotiation (for `https://`):** Before any HTTP data travels, the client and server negotiate encryption keys and the server presents its **TLS certificate**. Python's `urllib.request.urlopen()` verifies that certificate against the container's trusted Certificate Authority (CA) store, proving two things: the server is actually who the hostname claims it is, and traffic cannot be read or tampered with in transit. If a certificate is expired, self-signed, or mismatched to the hostname, verification fails and the probe records an error.
4. **HTTP request and response:** The client sends a `GET` request with headers (including `User-Agent: server-health-check/1.0`) and waits for the server's **status line**, **response headers**, and **response body**.

## HTTP Status Code Families and `HTTPError`

HTTP responses are grouped into five status-code families:
- **`1xx` (Informational):** Protocol-level interim responses.
- **`2xx` (Success):** The request succeeded (for example, `200 OK`).
- **`3xx` (Redirection):** The resource moved to another URL (for example, `301` or `302`). By default, `urllib.request.urlopen()` follows `3xx` redirects automatically and reports the final destination's status code.
- **`4xx` (Client Error):** Bad request, unauthorized, or missing resource (`401`, `403`, `404`).
- **`5xx` (Server Error):** The server failed to fulfill a valid request (`500`, `502`, `503`).

Inside `check_service()`, `urlopen()` raises `HTTPError` whenever a server returns `4xx` or `5xx`. The monitor catches `HTTPError` specifically so it can read `exc.code` and compare it cleanly against `service.expected_status`:

```python
request = Request(service.url or "", headers={"User-Agent": "server-health-check/1.0"})
try:
    with urlopen(request, timeout=timeout_seconds) as response:
        actual_status = response.status
except HTTPError as exc:
    actual_status = exc.code
ok = actual_status == service.expected_status
```

Notice what this implementation does **not** do: it does **not** inspect response headers (such as `Content-Type`) or read and assert JSON/HTML keywords inside the response body. It validates the HTTP status code only.

## Connection Timeouts, Read Timeouts, and Response Timing

A hung server is worse than a server that immediately returns `503`, because a hung socket can tie up a worker thread indefinitely. Passing `timeout=timeout_seconds` (`2.0` seconds in [`config/thresholds.json`](https://github.com/Attrivishal/server-health-check/blob/main/config/thresholds.json)) applies a socket-level timeout to both **connection establishment** (waiting for TCP/TLS handshake) and **socket reads** (waiting for the server to send bytes back). If either phase stalls past 2 seconds, Python raises `TimeoutError` or `URLError`, and `check_service()` records `ok=False`.

Response timing is captured using `time.monotonic()` before the request starts and immediately after the response status is received, then converted to milliseconds (`latency_ms`). Even when `ok` is `True`, if `latency_ms > service.max_latency_ms`, `check_service()` appends `"; latency exceeded ... ms target"` to `detail`, allowing `evaluate_result()` to classify the probe as **`degraded`** rather than `healthy`.

## Why `HTTP 200` Does Not Guarantee Application Health

Returning `HTTP 200` proves the web server accepted the request and emitted a success status code—it proves **reachability and basic HTTP availability**. However, it does not prove deep application health in two common cases:
1. **Silent latency degradation:** An endpoint that returns `HTTP 200` in `2,200 ms` against a `1,500 ms` target is failing its performance goal even though its status code is `200`.
2. **Shallow `/health` or soft errors:** An application that returns `HTTP 200` with a body saying `"database disconnected"` will still pass a status-code-only check. Detecting that requires deeper application-level or content-matching probes.

## Configured HTTP Targets and Target Sanitization

In [`config/services.json`](https://github.com/Attrivishal/server-health-check/blob/main/config/services.json), the default Compose stack defines two HTTP targets: `web` (`http://web:80/`, `expected_status: 200`, `max_latency_ms: 1500`) and `slowweb` (`http://slowweb:8081/slow`, `expected_status: 200`, `max_latency_ms: 1500`). In [`config/services.public.json`](https://github.com/Attrivishal/server-health-check/blob/main/config/services.public.json), six real public HTTPS targets are configured (`github-status`, `cloudflare-status`, `discord-status`, `example-com`, `httpbin-ok`, and `httpbin-slow`).

Because URLs can occasionally contain embedded credentials (such as `https://user:secret@api.example.com/health`), `DedicatedServer` never exposes raw URLs on `/api/status`. Instead, `_sanitize_target()` ([`src/health_monitor.py`](https://github.com/Attrivishal/server-health-check/blob/main/src/health_monitor.py#L779-L786)) parses the URL with `urlsplit()` and rebuilds it without `username` or `password`—behavior explicitly verified by `test_status_api_exposes_sanitized_targets_and_thresholds` in `tests/test_monitor.py`.

## Tracing One HTTP Probe End to End (`httpbin-slow`)

Trace `httpbin-slow` (`https://httpbin.org/delay/2`, `max_latency_ms: 1500`) when running `compose.public.yaml`:
1. `check_service()` resolves `httpbin.org`, completes TCP + TLS on port `443`, sends `GET /delay/2`, and receives `HTTP 200` after ~`2,050 ms` (`ok=True`, `latency_ms=2050.0`).
2. `evaluate_result()` sees `ok=True` and `latency_ms > 1500`, so it sets `status="degraded"` and `ever_healthy=True`.
3. `history.record_check()` saves the `degraded` row to SQLite (or PostgreSQL).
4. `metrics.record_check()` sets `monitor_service_status{service="httpbin-slow",status="degraded"}` to `1` on `:9090/metrics`.
5. `/api/status` returns `status: "degraded"`, `target: "https://httpbin.org/delay/2"`, and `max_latency_ms: 1500`.
6. The Statuspage UI (`src/status_ui.py`) turns the top banner amber (*Partial Performance Degradation*), lists `httpbin-slow` under **Active Incidents & Diagnostics**, and shows `100% of 1500ms` on its latency budget bar.

## Comparing HTTP, TCP, and Application-Level Checks

| Check Type | What It Tests | What It Misses |
|---|---|---|
| **TCP Check** | Port open & 3-way handshake succeeds. | Cannot tell if the server returns HTTP `500` or invalid TLS. |
| **HTTP Status Check (This Repo)** | DNS, TCP, TLS, HTTP status code, and latency. | Does not parse JSON/HTML body contents or run DB queries. |
| **Deep Application Check** | Parses response body or verifies downstream DB/cache queries. | Higher complexity and tighter coupling to app internals. |

## Production Scenario: Expired TLS Certificate vs. Slow Upstream

An external partner API switches to a new TLS certificate that omits the API's subdomain, causing certificate verification to fail inside `urlopen()`. Even though the partner's server is up and returning `HTTP 200` to clients that skip verification, `check_service()` fails immediately during TLS negotiation (`URLError`), increments `consecutive_failures` through `suspect` to `unhealthy`, and alerts operators before customers experience browser security warnings. Notice also that `check_service()` does **not** retry failed probes inside a single cycle—instead, `max_consecutive_failures: 2` across consecutive 9-second cycles prevents a single transient network blip from causing a false positive.

---

## 1. Chapter Summary
An **HTTP probe** exercises DNS, TCP, optional TLS certificate verification, and HTTP request/response handling within a strict `2s` socket timeout. In `Server Health Check`, `check_service()` measures latency with `time.monotonic()`, handles `HTTPError` cleanly to compare status codes against `expected_status`, classifies slow `200` responses as `degraded`, and sanitizes embedded URL credentials via `_sanitize_target()` before exposing targets on `/api/status`.

## 2. Key Terms
- **DNS Resolution:** Translating a hostname into an IP address.
- **TLS Verification:** Validating server identity and encrypting traffic in transit.
- **`HTTPError`:** Exception raised by `urllib.request.urlopen()` for `4xx`/`5xx` HTTP responses.
- **Socket Timeout:** Maximum wait allowed for connection establishment and response reads (`2.0s`).
- **Redirect Following:** Automatic client traversal of `3xx` responses to the final destination.
- **Target Sanitization:** Stripping embedded `username:password` credentials from URLs before API display.

## 3. Architecture Decision
**Decision:** Validate HTTP status codes and response latency without reading or asserting response bodies, and let `max_consecutive_failures` handle probe retries across cycles rather than retrying inside `check_service()`.
**Why:** Keeps probing generic across any HTTP endpoint, avoids storing or parsing arbitrary payloads, and prevents per-probe retries from stretching the 9-second cycle.

## 4. Failure Model
- **DNS, TCP, TLS, or timeout failure:** Caught in `check_service()`, returning `CheckResult(ok=False)` so the monitor never crashes.
- **Wrong status code (`4xx`/`5xx`):** Caught via `HTTPError`, compared to `expected_status`, and counted toward `consecutive_failures`.
- **Slow `200` (`> max_latency_ms`):** Classified as `degraded` rather than `unhealthy`.

## 5. Production Exercise
Inspect `test_http_check_accepts_expected_status` in [`tests/test_monitor.py`](https://github.com/Attrivishal/server-health-check/blob/main/tests/test_monitor.py) and run it directly:

```bash
python3 -m unittest tests.test_monitor.NetworkCheckTests.test_http_check_accepts_expected_status -v
```

Then trace how `test_status_api_exposes_sanitized_targets_and_thresholds` verifies that `supersecret` is stripped from `https://user:supersecret@api.example.com:8443/health`.

## 6. Interview Explanation
> *"An HTTP check tests DNS, TCP, TLS verification, and the HTTP response within a strict 2-second timeout. In Server Health Check, we catch `HTTPError` to compare status codes against `expected_status`, measure latency monotonically to flag slow `200`s as `degraded`, sanitize URL credentials before serving `/api/status`, and use cross-cycle failure thresholds instead of per-probe retries."*

## 7. Review Questions
1. Why does `check_service()` catch `HTTPError` instead of letting it fall into the general `(OSError, URLError, TimeoutError)` handler?
2. What does TLS certificate verification prove, and what happens if a server's certificate is expired?
3. If an application returns `HTTP 200` in `2,200 ms` against a `1,500 ms` limit, why is it marked `degraded` instead of `unhealthy`?

## 8. Next Chapter Link
Next: **Chapter 6: TCP Monitoring** (`06-tcp-monitoring.md`), where we examine sockets, ports, the TCP three-way handshake, Redis and public DNS TCP checks, and what TCP reachability does and does not prove.

## 9. Sources and Evidence
- **HTTP probing & URL sanitization:** [`src/health_monitor.py`](https://github.com/Attrivishal/server-health-check/blob/main/src/health_monitor.py) (`check_service` L569–L596, `_sanitize_target` L779–L786) `[IMPLEMENTED AND TESTED]`
- **HTTP configurations:** [`config/services.json`](https://github.com/Attrivishal/server-health-check/blob/main/config/services.json), [`config/services.public.json`](https://github.com/Attrivishal/server-health-check/blob/main/config/services.public.json), [`config/thresholds.json`](https://github.com/Attrivishal/server-health-check/blob/main/config/thresholds.json) `[IMPLEMENTED AND TESTED]`
- **Unit tests:** [`tests/test_monitor.py`](https://github.com/Attrivishal/server-health-check/blob/main/tests/test_monitor.py) (`test_http_check_accepts_expected_status`, `test_status_api_exposes_sanitized_targets_and_thresholds`) `[IMPLEMENTED AND TESTED]` / `[CI-VERIFIED]`
- **Cloud infrastructure status:** [`infra/aws/`](https://github.com/Attrivishal/server-health-check/tree/main/infra/aws) and [`infra/bootstrap/`](https://github.com/Attrivishal/server-health-check/tree/main/infra/bootstrap) are `[TERRAFORM SOURCE ONLY]` and `[NOT DEPLOYED]`.
- **Not verified:** Body-content assertions (not implemented) and live AWS ALB HTTPS traffic (not deployed).
