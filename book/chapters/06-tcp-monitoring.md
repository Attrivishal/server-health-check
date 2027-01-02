# Chapter 6: TCP Monitoring

Not every critical service speaks HTTP. Databases such as PostgreSQL, caches such as Redis, message brokers, and raw TLS listeners communicate over lower-level network protocols. To monitor whether those services are reachable without embedding client drivers for every database on earth, **Server Health Check** uses **TCP monitoring**. This chapter explains IP addresses, ports, sockets, and the TCP three-way handshake from first principles, traces how `socket.create_connection()` works in this repository, and draws a sharp boundary between port reachability and true application readiness.

## IP Addresses, Hostnames, Ports, and Sockets

Every machine on a network has an **IP address** (such as `1.1.1.1` or an internal Docker IP) that identifies *which machine* to reach. Because humans prefer names over numbers, **hostnames** (such as `redis` inside Docker Compose) are translated to IP addresses via **DNS resolution**.

A single server can run many programs at once, so **ports** (`1` through `65535`) identify *which program* on that machine should receive the traffic—for example, `6379` for Redis, `5432` for PostgreSQL, or `443` for HTTPS/TLS. A **socket** is the operating-system endpoint (a combination of IP address, port, and protocol) that a program opens to send and receive bytes over the network.

## The TCP Three-Way Handshake and `socket.create_connection`

**TCP (Transmission Control Protocol)** establishes a reliable connection before any application bytes move. It does this through a **three-way handshake**:
1. **SYN:** The monitor sends a synchronize packet to the target host and port.
2. **SYN-ACK:** If a process is listening and no firewall blocks the packet, the target's operating system replies with synchronize-acknowledge.
3. **ACK:** The monitor replies with acknowledge, completing the connection.

