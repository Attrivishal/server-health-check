# Chapter 34: Architecture Review and Trade-Offs

Every engineering design is a bundle of deliberate trade-offs. Choosing Python's standard library over FastAPI reduces supply-chain surface area at the cost of manual HTTP routing; choosing ECS Fargate over EKS reduces cluster operations at the cost of AWS-specific task definitions; choosing S3 native state locking over DynamoDB simplifies bootstrap at the cost of requiring Terraform >= 1.10. A mature **architecture review** evaluates each choice honestly—separating what is proven from what is source-only, identifying what should stay, and knowing what must change as requirements grow.

This chapter conducts a full-system review of `server-health-check`, strictly separating `[IMPLEMENTED]`, `[IMPLEMENTED AND TESTED]`, `[CI-VERIFIED]`, `[TERRAFORM SOURCE ONLY]` / `[NOT DEPLOYED]`, and `[FUTURE IMPROVEMENT]` components.

## Verification Ledger Across the Whole System

| Subsystem | Status | Key Evidence |
| --- | --- | --- |
| Python runtime, six-state machine, SQLite, Basic Auth, URL sanitization, `src.migrate` | `[IMPLEMENTED AND TESTED]` | `src/health_monitor.py`, `src/migrate.py`, 41 tests in `tests/test_monitor.py` |
| PostgreSQL 16 integration, Compose smoke, `slowweb` fault injection, Helm/`kind` smoke, Ruff, Trivy, TFLint, Checkov, CodeQL | `[CI-VERIFIED]` | `.github/workflows/tests.yml` (run `53267281225`), `codeql.yml` (run `53267281188`) |
| Grafana dashboards, Prometheus alert/SLO rules, Statuspage UI (`src/status_ui.py`) | `[IMPLEMENTED]` | `observability/`, `src/status_ui.py` (`promtool test rules` & visual Grafana UI `[REQUIRES VERIFICATION]`) |
| VPC, ALB, ECS Fargate, RDS PostgreSQL, ECR, Secrets Manager, S3/KMS bootstrap, GitHub OIDC deploy | `[TERRAFORM SOURCE ONLY]` / `[NOT DEPLOYED]` | `infra/bootstrap/`, `infra/aws/`, `.github/workflows/deploy-aws-oidc.yml` |
| GitHub repo rulesets / native secret scanning | `[REQUIRES VERIFICATION]` | Configured in GitHub platform settings, not local files |
| `asyncio` workers, Redis/PG shared state, SQS/DLQ outbox, OIDC/SSO UI auth, Alertmanager, SBOM export | `[FUTURE IMPROVEMENT]` | Documented in `docs/threat-model.md` and Chapter 33 |

## Component-by-Component Trade-Off Evaluation

### 1. Application Core (Python 3.12, Threads, HTTP/TCP Probing, Six-State Machine)
- **Choice & Alternative:** Standard-library Python (`urllib.request`, `socket.create_connection`, `ThreadingHTTPServer`, `ThreadPoolExecutor`) instead of FastAPI/Requests or Go/Rust.
- **Trade-Off:** Zero web-framework CVEs and readable code, at the cost of `max_workers=len(services)` thread scaling limits (`>100`–`1,000` targets) and no protocol-specific Redis/SQL probes (TCP checks prove port reachability, not query health).
- **Verdict:** **Keep** `evaluate_result()` and standard-library probes for small/medium scale; **replace** `ThreadPoolExecutor(max_workers=len(services))` with bounded `asyncio` workers at large scale (`[FUTURE IMPROVEMENT]`).

### 2. Persistence & Migrations (SQLite, PostgreSQL, `psycopg_pool`, `src/migrate.py`)
- **Choice & Alternative:** Local SQLite (`HistoryStore`) for zero-dependency single-node runs; fail-fast PostgreSQL (`PostgresHistoryStore` with `psycopg_pool` `min_size=1`, `max_size=4`, `timeout=5.0`) and standalone `src/migrate.py` (`001_init.sql`) instead of silent SQLite fallback or ORMs/Alembic.
- **Trade-Off:** Eliminates silent data loss in cloud containers and avoids ORM overhead, at the cost of synchronous per-check writes and forward-only SQL migrations.
- **Verdict:** **Keep** fail-fast startup and separate migration execution; **add** batched `executemany`/`COPY` writes at 100+ targets (`[FUTURE IMPROVEMENT]`).

