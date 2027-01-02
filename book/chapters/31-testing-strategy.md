# Chapter 31: Testing Strategy

A monitoring system that silently misses an outage or pages operators on false alarms is worse than having no monitor at all. Because `server-health-check` combines a six-state lifecycle, concurrent probes, SQLite and PostgreSQL persistence, Prometheus metrics, an HTTP status console, Docker containers, Kubernetes manifests, and Terraform IaC, no single test type can validate the whole system. A sound **testing strategy** arranges fast, deterministic unit tests at the base, contract and integration tests in the middle, and bounded smoke and fault-injection tests at the top—so every layer verifies what the layers below it cannot.

This chapter examines the repository's complete testing strategy across [`tests/test_monitor.py`](https://github.com/Attrivishal/server-health-check/blob/main/tests/test_monitor.py), [`tests/test_postgres_integration.py`](https://github.com/Attrivishal/server-health-check/blob/main/tests/test_postgres_integration.py), [`scripts/scenario_smoke.sh`](https://github.com/Attrivishal/server-health-check/blob/main/scripts/scenario_smoke.sh), and [`.github/workflows/tests.yml`](https://github.com/Attrivishal/server-health-check/blob/main/.github/workflows/tests.yml).

## The Testing Pyramid in `server-health-check`

Rather than running slow Docker or Kubernetes setups for every small logic change, the repository organizes verification into four complementary layers:

1. **Unit & State-Machine Tests (`tests/test_monitor.py`, 41 tests):** Run in milliseconds with Python's standard-library `unittest` framework. They verify `evaluate_result()`, `AlertManager` deduplication and backoff, `Metrics` exposition, `HistoryStore` SQLite persistence, `load_configuration()`, `DedicatedServer` Basic Auth, and `run_migrations()` using deterministic inputs and dependency injection.
2. **Contract & Loopback Tests (`tests/test_monitor.py`):** Bind ephemeral `127.0.0.1` port-`0` HTTP/TCP servers (`DedicatedServer(0, ...)` and `ThreadingHTTPServer`) to verify real socket/HTTP framing, `/api/status` credential sanitization, and Prometheus metric series contracts without external network calls.
3. **Database Integration Tests (`tests/test_postgres_integration.py`, 1 test):** Opt-in (`SHC_RUN_POSTGRES_INTEGRATION=1` and `DATABASE_URL`) test executing `migrations/001_init.sql` and `PostgresHistoryStore` round-trips against a real `postgres:16-alpine` instance (`[CI-VERIFIED]`).
4. **End-to-End Smoke & Fault-Injection Tests (`compose-smoke`, `scenario-smoke`, `helm-kind-smoke`):** Verify the built container image, Docker Compose networking, `slowweb` fault injection, and Kubernetes `kind` deployment (`[CI-VERIFIED]`).

In total, the Python suite comprises **42 tests** (41 in `test_monitor.py` plus 1 opt-in test in `test_postgres_integration.py`), all discovered via `python -m unittest discover -s tests -v`.

## Test Isolation, Repeatability, and Dependency-Injection Seams

Tests become flaky when they depend on wall-clock time, fixed TCP ports, shared files, or external internet hosts. `tests/test_monitor.py` avoids flakiness through four deliberate **testability seams**:

- **Deterministic monotonic clock (`now_monotonic=`):** `evaluate_result()` accepts an explicit `now_monotonic` float so `StartupGraceTests` and state-transition tests can step across 15-second startup grace and 10-second outage windows instantly without `time.sleep()`.
- **Ephemeral temporary directories (`tempfile.TemporaryDirectory`):** SQLite `HistoryStore` tests and config-loading tests create isolated files inside temporary directories that are deleted automatically when the `with` block exits.
- **Injectable transport & connector seams:** `AlertManager(..., opener=opener)` accepts a fake HTTP opener to record alert payloads and simulate transient failures/retries without hitting a real webhook. Similarly, `run_migrations(..., connector=lambda _u: _FakeConn())` injects a fake database connection to verify SQL execution and `COMMIT` ordering without requiring PostgreSQL locally.
- **Loopback port `0` (`DedicatedServer(0, ...)`):** Binding port `0` lets the OS kernel assign an unused ephemeral port (`server._server.server_port`), preventing port-collision failures when tests run in parallel or back-to-back, with `try ... finally: server.stop(); history.close()` guaranteeing cleanup.