Inside `check_service()` in [`src/health_monitor.py`](https://github.com/Attrivishal/server-health-check/blob/main/src/health_monitor.py#L581-L587), TCP probing uses Python's standard-library `socket.create_connection()`:

```python
with socket.create_connection(
    (service.host or "", service.port or 0),
    timeout=timeout_seconds,
):
    pass
ok = True
detail = f"TCP connection established to {service.host}:{service.port}"
```

`socket.create_connection()` resolves the hostname (if it is not already an IP literal like `1.1.1.1`), attempts the TCP handshake within `timeout_seconds` (`2.0` seconds), and—because of the `with` block—immediately closes the socket as soon as the handshake succeeds.

## Connection Refused vs. Connection Timeout

When a TCP probe fails, *how* it fails tells an engineer two very different things:
- **Connection Refused (`ConnectionRefusedError`):** The target machine is reachable on the network, but no process is listening on that port (for example, Redis crashed). The target's kernel immediately sends back a TCP `RST` (reset) packet, so the probe fails in roughly `1 ms`.
- **Connection Timeout (`TimeoutError`):** No `SYN-ACK` and no `RST` ever came back—packets were silently dropped by a firewall, security group, or dead host. The monitor waits the full `2.0` seconds before failing.

## What TCP Reachability Proves—and What It Does Not

A successful TCP handshake proves four concrete facts:
1. DNS (if a hostname was used) resolved to an IP address.
2. Network routing and firewalls/security groups allowed packets to flow in both directions.
3. The target host is powered on and its network stack is responding.
4. A process is bound to and listening on that port.

However, TCP reachability **does not prove application readiness or health**. Consider Redis (`redis:6379` in `config/services.json`), a database on port `5432`, or a public TLS endpoint (`1.1.1.1:443` in `config/services.public.json`):
- **Redis:** The kernel can accept TCP connections while Redis is still loading a large snapshot into memory (`LOADING`), out of memory, or rejecting client authentication.
- **Databases (PostgreSQL):** A database port can accept TCP handshakes even when the database is rejecting queries due to `max_connections` exhaustion or recovery mode.
- **Why not pretend?** A generic TCP monitor should never claim that `TCP connection established` means Redis or PostgreSQL queries succeed. Being honest about that boundary prevents **false negatives** where an operator assumes a database is healthy merely because port `5432` or `6379` is open.

## Tracing One TCP Probe End to End (`redis`)

Trace the `redis` target in [`config/services.json`](https://github.com/Attrivishal/server-health-check/blob/main/config/services.json#L11-L18):
1. **Configuration:** `load_configuration()` reads `name: "redis"`, `type: "tcp"`, `host: "redis"`, `port: 6379`, `max_latency_ms: 500`, `startup_grace_seconds: 15`.
2. **Probe Execution:** `check_service()` times `socket.create_connection(("redis", 6379), timeout=2.0)` with `time.monotonic()`. On success in `1.4 ms`, it returns `CheckResult(ok=True, latency_ms=1.4, detail="TCP connection established to redis:6379")`. (If handshake latency exceeded `500 ms`, it would append a latency warning.)
3. **State Evaluation:** `evaluate_result()` sets `status="healthy"` (or `"degraded"` if `> 500 ms`) and emits `"ready"` on first success.
4. **Persistence:** `history.record_check()` and `history.record_transition()` write rows to SQLite or PostgreSQL (`checks` and `transitions` tables).
5. **Metrics:** `metrics.record_check()` sets `monitor_service_status{service="redis",status="healthy"}` to `1` on `:9090/metrics` and records latency samples.
6. **API & Statuspage UI:** `/api/status` exposes `type: "tcp"`, `target: "redis:6379"`, and `max_latency_ms: 500`. The browser UI (`src/status_ui.py`) displays a `TCP` tag, latency budget bar (`% of 500ms`), and a copyable `nc -zv redis 6379` probe command in the incident/inspector views.

## Comparing TCP, HTTP, and Protocol-Level Checks

| Aspect | TCP Check (This Repo) | HTTP Check (This Repo) | Protocol-Level Check (Not Used for Targets) |
|---|---|---|---|
| **What runs** | 3-way TCP handshake | DNS + TCP + TLS + HTTP `GET` | App command (`PING`, `SELECT 1`) |
| **Targets** | `redis:6379`, `1.1.1.1:443`, `8.8.8.8:443` | `web:80`, `slowweb`, `github-status` | Redis/SQL clients |
| **Proves** | Host/port reachable & listening | HTTP server responds with expected code | Engine executes commands |
| **Risk** | False negative if app rejects queries | False negative if body has soft error | Requires per-protocol credentials & drivers |

## Production Scenario: Firewall Drop vs. Crashed Redis

Suppose an operator misconfigures a firewall rule blocking port `6379` to the Redis container. `check_service()` attempts `socket.create_connection(("redis", 6379), timeout=2.0)`, receives no reply, and blocks for the full `2.0s` timeout before failing with `TimeoutError`. Contrast that with Redis crashing inside a reachable container: the kernel immediately sends `RST`, and `check_service()` fails in `1 ms` with `ConnectionRefusedError`. In both cases, `ThreadPoolExecutor` isolates the check so `web` and `slowweb` are still probed on schedule, and two consecutive failures move `redis` through `suspect` to `unhealthy`.

---

## 1. Chapter Summary
**TCP monitoring** verifies network reachability and listening ports by completing a three-way handshake (`SYN`, `SYN-ACK`, `ACK`) via `socket.create_connection()` within a strict `2s` timeout, measuring handshake latency with `time.monotonic()`. While fast and protocol-agnostic for targets such as `redis:6379` and `1.1.1.1:443`, TCP reachability proves only that a port is open—never that Redis or a database can successfully execute queries.

## 2. Key Terms
- **Socket:** An OS communication endpoint combining an IP address, port, and transport protocol.
- **Port:** A numeric address (`1–65535`) identifying a specific listening service on a host.
- **Three-Way Handshake:** The `SYN` → `SYN-ACK` → `ACK` packet exchange that opens a TCP connection.
- **Connection Refused:** Immediate failure (`RST`) when a host is reachable but no process listens on the port.
- **Connection Timeout:** Delayed failure when packets are dropped and no response arrives before the deadline.

## 3. Architecture Decision
**Decision:** Support raw `socket.create_connection()` TCP probes alongside HTTP probes without embedding Redis (`PING`) or database client protocols into `check_service()`.
**Why:** Keeps the monitor lightweight and credential-free for arbitrary TCP services while honestly documenting that TCP checks verify port reachability rather than application semantics.

## 4. Failure Model
- **Port closed (`ConnectionRefusedError`):** Fails in milliseconds; increments `consecutive_failures` after grace.
- **Packets dropped (`TimeoutError`):** Fails at `timeout_seconds` (`2.0s`) without blocking other parallel probes.
- **Slow handshake (`> max_latency_ms`):** Marks `ok=True` with `status="degraded"`.

## 5. Production Exercise
Run the two TCP unit tests in [`tests/test_monitor.py`](https://github.com/Attrivishal/server-health-check/blob/main/tests/test_monitor.py):

```bash
python3 -m unittest tests.test_monitor.NetworkCheckTests.test_tcp_check_connects_to_listening_socket tests.test_monitor.NetworkCheckTests.test_tcp_check_reports_connection_refused -v
```

Observe how the first test binds an ephemeral local TCP socket and succeeds, while the second binds and closes a socket to obtain an unused port and verifies `check_service()` returns `ok=False` with a non-empty error detail.

## 6. Interview Explanation
> *"A TCP check completes a three-way handshake using `socket.create_connection()` with a 2-second timeout and closes the socket immediately. It proves DNS, network routing, firewall rules, and a listening port—distinguishing instant `ConnectionRefusedError` from silent `TimeoutError` drops—but it intentionally does not claim application-level health like Redis `PING` or SQL query execution."*

## 7. Review Questions
1. What is the operational difference between a TCP `ConnectionRefusedError` and a `TimeoutError`?
2. Why does a successful TCP connection to `redis:6379` not prove Redis is ready to serve writes?
3. In `config/services.public.json`, what does probing `1.1.1.1:443` and `8.8.8.8:443` test?

## 8. Next Chapter Link
Next: **Chapter 7: Concurrent Probe Execution** (`07-concurrent-probe-execution.md`), where we examine I/O-bound concurrency, `ThreadPoolExecutor` probe and alert pools, thread safety, retries, and exponential backoff.

## 9. Sources and Evidence
- **TCP probing & target sanitization:** [`src/health_monitor.py`](https://github.com/Attrivishal/server-health-check/blob/main/src/health_monitor.py) (`check_service` L581–L596, `_sanitize_target` L779–L786) `[IMPLEMENTED AND TESTED]`
- **TCP configurations:** [`config/services.json`](https://github.com/Attrivishal/server-health-check/blob/main/config/services.json#L11-L18) (`redis:6379`), [`config/services.public.json`](https://github.com/Attrivishal/server-health-check/blob/main/config/services.public.json#L51-L65) (`1.1.1.1:443`, `8.8.8.8:443`) `[IMPLEMENTED AND TESTED]`
- **TCP unit tests:** [`tests/test_monitor.py`](https://github.com/Attrivishal/server-health-check/blob/main/tests/test_monitor.py) (`test_tcp_check_connects_to_listening_socket`, `test_tcp_check_reports_connection_refused`) `[IMPLEMENTED AND TESTED]` / `[CI-VERIFIED]`
- **Scope limitation note:** [`README.md`](https://github.com/Attrivishal/server-health-check/blob/main/README.md) (`Current Limitations & Out of Scope`: TCP checks validate socket connection only, no Redis auth/command checks) `[DOCUMENTED]`
- **Cloud infrastructure status:** [`infra/aws/`](https://github.com/Attrivishal/server-health-check/tree/main/infra/aws) and [`infra/bootstrap/`](https://github.com/Attrivishal/server-health-check/tree/main/infra/bootstrap) are `[TERRAFORM SOURCE ONLY]` and `[NOT DEPLOYED]`.
- **Not verified:** Live AWS RDS port `5432` security-group traffic (not deployed) and Redis protocol `PING` checks (not implemented).
