# Chapter 10: SQLite and Local Persistence

In Chapter 9, we saw that restarting the monitor process wipes out in-memory `ServiceState` and `Metrics`. If all probe results lived only in RAM, an operator inspecting `/api/status` after a container restart—or investigating an outage from two hours ago—would see an empty timeline. To preserve probe checks and state transitions across restarts and queries, the monitor needs **durable persistence**. This chapter introduces relational storage from first principles and examines how **SQLite** and `HistoryStore` power local persistence in **Server Health Check**.

## Persistence Fundamentals: Tables, SQL, Transactions, and Locks

**Durable storage** writes data to disk so it survives process exits and restarts. A **relational database** organizes data into **tables** (similar to spreadsheets) made of typed **columns** and individual **rows**. Programs interact with those tables using **SQL (Structured Query Language)**—for example, `INSERT` to add rows, `SELECT` to read them, and `DELETE` to remove old records.

To prevent half-written data if a crash occurs mid-operation, databases group changes into **transactions**. A transaction guarantees *all-or-nothing* execution: either every statement succeeds and is saved permanently (**commit**), or any failure cancels the entire batch (**rollback**). When multiple threads try to write at the same time, **database locks** coordinate access so concurrent writes do not corrupt the file.

## SQLite and `sqlite3` Architecture

**SQLite** is an embedded relational database engine built directly into Python's standard library (`sqlite3`). Unlike PostgreSQL or MySQL, SQLite has **no separate server process** and requires no network port or password: the entire database lives in a single file on disk (such as `/var/lib/server-health-check/history.sqlite3` in [`compose.yaml`](https://github.com/Attrivishal/server-health-check/blob/main/compose.yaml#L68)).

Because SQLite runs inside the application process, it is zero-configuration and fast for single-node local workloads. However, SQLite allows only **one writer at a time** at the file level—making it ideal for a local single-container monitor, but unsuitable for multi-instance cloud clusters.

## Inside `HistoryStore` (`src/health_monitor.py`)

