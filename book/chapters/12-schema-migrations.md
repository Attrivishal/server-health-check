# Chapter 12: Schema Migrations

In Chapter 11, we saw that `PostgresHistoryStore` refuses to start if the `checks` and `transitions` tables are missing from PostgreSQL. Unlike SQLite—where `HistoryStore` creates tables locally on a single file—a shared cloud database cannot rely on application containers casually altering tables every time they boot. **Schema migrations** solve this by turning database structure changes into versioned, repeatable, and controlled steps. This chapter explains schema migrations from first principles and traces `migrations/001_init.sql`, `src/migrate.py`, and the repository's one-off migration workflow.

## Schemas, DDL, DML, and Idempotent Migrations

SQL statements fall into two main categories:
- **DML (Data Manipulation Language):** Reads or modifies rows inside existing tables (`SELECT`, `INSERT`, `UPDATE`, `DELETE`). The monitor runs DML on every 9-second probe cycle.
- **DDL (Data Definition Language):** Creates or changes the structure (*schema*) of the database itself (`CREATE TABLE`, `CREATE INDEX`, `ALTER TABLE`, `DROP TABLE`).

A **migration** is a versioned DDL script—such as [`migrations/001_init.sql`](https://github.com/Attrivishal/server-health-check/blob/main/migrations/001_init.sql)—that moves a database from one known structural state to the next. Because deployment pipelines may re-run a step after a network blip, good migrations are **idempotent**: running the same script twice produces the exact same final schema without crashing. In `001_init.sql`, every statement uses `IF NOT EXISTS`:

```sql
CREATE TABLE IF NOT EXISTS checks (
    id BIGSERIAL PRIMARY KEY,
    timestamp TIMESTAMPTZ NOT NULL,
    service TEXT NOT NULL,
    status TEXT NOT NULL,
    latency_ms DOUBLE PRECISION NOT NULL,
    consecutive_failures INTEGER NOT NULL,
    detail TEXT NOT NULL
);
CREATE INDEX IF NOT EXISTS checks_timestamp_idx ON checks(timestamp);
```

Along with `transitions` and `transitions_timestamp_idx`, `001_init.sql` can be executed safely on an empty database or an already-migrated database without error.

## Inside `src/migrate.py` and Transaction Behavior

[`src/migrate.py`](https://github.com/Attrivishal/server-health-check/blob/main/src/migrate.py#L1-L49) is a dedicated, 49-line Python entry point (`python -m src.migrate`) designed to apply `migrations/001_init.sql` and exit cleanly:
1. `main()` resolves the database connection string via `resolve_database_url()` (supporting either `DATABASE_URL` or `DB_HOST`/`DB_PASSWORD` with `sslmode=require`) and locates `MIGRATION_FILE` (defaulting to `/app/migrations/001_init.sql`, copied into the container in `Dockerfile`).
2. `run_migrations()` checks that `database_url` is non-empty and the SQL file exists, raising `ValueError` immediately if either is missing.
3. It opens a `psycopg` connection (`with connect(database_url) as conn:`), runs `conn.execute(sql)`, and calls `conn.commit()`.

Because PostgreSQL supports **transactional DDL**, if any statement inside `001_init.sql` fails (for instance, due to a syntax error or permission denial), `conn.commit()` is never reached and PostgreSQL rolls back the entire migration cleanly—leaving no half-applied schema.

## Migration Ordering: One-Off Task vs. Application-Start Migrations

| Strategy | How It Works | Why This Repository Chose One-Off Migrations |
|---|---|---|
| **Auto-migrate inside app startup** | Every monitor container runs `CREATE/ALTER TABLE` when booting. | Dangerous at scale: multiple replicas race on DDL locks, and app runtime needs elevated schema-altering privileges. |
| **Separate migration step (`src/migrate.py`)** | A dedicated task runs `python -m src.migrate` and exits `0` *before* the app deploys. | **Chosen:** Eliminates race conditions, separates schema changes from traffic serving, and fails the deploy before broken containers roll out. |

In this repository, migrations run before tests or service updates in all three environments:
- **Docker Compose (`postgres-integration` profile, `[CI-VERIFIED]` / `[IMPLEMENTED]`):** Mounts `./migrations:/docker-entrypoint-initdb.d:ro` so Postgres initializes tables before `postgres-integration-test` runs.
- **GitHub Actions CI (`postgres-integration` job, `[CI-VERIFIED]`):** Applies `migrations/001_init.sql` to `postgres:16-alpine` before executing `tests/test_postgres_integration.py`.
- **AWS ECS (`[TERRAFORM SOURCE ONLY]` / `[NOT DEPLOYED]`):** [`infra/aws/ecs.tf`](https://github.com/Attrivishal/server-health-check/blob/main/infra/aws/ecs.tf#L27-L61) defines a dedicated `aws_ecs_task_definition.migrate` (`command = ["python", "-m", "src.migrate"]`, `readonlyRootFilesystem = true`, `drop = ["ALL"]`), and [`.github/workflows/deploy-aws-oidc.yml`](https://github.com/Attrivishal/server-health-check/blob/main/.github/workflows/deploy-aws-oidc.yml#L117-L139) runs `aws ecs run-task`, waits for `tasks-stopped`, and aborts the deployment if `exitCode != 0`.

## Schema Evolution, Backward Compatibility, and Rollback Limitations

This repository uses **forward-only migrations** (`001_init.sql` is the single initial schema). In real production systems, evolving a schema safely requires **backward compatibility**:
- **Safe (additive) change:** Adding a nullable column (`002_add_notes.sql`) allows old running monitor containers and new containers to coexist during a rolling deployment.
- **Unsafe (breaking) change:** Renaming or dropping a column breaks old code immediately and makes rolling back the application impossible without restoring a backup.

For that reason, production teams always take a **database snapshot/backup before destructive schema changes** (`[DOCUMENTED]` in `docs/production-requirements.md`, though RDS backup/restore has **not** been executed live on AWS).

## Production Scenario: A Failed Migration Blocks a Bad Rollout

Suppose an engineer adds a new SQL migration with a typo and triggers `deploy-aws-oidc.yml` (`[TERRAFORM SOURCE ONLY]` / `[NOT DEPLOYED]`). The workflow builds and scans the image, pushes it to ECR, and launches the one-off `migrate` ECS task. Inside `src/migrate.py`, PostgreSQL rejects the invalid SQL, rolls back the transaction, and exits with a non-zero exit code. Because the workflow checks `EXIT_CODE != "0"`, it aborts immediately **before** updating the running ECS service—leaving the healthy previous version of the monitor serving traffic untouched.

---

## 1. Chapter Summary
**Schema migrations** apply versioned, idempotent DDL (`migrations/001_init.sql` using `CREATE TABLE IF NOT EXISTS` and `CREATE INDEX IF NOT EXISTS`) inside a PostgreSQL transaction via [`src/migrate.py`](https://github.com/Attrivishal/server-health-check/blob/main/src/migrate.py). By running migrations in a dedicated step or one-off ECS task *before* updating the application service, deployments avoid DDL race conditions and block broken rollouts before live traffic is affected.

## 2. Key Terms
- **DDL vs. DML:** Structural database commands (`CREATE`, `ALTER`) versus row-level data commands (`SELECT`, `INSERT`).
- **Idempotent Migration:** A migration script that can be run multiple times safely without errors (`IF NOT EXISTS`).
- **Forward-Only Migration:** Advancing schemas through new numbered files (`001_...`, `002_...`) rather than relying on destructive rollbacks.
- **Transactional DDL:** PostgreSQL's ability to roll back failed schema changes atomically.

## 3. Architecture Decision
**Decision:** Isolate PostgreSQL schema initialization into a standalone `src/migrate.py` runner (invoked before tests in CI and as a one-off `migrate` ECS task in `deploy-aws-oidc.yml`) rather than running `CREATE TABLE` inside `PostgresHistoryStore.__init__()`.
**Why:** Prevents concurrent startup race conditions across replicas, enforces clean separation between schema management and app runtime, and stops failed migrations before new app containers roll out.

## 4. Failure Model
- **Missing `DATABASE_URL` / `DB_HOST`:** `run_migrations()` raises `ValueError` and exits non-zero.
- **Invalid SQL or unreachable DB:** PostgreSQL rolls back the transaction; `deploy-aws-oidc.yml` aborts before touching the ECS service.
- **Migration skipped before app start:** `PostgresHistoryStore._verify_schema()` detects missing tables and fails fast.

## 5. Production Exercise
Run the migration unit test in [`tests/test_monitor.py`](https://github.com/Attrivishal/server-health-check/blob/main/tests/test_monitor.py) and inspect [`migrations/001_init.sql`](https://github.com/Attrivishal/server-health-check/blob/main/migrations/001_init.sql):

```bash
python3 -m unittest tests.test_monitor.NetworkCheckTests.test_migrate_requires_database_url_and_executes_sql -v
```

Observe how `run_migrations()` rejects an empty `DATABASE_URL` with `ValueError` and executes + commits the SQL file when given a valid connector.

## 6. Interview Explanation
> *"We keep PostgreSQL schema changes in idempotent, versioned SQL files (`migrations/001_init.sql`) executed by a dedicated `src/migrate.py` runner before the application deploys—not inside app startup. Because PostgreSQL supports transactional DDL, a failed migration rolls back cleanly and exits non-zero, halting the ECS deployment before the running service is replaced."*

## 7. Review Questions
1. Why does `migrations/001_init.sql` use `CREATE TABLE IF NOT EXISTS` and `CREATE INDEX IF NOT EXISTS`?
2. Why is running migrations inside a one-off ECS task safer than running `CREATE TABLE` inside `PostgresHistoryStore.__init__()`?
3. Why can't you always simply roll back application code after a destructive database migration (like `DROP COLUMN`)?

## 8. Next Chapter Link
Next: **Chapter 13: Application & Supply-Chain Security** (`13-app-and-supply-chain-security.md`), where we examine HTTP Basic Auth (`hmac.compare_digest`), URL sanitization, Secrets Manager, Trivy, CodeQL, Checkov, and `SECURITY.md`.

## 9. Sources and Evidence
- **Migration runner & SQL schema:** [`src/migrate.py`](https://github.com/Attrivishal/server-health-check/blob/main/src/migrate.py) (`run_migrations`, `main`), [`migrations/001_init.sql`](https://github.com/Attrivishal/server-health-check/blob/main/migrations/001_init.sql) `[IMPLEMENTED AND TESTED]`
- **Migration & Postgres CI tests:** [`tests/test_monitor.py`](https://github.com/Attrivishal/server-health-check/blob/main/tests/test_monitor.py) (`test_migrate_requires_database_url_and_executes_sql`), [`tests/test_postgres_integration.py`](https://github.com/Attrivishal/server-health-check/blob/main/tests/test_postgres_integration.py), [`.github/workflows/tests.yml`](https://github.com/Attrivishal/server-health-check/blob/main/.github/workflows/tests.yml) (`postgres-integration`, run `53267281225`) `[CI-VERIFIED]`
- **ECS migration task & OIDC deploy step:** [`infra/aws/ecs.tf`](https://github.com/Attrivishal/server-health-check/blob/main/infra/aws/ecs.tf#L27-L61), [`.github/workflows/deploy-aws-oidc.yml`](https://github.com/Attrivishal/server-health-check/blob/main/.github/workflows/deploy-aws-oidc.yml#L117-L139) `[TERRAFORM SOURCE ONLY]` / `[NOT DEPLOYED]`
- **Not verified:** Live AWS ECS `run-task` execution of `src.migrate` against Amazon RDS, and live RDS backup/restore prior to schema changes.