### 3. Alerting, Metrics, & UI (Webhooks, Prometheus, Grafana, Statuspage)
- **Choice & Alternative:** Best-effort webhook `AlertManager` (`max_workers=2`), Prometheus pull `/metrics` with one-hot `monitor_service_status`, provisioned Grafana, and a zero-dependency HTML/JS `src/status_ui.py` behind optional HTTP Basic Auth instead of Alertmanager + React SPA + OIDC.
- **Trade-Off:** Fast, self-contained, and low-footprint (`128m` RAM), at the cost of best-effort webhooks (no DLQ), no multi-tenant SSO/OIDC on the UI (`docs/threat-model.md`), and single-Prometheus TSDB limits.
- **Verdict:** **Keep** one-hot Prometheus metrics and `/api/status` sanitization; **add** Alertmanager or SQS/DLQ outbox and OIDC/SSO before public multi-team exposure (`[FUTURE IMPROVEMENT]`).

### 4. Packaging & Orchestration (Docker, Compose, Helm/Kubernetes, ECS/Fargate, RDS, Terraform, OIDC, CI/CD)
- **Choice & Alternative:** Hardened non-root `python:3.12-slim` container (`10001:10001`, read-only rootfs in Helm/ECS), Docker Compose (`compose.yaml`, `compose.public.yaml`) for local runs, Helm chart (`kind`-tested) for Kubernetes portability, and ECS Fargate + RDS + S3 native locking + GitHub OIDC (`[TERRAFORM SOURCE ONLY]` / `[NOT DEPLOYED]`) instead of EKS or DynamoDB lock tables + static IAM keys.
- **Trade-Off:** ECS Fargate avoids EKS control-plane cost and maintenance, and OIDC eliminates static AWS keys; however, Compose/Helm/ECS drift must be kept aligned, and the AWS stack incurs real NAT/RDS/ALB cost once deployed.
- **Verdict:** **Keep** non-root immutable `sha-*` containers, OIDC, and the 12-job CI/DevSecOps pipeline; **move** to EKS or partitioned ECS workers only when target volume or multi-service orchestration justifies the operational overhead (`[FUTURE IMPROVEMENT]`).

## Production Review: Evaluating Readiness Before Going Live on AWS

Before flipping `infra/bootstrap/` and `infra/aws/` from `[TERRAFORM SOURCE ONLY]` to live production, an architecture review board checks four non-negotiable gates from `docs/threat-model.md`:

1. **Identity & Exposure:** Replace Basic Auth on `/` and `/metrics` with Cognito/OIDC or private VPC-only access (`[FUTURE IMPROVEMENT]`), and confirm ACM TLS certificates for the ALB (`[TERRAFORM SOURCE ONLY]`).
2. **State & Migration:** Bootstrap S3/KMS remote state (`infra/bootstrap/`), run `src.migrate` before starting ECS tasks, and enable automated RDS backups (`[TERRAFORM SOURCE ONLY]`).
3. **Alert Redundancy:** Add Alertmanager or a secondary notification channel so `AlertDeliveryFailed` never leaves `MonitorStale` or `ServiceUnhealthy` unseen (`[FUTURE IMPROVEMENT]`).
4. **Scale Guardrail:** Keep `desired_count = 1` until target partitioning and shared state exist (`[FUTURE IMPROVEMENT]`).

---

## 1. Chapter Summary
`server-health-check` achieves high reliability and security clarity for its intended small-to-medium scope by favoring standard-library Python, fail-fast PostgreSQL, non-root containers, one-hot Prometheus metrics, and a 12-job CI/DevSecOps pipeline (`[IMPLEMENTED AND TESTED]` / `[CI-VERIFIED]`). Its AWS ECS/RDS/ALB/OIDC architecture is cleanly structured in Terraform (`[TERRAFORM SOURCE ONLY]` / `[NOT DEPLOYED]`), while large-scale concurrency, shared state, SQS/DLQ outboxes, and SSO authentication are intentionally deferred (`[FUTURE IMPROVEMENT]`).

## 2. Key Terms
- **Architecture Envelope:** The load and operational range over which a design remains simple, fast, and safe before bottlenecks require structural changes.
- **Fail-Fast Startup:** Refusing to boot with degraded/ephemeral fallbacks (`PostgresHistoryStore` without silent SQLite fallback) so misconfigurations surface immediately.
- **Evidence Ledger:** An explicit mapping from every architectural claim to its verification status (`[IMPLEMENTED]`, `[CI-VERIFIED]`, `[TERRAFORM SOURCE ONLY]`, `[FUTURE IMPROVEMENT]`).