## Opt-In PostgreSQL Integration vs. Local Unit Runs

Running `python -m unittest discover -s tests -v` on a developer laptop without PostgreSQL running executes the 41 unit/loopback tests and skips `PostgresIntegrationTests` via `@unittest.skipUnless(os.getenv("SHC_RUN_POSTGRES_INTEGRATION") == "1" and os.getenv("DATABASE_URL"), ...)`. In CI (`postgres-integration` in `tests.yml`) and in Compose (`--profile postgres-integration` in `compose.yaml`), a real `postgres:16-alpine` container is started, `migrations/001_init.sql` is applied, and `tests/test_postgres_integration.py` verifies that `PostgresHistoryStore` writes and reads real `checks` and `transitions` rows.

## Coverage, Assertion Quality, and Bounded Waits

In `tests.yml`, the `unit-tests` job runs `coverage run -m unittest discover -s tests -v && coverage report -m` after `python -m compileall -q src test_support tests`. **Code coverage** measures which lines executed during tests—useful for spotting untested error branches—but high coverage alone does not prove correctness if assertions are weak.

Strong **assertion quality** checks exact contracts rather than just "no exception raised":
- `test_metrics_service_status_is_one_hot_and_updates` asserts that exactly one status label equals `1` and all other five equal `0`.
- `test_status_api_exposes_sanitized_targets_and_thresholds` asserts both that the sanitized URL is present and that `"supersecret"` does *not* appear anywhere in `json.dumps(data)`.

For asynchronous or containerized checks, `tests.yml` and `scripts/scenario_smoke.sh` use **bounded waits** (`30`–`120s` limits) and `EXIT` traps (`docker compose down -v --remove-orphans`) so failed runs print diagnostics and leave no orphaned containers.

## What the Test Suite Proves—and What It Does Not Prove

| Scope | What Is Verified | Status |
| --- | --- | --- |
| State machine, config, Basic Auth, SQLite, metrics, URL sanitization | 41 deterministic unit/loopback tests | `[IMPLEMENTED AND TESTED]` |
| Real PostgreSQL 16 schema & `PostgresHistoryStore` round-trip | `postgres-integration` CI job | `[CI-VERIFIED]` |
| Container boot, `/health`, `/api/status`, `/metrics`, `slowweb` faults | `compose-smoke` & `scenario-smoke` CI jobs | `[CI-VERIFIED]` |
| Helm chart lint & pod `/health` in Kubernetes | `helm-kind-smoke` CI job | `[CI-VERIFIED]` |
| Live AWS VPC, ALB, ECS Fargate, RDS, OIDC deployment | Not executed against live AWS | `[TERRAFORM SOURCE ONLY]` / `[NOT DEPLOYED]` |

As documented in `book/00-evidence-gaps.md`, `TESTING_SCENARIOS.md` still references an older count of 32 tests whereas the current suite contains 42 tests—a reminder that source code and CI output remain the primary authority over static prose.

## Production Incident: When Mocked Tests Pass While Real SQL Fails

Imagine a developer changes `PostgresHistoryStore.record_check()` to pass a Python `dict` directly to a parameterized SQL query without JSON serialization, or renames a column in `migrations/001_init.sql` without updating `src/health_monitor.py`.

If the repository relied *only* on unit tests with `_FakeConn`, every unit test would stay green because `_FakeConn.execute()` simply appends strings to a list without parsing SQL or checking PostgreSQL column types. Because `tests.yml` runs `postgres-integration` against a real `postgres:16-alpine` container after applying `migrations/001_init.sql`, that schema/query mismatch fails immediately in CI before reaching `main`.

---

## 1. Chapter Summary
`server-health-check` combines 41 fast, deterministic unit and loopback tests (`tests/test_monitor.py`) with 1 opt-in PostgreSQL integration test (`tests/test_postgres_integration.py`), Compose/fault-injection smoke tests (`compose-smoke`, `scenario-smoke`), and Helm/`kind` smoke tests (`helm-kind-smoke`) (`[CI-VERIFIED]`). Dependency-injection seams (`now_monotonic=`, `opener=`, `connector=`, port `0`) keep unit tests isolated and repeatable, while live AWS infrastructure remains `[TERRAFORM SOURCE ONLY]` and `[NOT DEPLOYED]`.

