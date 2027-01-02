# Chapter 11: PostgreSQL and Connection Pooling

SQLite works well on a single developer machine, but it breaks down the moment an application moves into cloud containers. In cloud platforms such as Amazon ECS, containers run on ephemeral filesystems that vanish on every deployment and cannot easily be shared across tasks. Cloud deployments require a **client-server relational database** running over the network. In **Server Health Check**, that role is filled by **PostgreSQL 16** paired with `psycopg_pool.ConnectionPool`. This chapter explains PostgreSQL, connection pooling, fail-fast startup, SSL enforcement, and how `PostgresHistoryStore` operates.

## PostgreSQL from First Principles

**PostgreSQL** is a full client-server relational database management system. Unlike SQLite (which reads a local file), PostgreSQL runs as a dedicated server listening on TCP port `5432`. Inside a PostgreSQL server live **databases** (such as `healthcheck`), **schemas** (default `public`), **tables** (`checks` and `transitions` defined in [`migrations/001_init.sql`](https://github.com/Attrivishal/server-health-check/blob/main/migrations/001_init.sql)), and **indexes** (`checks_timestamp_idx` and `transitions_timestamp_idx`, which speed up time-range queries).

Every client interaction with PostgreSQL requires three steps before a single SQL statement can execute:
1. **TCP connection:** Establish a three-way handshake to port `5432`.
2. **TLS encryption:** Negotiate encrypted transport when SSL is required.
3. **Authentication:** Verify username and password credentials before opening a session.

Once connected, queries run inside **transactions**—committing atomically when `with self._pool.connection() as conn:` exits cleanly, or rolling back automatically if an exception occurs.

## Why `psycopg` and `psycopg_pool.ConnectionPool` Are Used

Opening a brand-new TCP connection, negotiating TLS, and authenticating to PostgreSQL every 9 seconds for every monitored service wastes CPU, adds network latency, and risks hitting PostgreSQL's connection limit (**connection exhaustion**). Instead, `requirements.txt` pins `psycopg[binary]==3.3.11` (the modern PostgreSQL driver for Python) and `psycopg-pool==3.3.4`.

A **connection pool** keeps a small set of already-authenticated database connections open and hands them out temporarily to threads that need to run SQL. In `PostgresHistoryStore` ([`src/health_monitor.py`](https://github.com/Attrivishal/server-health-check/blob/main/src/health_monitor.py#L243-L279)), the pool is strictly **bounded**:

```python
self._pool = pool_factory(
    conninfo=database_url,
    min_size=1,
    max_size=4,
    timeout=timeout,  # default 5.0 seconds
    open=True,
)
```

Keeping `min_size=1` and `max_size=4` ensures at least one warm connection is ready while guaranteeing that a single monitor container never opens more than four simultaneous PostgreSQL sessions. When `run_monitor()` shuts down, `history.close()` calls `self._pool.close()`, cleanly closing all pooled connections.

## Database URL Resolution (`DATABASE_URL` and `DB_HOST`)

`resolve_database_url()` ([`src/health_monitor.py`](https://github.com/Attrivishal/server-health-check/blob/main/src/health_monitor.py#L353-L368)) supports two ways to configure PostgreSQL:
1. **Direct `DATABASE_URL`:** Used in local Docker Compose (`compose.yaml` `postgres-integration` profile) and GitHub Actions CI (`tests.yml`), e.g., `postgresql://healthcheck:...@127.0.0.1:5432/healthcheck`.
2. **Component `DB_*` variables (`DB_HOST`, `DB_PORT`, `DB_NAME`, `DB_USER`, `DB_PASSWORD`, `DB_SSLMODE`):** Used in the AWS ECS task definition (`infra/aws/ecs.tf`), where AWS injects the DB password from Secrets Manager and `resolve_database_url()` safely URL-encodes credentials (`quote_plus`) and appends `?sslmode=require` by default.

## Fail-Fast Startup and No Silent SQLite Fallback

When `create_history_store()` ([`src/health_monitor.py`](https://github.com/Attrivishal/server-health-check/blob/main/src/health_monitor.py#L371-L392)) sees a non-empty `database_url`, it enforces two strict safety rules:
1. **Cloud authentication required:** Both `STATUS_AUTH_USER` and `STATUS_AUTH_PASSWORD` must be non-empty, or startup raises `ValueError` immediately.
2. **Schema verification (`_verify_schema`):** `PostgresHistoryStore` queries `information_schema.tables` to confirm both `checks` and `transitions` exist. If either table is missing, it closes the pool and raises `RuntimeError` rather than starting.

Why does the monitor **never silently fall back to SQLite** when PostgreSQL fails? In a cloud container, silent fallback would hide a broken database connection while writing all incident history to an ephemeral container disk that disappears on the next restart—causing silent data loss.

## Tracing `PostgresHistoryStore` Writes, Retention, and RDS Concepts

When `record_check()` or `record_transition()` runs, it borrows a connection via `with self._pool.connection() as conn, conn.cursor() as cur:`, executes parameterized `%s` SQL (preventing SQL injection), commits, and returns the connection to the pool. Note an important difference from Chapter 10: `PostgresHistoryStore.prune()` is currently a no-op (`return None`), meaning automated 30-day pruning is implemented for SQLite only (`[IMPLEMENTED]` in `HistoryStore`, not in `PostgresHistoryStore`).

In the repository's AWS Terraform (`[TERRAFORM SOURCE ONLY]` / `[NOT DEPLOYED]`), [`infra/aws/rds.tf`](https://github.com/Attrivishal/server-health-check/blob/main/infra/aws/rds.tf) configures Amazon RDS PostgreSQL 16 with:
- **`manage_master_user_password = true`:** AWS Secrets Manager generates and rotates the master password so no DB password is stored in Terraform state.
- **`rds.force_ssl = 1`:** Enforces encrypted TLS connections via DB parameter group, matching `DB_SSLMODE=require`.
- **`storage_encrypted = true` & `backup_retention_period = 7`:** Enables encryption at rest and automated 7-day RDS backups (though live RDS snapshot restore has **not** been executed).

## Pool Saturation, Write Failures, and SQLite vs. PostgreSQL vs. Redis

If PostgreSQL becomes unreachable or stalls longer than `timeout=5.0` seconds, `self._pool.connection()` raises a pool timeout exception rather than blocking forever or spawning unlimited connections. Compare the three storage technologies in this repository:
- **SQLite (`HistoryStore`):** Single local file, auto-pruned (`30` days), ideal for local single-container runs.
- **PostgreSQL (`PostgresHistoryStore`):** Shared client-server RDBMS with bounded `psycopg_pool`, TLS, and durable cloud storage.
- **Redis (`compose.yaml`):** In-memory store currently used only as a monitored TCP target (`:6379`), not as history storage.

## Production Scenario: Database Outage and Pool Saturation

During a maintenance window, a PostgreSQL instance restarts and stops accepting connections on port `5432` for 20 seconds. Inside a running `PostgresHistoryStore`, `record_check()` attempts to borrow a healthy connection from `self._pool`; after `timeout=5.0` seconds, `psycopg_pool` raises a timeout error instead of hanging the process or leaking connections. If the monitor itself starts up while PostgreSQL is still offline—or before `migrations/001_init.sql` has been applied—`PostgresHistoryStore.__init__()` fails fast at startup and exits, allowing ECS or Docker to surface the database problem immediately rather than silently dropping cloud telemetry into SQLite.

---

## 1. Chapter Summary
**PostgreSQL 16** provides durable, multi-connection cloud persistence through `PostgresHistoryStore` (`src/health_monitor.py`). Using `psycopg` and a bounded `psycopg_pool.ConnectionPool` (`min_size=1`, `max_size=4`, `timeout=5.0`), the monitor reuses authenticated TLS connections across 9-second probe cycles, resolves `DATABASE_URL` or `DB_*` environment variables (`sslmode=require`), verifies schema presence on startup, and fails fast without ever falling back silently to SQLite.

## 2. Key Terms
- **`psycopg` / `psycopg_pool`:** Modern Python PostgreSQL driver and bounded connection pool.
- **Connection Pool Saturation:** When all `max_size` (`4`) connections are busy longer than `timeout` (`5.0s`).
- **Fail-Fast Startup:** Exiting immediately at boot when required DB connectivity, schema, or auth is missing.
- **SSL Enforcement (`sslmode=require` / `rds.force_ssl`):** Requiring encrypted TLS connections between client and database.

## 3. Architecture Decision
**Decision:** Use a bounded `psycopg_pool.ConnectionPool(min_size=1, max_size=4)` and fail startup immediately if PostgreSQL or its schema is unavailable, with zero fallback to SQLite.
**Why:** Reuses expensive TCP/TLS/auth sessions across probe cycles, caps RDS connection pressure, and guarantees cloud telemetry is never silently lost in container-local SQLite files.

## 4. Failure Model
- **Missing `checks`/`transitions` tables:** `_verify_schema()` closes the pool and raises `RuntimeError`.
- **Missing `STATUS_AUTH_*` in cloud mode:** `create_history_store()` raises `ValueError` before opening servers.
- **Database stall (`> 5.0s`):** Pool checkout times out instead of hanging threads indefinitely.

## 5. Production Exercise
Run the mocked PostgreSQL pool and fail-fast unit tests in [`tests/test_monitor.py`](https://github.com/Attrivishal/server-health-check/blob/main/tests/test_monitor.py) and inspect the CI-only integration test in [`tests/test_postgres_integration.py`](https://github.com/Attrivishal/server-health-check/blob/main/tests/test_postgres_integration.py):

```bash
python3 -m unittest tests.test_monitor.ReliabilityAndShutdownTests.test_create_history_store_never_falls_back_to_sqlite tests.test_monitor.ReliabilityAndShutdownTests.test_postgres_store_missing_schema_fails_fast_and_closes_pool tests.test_monitor.ReliabilityAndShutdownTests.test_postgres_store_uses_pool_factory_and_closes_cleanly -v
```

You can also run the full live PostgreSQL 16 integration profile locally with Docker via `docker compose --profile postgres-integration up --abort-on-container-exit --exit-code-from postgres-integration-test`.

## 6. Interview Explanation
> *"In cloud mode, `PostgresHistoryStore` uses `psycopg_pool.ConnectionPool` bounded to 1–4 connections so we reuse TCP/TLS sessions across 9-second probe cycles instead of reconnecting on every write. On startup, `create_history_store()` requires Basic Auth credentials, verifies `checks` and `transitions` tables exist, and fails fast—never silently falling back to SQLite where ephemeral container disks would lose incident history."*

## 7. Review Questions
1. Why does `PostgresHistoryStore` use `psycopg_pool.ConnectionPool` with `max_size=4` instead of opening a new connection per `record_check()`?
2. What three checks must pass in `create_history_store()` and `PostgresHistoryStore` before cloud mode starts?
3. Why is silent fallback from PostgreSQL to SQLite dangerous in a containerized cloud environment?

## 8. Next Chapter Link
Next: **Chapter 12: Schema Migrations** (`12-schema-migrations.md`), where we examine `migrations/001_init.sql`, `src/migrate.py`, idempotent DDL, and why migrations run in a separate one-off ECS task before deployment.

## 9. Sources and Evidence
- **`PostgresHistoryStore`, `resolve_database_url`, `create_history_store`:** [`src/health_monitor.py`](https://github.com/Attrivishal/server-health-check/blob/main/src/health_monitor.py#L243-L392) `[IMPLEMENTED AND TESTED]`
- **Pinned PostgreSQL packages:** [`requirements.txt`](https://github.com/Attrivishal/server-health-check/blob/main/requirements.txt) (`psycopg[binary]==3.3.11`, `psycopg-pool==3.3.4`) `[IMPLEMENTED AND TESTED]`
- **PostgreSQL unit & CI integration tests:** [`tests/test_monitor.py`](https://github.com/Attrivishal/server-health-check/blob/main/tests/test_monitor.py), [`tests/test_postgres_integration.py`](https://github.com/Attrivishal/server-health-check/blob/main/tests/test_postgres_integration.py), [`.github/workflows/tests.yml`](https://github.com/Attrivishal/server-health-check/blob/main/.github/workflows/tests.yml) (`postgres-integration` job, run `53267281225`) `[CI-VERIFIED]`
- **AWS RDS & Secrets Manager configuration:** [`infra/aws/rds.tf`](https://github.com/Attrivishal/server-health-check/blob/main/infra/aws/rds.tf), [`infra/aws/ecs.tf`](https://github.com/Attrivishal/server-health-check/blob/main/infra/aws/ecs.tf) `[TERRAFORM SOURCE ONLY]` / `[NOT DEPLOYED]`
- **Not verified:** Live AWS RDS `manage_master_user_password` rotation, live `rds.force_ssl=1` handshakes, and live RDS snapshot backup/restore execution.
