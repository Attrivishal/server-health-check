# Chapter 33: Scaling Beyond Ten Services

Every system has an architecture envelope—the range of load over which its design stays simple, fast, and predictable. `server-health-check` was intentionally built as a single-process Python monitor (`src/health_monitor.py`) backed by SQLite locally or a small PostgreSQL pool (`min_size=1`, `max_size=4`). For 3 to 50 targets, that simplicity is a major strength: zero distributed-coordination bugs, minimal memory (`128m` limit in `compose.yaml`), and easy debugging. Beyond that envelope—at 100, 1,000, or 10,000+ targets—single-process assumptions break in predictable ways.

This chapter analyzes the exact bottlenecks in the current implementation (`[IMPLEMENTED]`), traces what fails at each scale tier, and shows how to evolve the architecture incrementally without rewriting everything—labeling all proposed additions `[FUTURE IMPROVEMENT]` and all AWS infrastructure `[TERRAFORM SOURCE ONLY]` / `[NOT DEPLOYED]`.

## Where the Current Single-Process Architecture Bottlenecks

Inspecting `run_monitor()` in [`src/health_monitor.py`](https://github.com/Attrivishal/server-health-check/blob/main/src/health_monitor.py) reveals seven structural limits:

1. **Unbounded `ThreadPoolExecutor` sizing (`max_workers=len(services)`):** `run_monitor()` spawns one OS thread per configured service (`health-check` pool). At 10 services, 10 threads are trivial; at 10,000 services, 10,000 Python threads exceed container memory limits (`128m` in `compose.yaml`) and kernel thread/FD limits (`ulimit -n`).
2. **Synchronous per-check database writes:** Inside the `for service in services:` loop, `history.record_check(...)` executes a blocking SQLite or PostgreSQL write *one target at a time* after futures resolve. At 1,000+ targets per 9-second cycle (>111 writes/sec) and `PostgresHistoryStore` `max_size=4`, database latency directly stretches the monitoring cycle past `check_interval_seconds` and triggers `MonitorStale`.
3. **In-memory `ServiceState` & split-brain on replicas:** `states = {service.name: ServiceState() ...}` lives inside process RAM. Running two identical monitor replicas (`desired_count > 1` in ECS `[TERRAFORM SOURCE ONLY]`) causes **duplicate probes, duplicate alerts, and split-brain state**—each replica tracks its own `consecutive_failures`, `ever_healthy`, and `AlertManager` cooldowns, and restarts reset startup grace.
4. **Two-thread alert dispatch (`max_workers=2`):** `alert_executor` handles webhook retries with exponential backoff. If 500 services fail simultaneously during a network partition, 2 threads queue behind slow/timing-out webhooks, delaying notifications by minutes.
5. **Prometheus metric cardinality & `/metrics` rendering:** `Metrics` tracks 6 `monitor_service_status` series plus counters, latency averages/percentiles, and freshness per service (~15+ time series per target). At 10,000 targets, a single `/metrics` scrape generates 150,000+ time series in Python string formatting, risking scrape timeouts and single-Prometheus TSDB memory exhaustion.
6. **API concurrency on `DedicatedServer`:** `/api/status` queries recent history and renders JSON/HTML on `ThreadingHTTPServer` threads competing for the same SQLite lock or 4-connection PostgreSQL pool.
7. **Single-region vantage point:** A single monitor only measures reachability from one network location, missing regional DNS or edge routing failures.

## Scale Envelope: 10 vs. 100 vs. 1,000 vs. 10,000+ Targets

| Target Count | Cycle Write Rate (at 9s) | Primary Bottleneck in Current Code | Required Evolution |
| --- | --- | --- | --- |
| **~10 targets** | ~1.1 writes/s | None (`128m` RAM, 10 threads, SQLite/PG `max_size=4` handle easily) | Current `[IMPLEMENTED]` design is optimal |
| **~100 targets** | ~11 writes/s | Sequential `history.record_check()` + `status` queries on `max_size=4` | Batch DB inserts, raise pool size, cap `max_workers` `[FUTURE IMPROVEMENT]` |
| **~1,000 targets** | ~111 writes/s | 1,000 threads + `alert_executor` (2 workers) + single-process cycle drift | `asyncio` or bounded worker pool, SQS/DLQ alert outbox, partitioned shards `[FUTURE IMPROVEMENT]` |
| **10,000+ targets** | ~1,111 writes/s | Single PostgreSQL writer, single Prometheus TSDB, single-region egress | Consistent-hash sharding, Redis/PG state, Mimir/Thanos remote write, multi-region observers `[FUTURE IMPROVEMENT]` |

## Evolving the Architecture Incrementally (`[FUTURE IMPROVEMENT]`)

You do not need to throw away `evaluate_result()`, the six-state model, or Prometheus exposition to scale. Each bottleneck can be resolved in stages:

1. **Stage 1 — Bounded Concurrency & Batched Persistence (`[FUTURE IMPROVEMENT]`):** Replace `max_workers=len(services)` with a capped pool (or `asyncio` + `aiohttp`/non-blocking sockets) and batch `record_check` rows per cycle into a single PostgreSQL `executemany` / `COPY` transaction with backpressure.
2. **Stage 2 — Durable State & Worker Partitioning (`[FUTURE IMPROVEMENT]`):** Move `ServiceState` out of process RAM into **Redis** or an indexed **PostgreSQL** state table (`SELECT ... FOR UPDATE SKIP LOCKED` or lease-based distributed locks), and shard targets across $N$ stateless worker replicas using consistent hashing or partition keys—eliminating split-brain and duplicate alerts.
3. **Stage 3 — Outbox & SQS/DLQ Alerting (`[FUTURE IMPROVEMENT]`):** Instead of `alert_executor` (`max_workers=2`) calling webhooks inline, write transition events to an **alert outbox** table or **Amazon SQS** queue with a **Dead-Letter Queue (DLQ)** and dedicated consumer workers. Slow webhooks no longer back up probe cycles.
4. **Stage 4 — Sharded Prometheus, Mimir/Thanos, & Multi-Region Observers (`[FUTURE IMPROVEMENT]`):** Federate or shard Prometheus scrapers by monitor partition and stream samples via `remote_write` to **Grafana Mimir** or **Thanos** for long-term multi-terabyte storage. Deploy observer workers across multiple AWS regions (`[FUTURE IMPROVEMENT]`) with a `region` label and cross-region consensus rules to distinguish local network blips from global outages.

## Production Incident: Running Two Replicas Without Partitioning

An operator scales the ECS service (`[TERRAFORM SOURCE ONLY]` / `[NOT DEPLOYED]`) from `desired_count = 1` to `desired_count = 2` during a traffic spike, expecting high availability.

1. **Immediate effect:** Both tasks load the identical `services.json` target list and probe every target independently every 9 seconds—doubling load on targets and PostgreSQL.
2. **Split-brain alerts:** When a target flaps once, Replica A sees 2 failures and fires `unhealthy` to the webhook, while Replica B sees 1 failure + 1 timeout on a slightly different schedule and fires a second `unhealthy` alert 5 seconds later. Meanwhile, Prometheus scraping the ALB (`:9090`) alternates between Replica A and Replica B, causing `monitor_check_cycles_total` to jump backward on every scrape!
3. **Lesson:** Stateful single-process monitors **must not** be horizontally scaled with `desired_count > 1` until target partitioning (sharding) and shared state (`[FUTURE IMPROVEMENT]`) are implemented.

---

## 1. Chapter Summary
`server-health-check` is architected for simplicity at small-to-medium scale (`10`–`50` targets): one Python process, `max_workers=len(services)` threads, in-memory `ServiceState`, `max_workers=2` alert dispatch, and synchronous `HistoryStore` writes (`[IMPLEMENTED]`). Scaling to `100`, `1,000`, and `10,000+` targets hits thread, DB-write, alert-queue, Prometheus-cardinality, and split-brain limits—requiring batched writes, `asyncio`/bounded workers, Redis/PostgreSQL shared state with distributed leases, SQS/DLQ alert outboxes, Prometheus sharding with Mimir/Thanos, and multi-region observers (`[FUTURE IMPROVEMENT]`).

## 2. Key Terms
- **Split-Brain State:** Two uncoordinated replicas maintaining conflicting `ServiceState` and firing duplicate or contradictory alerts.
- **Backpressure:** Slowing or bounding upstream work when downstream storage or webhook delivery saturates.
- **Alert Outbox / DLQ:** Persisting alert events to a durable queue (`SQS` + Dead-Letter Queue) so webhook retries are decoupled from probe loops.
- **Metric Cardinality:** Total unique time series produced by metric names × label combinations; high cardinality exhausts Prometheus memory.

## 3. Architecture Decision
**Decision:** Keep the current implementation single-process with `ServiceState` in memory and synchronous `HistoryStore` writes rather than introducing Redis, SQS, or distributed locks upfront.
**Why:** Avoids distributed-systems complexity, operational cost, and failure modes for the current synthetic/portfolio scope while keeping `evaluate_result()` pure so state can later be externalized cleanly.

## 4. Failure Model
- **Unpartitioned `desired_count > 1`:** Causes duplicate probes, duplicate webhook alerts, and sawtooth Prometheus counters across scrapes.
- **1,000+ targets with `max_workers=len(services)` and `max_size=4` DB pool:** Exhausts container RAM (`128m`) and blocks probe loops on sequential DB writes, triggering `MonitorStale`.
- **Mass outage with `alert_executor` (`max_workers=2`):** Webhook backoff delays queue up behind 2 worker threads.

## 5. Production Exercise
Calculate the write and thread budget for your own target list using the constants in `src/health_monitor.py`:

1. Pick a target count $N \in \{10, 100, 1000\}$ and `check_interval_seconds = 9`.
2. Compute active probe threads (`N`), DB writes per second (`N / 9`), and Prometheus time series (`~15 * N`).
3. Identify at what $N$ sequential `record_check()` calls on a `max_size=4` PostgreSQL pool exceed the 9-second cycle budget.

## 6. Interview Explanation
> *"Our current monitor is intentionally a single-process Python service—`ThreadPoolExecutor(max_workers=len(services))` for probes, `max_workers=2` for webhook alerts, in-memory `ServiceState`, and a `max_size=4` PostgreSQL pool. That's ideal up to ~50 targets, and we explicitly avoid running `desired_count > 1` today because unpartitioned replicas would cause split-brain state and duplicate alerts. To scale to 1,000–10,000+ targets without rewriting the core state machine, we'd evolve in stages: bounded `asyncio` workers and batched DB writes, shared Redis/PostgreSQL state with sharded target partitions, an SQS/DLQ alert outbox, and Prometheus `remote_write` into Mimir or Thanos."*

## 7. Review Questions
1. Why does scaling `server-health-check` to `desired_count = 2` without partitioning break Prometheus counters and alert deduplication?
2. Why does `PostgresHistoryStore` (`max_size=4`) become a bottleneck before CPU does as target count grows?
3. How does an SQS + DLQ alert outbox (`[FUTURE IMPROVEMENT]`) prevent slow webhooks from delaying `service_check` cycles?

## 8. Next Chapter Link
Next: **Chapter 34: Architecture Review and Trade-Offs** (`34-architecture-review-and-trade-offs.md`), where we step back to evaluate every major design choice in the repository—what worked, what we sacrificed, and what we would change for different operational constraints.

## 9. Sources and Evidence
- **Current concurrency, state, pool, & alert limits:** [`src/health_monitor.py`](https://github.com/Attrivishal/server-health-check/blob/main/src/health_monitor.py) (`run_monitor`, `PostgresHistoryStore`, `AlertManager`, `Metrics`), [`compose.yaml`](https://github.com/Attrivishal/server-health-check/blob/main/compose.yaml) (`mem_limit: 128m`) `[IMPLEMENTED]`
- **Single-service ECS definition:** [`infra/aws/ecs.tf`](https://github.com/Attrivishal/server-health-check/blob/main/infra/aws/ecs.tf) `[TERRAFORM SOURCE ONLY]` / `[NOT DEPLOYED]`
- **Proposed scaling architecture:** Bounded `asyncio`/worker pools, batched DB writes, Redis/PostgreSQL shared state, distributed leases, SQS/DLQ outboxes, Mimir/Thanos `remote_write`, multi-region observers `[FUTURE IMPROVEMENT]`.