`HistoryStore` ([`src/health_monitor.py`](https://github.com/Attrivishal/server-health-check/blob/main/src/health_monitor.py#L176-L242)) manages two SQLite tables created on initialization:
- **`checks`:** Stores every probe result (`id`, `timestamp`, `service`, `status`, `latency_ms`, `consecutive_failures`, `detail`).
- **`transitions`:** Stores state-change events (`id`, `timestamp`, `service`, `event`, `status`, `detail`).

```python
def record_check(self, service: str, status: str, latency: float, failures: int, detail: str) -> None:
    with self._lock, closing(sqlite3.connect(self.path)) as conn, conn:
        conn.execute(
            "INSERT INTO checks(timestamp,service,status,latency_ms,consecutive_failures,detail) VALUES(?,?,?,?,?,?)",
            (utc_now(), service, status, latency, failures, detail),
        )
```

Notice three important implementation details:
1. **Parameterized SQL (`?` placeholders):** Prevents SQL injection even if `detail` contains arbitrary error text.
2. **`self._lock` (`threading.Lock`):** Serializes writes and reads across the probe loop thread and `DedicatedServer` HTTP threads (`recent()`), preventing SQLite `database is locked` errors.
3. **Short-lived committed connections:** `with closing(sqlite3.connect(self.path)) as conn, conn:` opens the connection, commits on clean exit (or rolls back on error), and closes the handle immediately—so `HistoryStore.close()` is a simple no-op.

## Tracing a Probe Check, Transition, and Retention Pruning

1. **Probe check:** After `evaluate_result()` finishes, `run_monitor()` calls `history.record_check(...)`, inserting a UTC ISO-8601 row into `checks`.
2. **Transition:** When `transition` is non-`None` (`ready`, `unhealthy`, `recovered`, etc.), `history.record_transition(...)` inserts a row into `transitions`.
3. **Retention & `HISTORY_RETENTION_DAYS`:** By default, `HISTORY_RETENTION_DAYS` is `30` (validated between `1` and `3650` in `run_monitor()`). When `create_history_store()` initializes `HistoryStore`, it immediately runs `store.prune()`, deleting rows older than `30` days (`retention_days * 86400` seconds) from both `checks` and `transitions` so the local SQLite file does not grow unboundedly.
4. **Querying for `/api/status`:** `DedicatedServer` calls `history.recent(limit=100)`, returning the newest `checks` and `transitions` ordered by `id DESC`.

## Container Filesystems vs. Docker Volumes

Inside a container, files written to the container's writable layer (such as `/tmp/server-health-history.sqlite3` if `DATABASE_PATH` is left at its standalone default) **disappear forever** when the container is removed or recreated. In [`compose.yaml`](https://github.com/Attrivishal/server-health-check/blob/main/compose.yaml#L58-L68), `monitor` mounts a **named Docker volume** (`monitor-data:/var/lib/server-health-check`) and sets `DATABASE_PATH: /var/lib/server-health-check/history.sqlite3`. That volume survives `docker compose restart` and container recreation—until someone runs `docker compose down -v`, which explicitly deletes volumes.

## Comparing SQLite, PostgreSQL, and Redis

| Feature | SQLite (`HistoryStore`) | PostgreSQL (`PostgresHistoryStore`) | Redis (Target in `compose.yaml`) |
|---|---|---|---|
| **Architecture** | Embedded single-file DB | Client-server relational DB | In-memory key-value store |
| **Concurrency** | Single writer (`_lock`) | Multi-writer connection pool | Single-threaded event loop |
| **Role in This Repo** | Local/default history | Cloud persistence (`DATABASE_URL`) | Monitored TCP target (`:6379`) |
| **Multi-Container Cloud?** | No (local disk only) | Yes (shared RDS instance) | Optional future lock/queue (`[FUTURE IMPROVEMENT]`) |

## Scale Limitations, Write Failures, and Backup Concepts

- **Write failures:** If the disk fills up or permissions fail, `sqlite3.connect` / `execute` raises `sqlite3.Error`, rolling back the uncommitted transaction.
- **Pruning timing:** `prune()` runs on startup in `create_history_store()`, not on a background timer during long-running uptimes.
- **Backups:** Because SQLite is a single file, backing it up safely requires copying it while no write lock is held (or using SQLite's backup API) rather than copying raw bytes mid-transaction.
- **Cloud scale limit:** Containerized cloud tasks (like ECS Fargate, which is `[TERRAFORM SOURCE ONLY]` / `[NOT DEPLOYED]`) have ephemeral disks—making SQLite unsuitable for cloud persistence, which is why Chapter 11 introduces PostgreSQL.

## Production Scenario: Recreating the Container Without Losing History

An operator upgrades the monitor image and runs `docker compose up -d --build monitor`. Docker stops the old container, removes it, and starts a new container using the existing `monitor-data` volume. During startup, `create_history_store()` opens `/var/lib/server-health-check/history.sqlite3`, runs `prune()` to clear records older than 30 days, and immediately serves the last 100 checks and transitions on `:8088/api/status`. Had the operator stored the database inside `/tmp` without a volume, every historical incident record would have vanished.

---

## 1. Chapter Summary
**SQLite** provides zero-configuration local persistence in `HistoryStore` (`src/health_monitor.py`) via two tables—`checks` and `transitions`—protected by `threading.Lock` and committed per write. `HISTORY_RETENTION_DAYS` (default `30`) bounds disk growth via `store.prune()` on startup, and Docker Compose persists the file across container recreations using the named `monitor-data` volume.

## 2. Key Terms
- **SQLite (`sqlite3`):** An embedded, file-based relational database with no separate server process.
- **Transaction:** An atomic unit of SQL work that either commits completely or rolls back on failure.
- **Retention Pruning (`prune()`):** Deleting historical records older than `HISTORY_RETENTION_DAYS` (`30`).
- **Named Volume (`monitor-data`):** Docker-managed persistent storage that survives container replacement.

## 3. Architecture Decision
**Decision:** Use SQLite (`HistoryStore`) with a `threading.Lock` and parameterized `?` queries as the local/default persistence backend, mounted on a named Docker volume.
**Why:** Gives developers and CI zero-setup durable history without running a separate database server locally, while keeping cloud PostgreSQL optional when `DATABASE_URL` is provided.

## 4. Failure Model
- **Concurrent thread writes:** Serialized by `self._lock` in `HistoryStore` to avoid `database is locked` errors.
- **Container deleted without volume:** Local SQLite file is lost unless mounted on `monitor-data`.
- **`down -v` or disk corruption:** Destroys local history; multi-host HA requires PostgreSQL.

## 5. Production Exercise
Run the SQLite persistence unit test in [`tests/test_monitor.py`](https://github.com/Attrivishal/server-health-check/blob/main/tests/test_monitor.py):

```bash
python3 -m unittest tests.test_monitor.FoundationTests.test_history_persists_checks_and_transitions -v
```

Inspect `HistoryStore` (`src/health_monitor.py` L176–L242) and trace how `recent()` limits results between `1` and `1000` rows ordered by `id DESC`.

## 6. Interview Explanation
> *"For local operation, `HistoryStore` uses Python's `sqlite3` to persist `checks` and `transitions` in a single file mounted on a Docker named volume (`monitor-data`), with `threading.Lock` serializing concurrent threads and parameterized SQL preventing injection. On startup, `prune()` enforces a 30-day `HISTORY_RETENTION_DAYS` window. Because SQLite is single-writer and local to one host's disk, cloud deployments switch to fail-fast PostgreSQL instead."*

## 7. Review Questions
1. Why does `HistoryStore` wrap every `sqlite3.connect()` call with `self._lock`?
2. What happens to `history.sqlite3` when you run `docker compose up -d --force-recreate monitor` versus `docker compose down -v`?
3. When does `store.prune()` execute in `src/health_monitor.py`?

## 8. Next Chapter Link
Next: **Chapter 11: PostgreSQL and Connection Pooling** (`11-postgresql-and-connection-pooling.md`), where we examine `PostgresHistoryStore`, `psycopg_pool.ConnectionPool`, fail-fast startup, and why silent fallback to SQLite is forbidden in cloud mode.

## 9. Sources and Evidence
- **SQLite `HistoryStore` & `create_history_store`:** [`src/health_monitor.py`](https://github.com/Attrivishal/server-health-check/blob/main/src/health_monitor.py) (`HistoryStore` L176–L242, `create_history_store` L375–L392, `HISTORY_RETENTION_DAYS` L937–L939) `[IMPLEMENTED AND TESTED]`
- **Docker volume & path config:** [`compose.yaml`](https://github.com/Attrivishal/server-health-check/blob/main/compose.yaml#L58-L68) (`monitor-data`, `DATABASE_PATH`) `[IMPLEMENTED AND TESTED]` / `[CI-VERIFIED]`
- **SQLite persistence test:** [`tests/test_monitor.py`](https://github.com/Attrivishal/server-health-check/blob/main/tests/test_monitor.py) (`test_history_persists_checks_and_transitions`) `[IMPLEMENTED AND TESTED]` / `[CI-VERIFIED]`
- **Cloud infrastructure status:** [`infra/aws/`](https://github.com/Attrivishal/server-health-check/tree/main/infra/aws) and [`infra/bootstrap/`](https://github.com/Attrivishal/server-health-check/tree/main/infra/bootstrap) are `[TERRAFORM SOURCE ONLY]` and `[NOT DEPLOYED]`.
- **Not verified:** Live high-concurrency SQLite write contention beyond single-container Compose testing, and automated runtime backup/restore of SQLite files.