## 2. Key Terms
- **Testability Seam:** A parameter or interface (`now_monotonic`, `opener`, `connector`) allowing tests to swap real clocks, networks, or databases for deterministic substitutes.
- **Loopback Server:** An ephemeral HTTP/TCP server bound to `127.0.0.1:0` during a test to exercise real networking without external dependencies.
- **Opt-In Integration Test:** A test skipped by default unless explicit environment variables (`SHC_RUN_POSTGRES_INTEGRATION=1`, `DATABASE_URL`) are provided.
- **Code Coverage:** The percentage of source lines executed during a test run; necessary for visibility but not sufficient without strong assertions.

## 3. Architecture Decision
**Decision:** Keep unit tests dependency-free via standard-library `unittest` and injection seams, while isolating real PostgreSQL 16 and container smoke checks into gated CI jobs and opt-in Compose profiles.
**Why:** Developers get sub-second feedback locally without needing Docker or PostgreSQL running for every edit, while CI still proves real database, container, and Kubernetes integration on every push.

## 4. Failure Model
- **Port hardcoded instead of `0`:** Parallel or repeated test runs fail with `Address already in use`.
- **No `finally: server.stop()`:** A failing assertion leaks background `ThreadingHTTPServer` threads and hangs `unittest` exit.
- **Only mock DB tests run:** Schema drift between `migrations/001_init.sql` and `PostgresHistoryStore` goes undetected until `postgres-integration` executes real SQL.

## 5. Production Exercise
Run the full local unit-test suite with `coverage` (mirrors the `unit-tests` CI job) and observe the 41 passing tests plus the 1 expected skip when PostgreSQL env vars are unset:

```bash
python3 -m compileall -q src test_support tests && python3 -m unittest discover -s tests -v
```

## 6. Interview Explanation
> *"We structure testing in layers: 41 fast `unittest` tests in `tests/test_monitor.py` use deterministic `now_monotonic` injection, temporary directories, mock transport/connector seams, and port-`0` loopback servers to test the six-state machine, Basic Auth, metrics, and credential sanitization without flakiness. Above that, `tests/test_postgres_integration.py` runs against a real `postgres:16-alpine` service container with `migrations/001_init.sql`, and CI runs Docker Compose fault-injection (`slowweb`) and Helm/`kind` smoke tests—giving us end-to-end verification locally and in CI while keeping AWS as source-only until deployed."*

## 7. Review Questions
1. Why does `tests/test_monitor.py` pass `now_monotonic=` to `evaluate_result()` instead of calling `time.sleep()`?
2. What does `DedicatedServer(0, ...)` prevent in automated test suites?
3. Why is `PostgresIntegrationTests` guarded with `@unittest.skipUnless` instead of running unconditionally in `unittest discover`?

## 8. Next Chapter Link
Next: **Chapter 32: Operating the System in Production** (`32-operating-in-production.md`), where we walk through day-2 operations, reading dashboards and logs during incidents, rotating credentials, and managing backups and retention.

## 9. Sources and Evidence
- **Unit, loopback, & mock-seam tests:** [`tests/test_monitor.py`](https://github.com/Attrivishal/server-health-check/blob/main/tests/test_monitor.py) (41 tests) `[IMPLEMENTED AND TESTED]`
- **PostgreSQL integration test:** [`tests/test_postgres_integration.py`](https://github.com/Attrivishal/server-health-check/blob/main/tests/test_postgres_integration.py) (1 test, opt-in locally, `[CI-VERIFIED]` in `postgres-integration`)
- **CI test & coverage execution:** [`.github/workflows/tests.yml`](https://github.com/Attrivishal/server-health-check/blob/main/.github/workflows/tests.yml) (`unit-tests`, `postgres-integration`, `compose-smoke`, `scenario-smoke`, `helm-kind-smoke`) `[CI-VERIFIED]`
- **Documentation drift note:** `TESTING_SCENARIOS.md` mentions `32` tests; current suite has `42` tests (`book/00-evidence-gaps.md`).
- **AWS deployment boundary:** `[TERRAFORM SOURCE ONLY]` / `[NOT DEPLOYED]`.