## 3. Architecture Decision
**Decision:** Optimize for operational simplicity, zero-framework supply-chain hygiene, and strict CI/DevSecOps verification today rather than premature distributed systems (Kafka/SQS/Redis/EKS).
**Why:** Keeps the system understandable, testable in seconds, and runnable in `128m` RAM while preserving clean boundaries (`evaluate_result()`, `HistoryStore` interface, containerized `src.migrate`) for future scale.

## 4. Failure Model
- **Unverified assumptions treated as live:** Mistaking `[TERRAFORM SOURCE ONLY]` AWS files for deployed, load-tested production infrastructure.
- **Premature horizontal scaling:** Raising ECS `desired_count > 1` before externalizing `ServiceState` causes split-brain alerts.
- **Exposed Basic Auth UI on public internet:** Using Basic Auth without HTTPS/OIDC exposes credentials and lacks enterprise SSO (`docs/threat-model.md`).

## 5. Production Exercise
Audit your own readiness checklist against `docs/threat-model.md` and `book/00-verification-status.md`:

1. List three subsystems that are `[CI-VERIFIED]` today.
2. List three AWS components that remain `[TERRAFORM SOURCE ONLY]` / `[NOT DEPLOYED]`.
3. Name the first two `[FUTURE IMPROVEMENT]` changes required before scaling past 100 targets or exposing `/` publicly.

## 6. Interview Explanation
> *"If you review `server-health-check` end to end, every choice trades premature complexity for clarity and verifiable safety. We chose standard-library Python over FastAPI to minimize CVEs, fail-fast PostgreSQL over silent SQLite fallback, non-root `10001:10001` containers, and ECS Fargate with keyless GitHub OIDC over EKS or static IAM keys. We're equally clear about the limits: 41 unit tests plus Compose, `slowweb`, Postgres 16, and `kind` smoke tests are CI-verified, whereas the AWS Terraform layer is source-only and not deployed, and scaling past ~100 targets or multi-replica HA requires bounded `asyncio` workers, shared state, and an alert outbox."*

## 7. Review Questions
1. Why is `server-health-check`'s choice of Python standard library over FastAPI a deliberate security/maintenance trade-off rather than just a stylistic preference?
2. Which parts of the project are `[CI-VERIFIED]` today, and which remain `[TERRAFORM SOURCE ONLY]` / `[NOT DEPLOYED]`?
3. What three architectural changes should remain intact versus change when scaling from 10 targets to 1,000+ targets?

## 8. Next Chapter Link
Next: **Chapter 35: Capstone: Building and Presenting the Project** (`35-capstone-building-and-presenting.md`), where we synthesize the entire system into a repeatable build-verify-present playbook and senior-level technical narrative.

## 9. Sources and Evidence
- **Application, UI, & migrations:** [`src/health_monitor.py`](https://github.com/Attrivishal/server-health-check/blob/main/src/health_monitor.py), [`src/status_ui.py`](https://github.com/Attrivishal/server-health-check/blob/main/src/status_ui.py), [`src/migrate.py`](https://github.com/Attrivishal/server-health-check/blob/main/src/migrate.py) `[IMPLEMENTED AND TESTED]`
- **Observability & threat model:** [`observability/`](https://github.com/Attrivishal/server-health-check/tree/main/observability), [`docs/threat-model.md`](https://github.com/Attrivishal/server-health-check/blob/main/docs/threat-model.md) `[IMPLEMENTED]` / `[DOCUMENTED]`
- **CI/CD & DevSecOps verification:** [`.github/workflows/tests.yml`](https://github.com/Attrivishal/server-health-check/blob/main/.github/workflows/tests.yml), [`.github/workflows/codeql.yml`](https://github.com/Attrivishal/server-health-check/blob/main/.github/workflows/codeql.yml) `[CI-VERIFIED]`
- **AWS IaC & OIDC deploy:** [`infra/bootstrap/`](https://github.com/Attrivishal/server-health-check/tree/main/infra/bootstrap), [`infra/aws/`](https://github.com/Attrivishal/server-health-check/tree/main/infra/aws), [`.github/workflows/deploy-aws-oidc.yml`](https://github.com/Attrivishal/server-health-check/blob/main/.github/workflows/deploy-aws-oidc.yml) `[TERRAFORM SOURCE ONLY]` / `[NOT DEPLOYED]`
- **Future roadmap items:** Bounded `asyncio` workers, shared Redis/PG state, SQS/DLQ outbox, OIDC/SSO, Alertmanager, SBOM export `[FUTURE IMPROVEMENT]`.
