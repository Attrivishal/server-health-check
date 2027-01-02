# Chapter 35: Capstone: Building and Presenting the Project

Building a reliable system is only half the job of an engineer; the other half is proving it works, documenting its boundaries honestly, and explaining its design clearly to peers, reviewers, and hiring panels. Throughout this book, we traced `server-health-check` from operational first principles to a six-state synthetic monitor, dual SQLite/PostgreSQL persistence, Prometheus/Grafana observability, containerized Compose and Helm/`kind` deployments, and source-only AWS Terraform/OIDC automation.

This capstone chapter brings everything together into an end-to-end **build, verify, document, and present** playbook—showing how to run every verification layer yourself, communicate what is proven versus what is `[TERRAFORM SOURCE ONLY]` / `[NOT DEPLOYED]`, and present the project with senior-level technical rigor.

## End-to-End Local Build & Verification Playbook

A reviewer cloning `Attrivishal/server-health-check` (`main`) can verify the entire local stack in six reproducible stages:

1. **Static lint & 41-test Python unit suite (`[IMPLEMENTED AND TESTED]`):**
   ```bash
   python3 -m compileall -q src test_support tests
   python3 -m unittest discover -s tests -v
   ruff check --no-cache --config pyproject.toml src tests
   ```
   Confirm 41 passing tests in `tests/test_monitor.py` and 1 expected skip (`PostgresIntegrationTests`) when `DATABASE_URL` is unset.
2. **Docker Compose stack & observability (`[IMPLEMENTED]` / `[CI-VERIFIED]`):**
   ```bash
   docker compose --profile observability up -d --build
   ```
   Verify `GET http://127.0.0.1:8088/health` (`{"status": "ok"}`), the operator console at `http://127.0.0.1:8088/`, Prometheus at `http://127.0.0.1:9091/`, and Grafana at `http://127.0.0.1:3000/`. Use `docker compose -f compose.yaml -f compose.public.yaml --profile observability up -d --build` to probe polite public endpoints locally.
3. **Fault-injection scenario (`[IMPLEMENTED AND TESTED]` / `[CI-VERIFIED]`):**
   ```bash
   bash scripts/scenario_smoke.sh
   ```
   Observe `slowweb` (`test_support/delayed_server.py`) transition deterministically through `ready -> unhealthy -> recovered -> unhealthy` with bounded waits and automatic cleanup.
4. **Real PostgreSQL 16 integration (`[CI-VERIFIED]`):**
   ```bash
   docker compose --profile postgres-integration up --build --abort-on-container-exit --exit-code-from postgres-integration-test
   ```
   Verify `migrations/001_init.sql` applies cleanly and `tests/test_postgres_integration.py` passes against `postgres:16-alpine`.
5. **Helm & Kubernetes `kind` verification (`[CI-VERIFIED]`):**
   Run `helm lint deploy/helm/server-health-check` (and in CI or a local `kind` cluster, install with `helm install shc ...` and curl `/health`).
6. **Terraform & CI/CD verification (`[CI-VERIFIED]` static; AWS `[TERRAFORM SOURCE ONLY]` / `[NOT DEPLOYED]`):**
   Run `terraform fmt -check`, `terraform init -backend=false`, `terraform validate`, `tflint`, `trivy config infra/aws`, and `checkov -d infra/aws -d infra/bootstrap --framework terraform --compact --soft-fail`. Confirm GitHub Actions runs (`53267281225` for `CI and DevSecOps` and `53267281188` for `CodeQL SAST`) are green on `main`.

## Honest AWS Scope & Portfolio Presentation Outline

Never claim unverified cloud deployments in a resume or interview. Present the project using a crisp **4-part narrative**:

1. **The Problem (30 seconds):** Naive health checks page on single-packet blips, hide slow-but-200 degradations, and spam alerts during container startup.
2. **The Core Engineering (90 seconds):** A zero-framework Python 3.12 monitor (`urllib.request`, `socket.create_connection`, `ThreadPoolExecutor`) with a six-state lifecycle (`starting`, `ready`, `degraded`, `suspect`, `unhealthy`, `recovered`), startup grace that never re-arms after recovery, URL credential sanitization, fail-fast PostgreSQL (`psycopg_pool`), and forward-only `src.migrate`.
3. **Observability & DevSecOps (60 seconds):** One-hot Prometheus metrics (`monitor_service_status`, latency percentiles, `monitor_probe_freshness_seconds`), SLO burn-rate/alert rules, Grafana + custom Statuspage, and a 12-job CI/DevSecOps pipeline (unit/coverage, Ruff, `slowweb` fault injection, PostgreSQL 16, Helm/`kind`, Trivy SARIF, TFLint, Checkov, CodeQL).
4. **Cloud Readiness & Boundaries (30 seconds):** Explicitly state that `infra/bootstrap/`, `infra/aws/`, and `deploy-aws-oidc.yml` (VPC, ALB TLS 1.3, private ECS Fargate + RDS, S3 native locking, keyless GitHub OIDC) are **`[TERRAFORM SOURCE ONLY]` and `[NOT DEPLOYED]`** due to portfolio cost bounds—and outline the Stage 1–4 scaling path (`[FUTURE IMPROVEMENT]`) from Chapter 33.

## Production Incident Narrative: Explaining an End-to-End Outage in an Interview

When an interviewer asks *"Walk me through how your system handles a real failure,"* tell this concise story grounded in `scenario_smoke.sh`:

> *"Suppose a newly deployed web service takes 15 seconds to warm up its cache. During those 15 seconds, it returns `503`. Because `startup_grace_seconds` is 15, our monitor holds it in `starting` and suppresses false `unhealthy` pages. Once it passes warm-up and returns `200`, `ever_healthy` flips to `True` and `ready` is logged. Ten minutes later, if the service crashes and returns `503` twice consecutively, startup grace is never re-armed—it transitions `suspect -> unhealthy`, increments failure counters, fires the webhook with cooldown deduplication, updates the Statuspage active incident banner, and triggers Prometheus `ServiceUnhealthy`."*

## Portfolio Review Checklist

Before sharing your repository or presenting it in an interview, verify every box:

- [ ] `python3 -m unittest discover -s tests -v` passes all 41 unit/loopback tests cleanly.
- [ ] `ruff check --no-cache --config pyproject.toml src tests` reports zero errors.
- [ ] `bash scripts/scenario_smoke.sh` completes `ready -> unhealthy -> recovered -> unhealthy` cleanly.
- [ ] `.github/workflows/tests.yml` and `codeql.yml` are green on `main`.
- [ ] `SECURITY.md`, `docs/threat-model.md`, and `README.md` match current code and clearly mark AWS as `[TERRAFORM SOURCE ONLY]` / `[NOT DEPLOYED]`.

---

## 1. Chapter Summary
This capstone integrates every layer of `server-health-check` into a repeatable build, verification, and presentation workflow. By running the 41-test Python suite, Compose observability stack, `slowweb` fault injection, PostgreSQL 16 integration, Helm/`kind` smoke checks, and Terraform/DevSecOps scans (`[IMPLEMENTED AND TESTED]` / `[CI-VERIFIED]`)—while honestly labeling AWS ECS/RDS/OIDC as `[TERRAFORM SOURCE ONLY]` / `[NOT DEPLOYED]` and scale extensions as `[FUTURE IMPROVEMENT]`—you demonstrate senior engineering discipline and evidence-based credibility.

## 2. Key Terms
- **Evidence-Based Presentation:** Distinguishing what is locally tested, CI-verified, source-only IaC, and future roadmap without exaggerating live cloud claims.
- **Fault-Injection Proof:** Demonstrating state-machine correctness (`ready -> unhealthy -> recovered -> unhealthy`) against live containers.
- **Verification Ledger:** A structured checklist proving every component's current test and security status.

## 3. Architecture Decision
**Decision:** Build a complete, locally runnable and CI-verified monitoring platform with source-only AWS Terraform/OIDC automation rather than leaving an expensive, always-on AWS stack running for a portfolio project.
**Why:** Proves production-grade engineering (containers, Helm, Terraform, OIDC, DevSecOps, fault injection) at zero ongoing cloud cost while keeping live deployment one `bootstrap` + `apply` away.

## 4. Failure Model
- **Overclaiming live AWS:** Claiming production traffic or live RDS/ECS uptime when `infra/aws/` is `[NOT DEPLOYED]` undermines credibility in technical interviews.
- **Unreproducible demos:** Relying on external third-party URLs during a live demo risks network flakiness; `compose.yaml` + `slowweb` guarantees a deterministic local demo.
- **Stale docs:** Allowing `README.md` or test counts to drift from `tests/` and `.github/workflows/tests.yml` confuses reviewers.

## 5. Production Exercise
Execute the complete capstone verification sequence from a clean shell (Docker required for steps 2–3):

```bash
python3 -m unittest discover -s tests -v && \
ruff check --no-cache --config pyproject.toml src tests && \
bash scripts/scenario_smoke.sh
```

Prepare a 3-minute walkthrough of the architecture using the 4-part presentation outline above.

## 6. Interview Explanation
> *"I built `server-health-check` as a noise-resistant synthetic monitoring and SLO platform using Python 3.12's standard library, dual SQLite/PostgreSQL persistence, Prometheus/Grafana observability, and a custom operator statuspage. Every core claim is backed by 41 unit tests, a `slowweb` Docker Compose fault-injection suite proving `ready -> unhealthy -> recovered -> unhealthy`, a real PostgreSQL 16 integration test, Helm/`kind` smoke tests, and a 12-job CI/DevSecOps pipeline with Ruff, Trivy, TFLint, Checkov, and CodeQL. The AWS ECS Fargate, RDS, ALB, and keyless GitHub OIDC deployment stack is written in Terraform and ready to bootstrap, though intentionally left undeployed to avoid ongoing cloud costs."*

## 7. Review Questions
1. How do you explain the difference between `[CI-VERIFIED]` and `[TERRAFORM SOURCE ONLY]` / `[NOT DEPLOYED]` in a technical interview?
2. Which single command proves the six-state lifecycle (`ready -> unhealthy -> recovered -> unhealthy`) against real containers?
3. What are the first two improvements you would make if asked to scale this system from 10 targets to 5,000 targets?

## 8. Next Chapter Link
You have completed all 35 chapters of **Server Health Check: From First Principles to Production**. Return to [`book/00-table-of-contents.md`](../00-table-of-contents.md) or [`book/00-verification-status.md`](../00-verification-status.md) to review any subsystem or evidence mapping.

## 9. Sources and Evidence
- **Core application, UI, & migrations:** [`src/health_monitor.py`](https://github.com/Attrivishal/server-health-check/blob/main/src/health_monitor.py), [`src/status_ui.py`](https://github.com/Attrivishal/server-health-check/blob/main/src/status_ui.py), [`src/migrate.py`](https://github.com/Attrivishal/server-health-check/blob/main/src/migrate.py), [`migrations/001_init.sql`](https://github.com/Attrivishal/server-health-check/blob/main/migrations/001_init.sql) `[IMPLEMENTED AND TESTED]`
- **Tests & fault injection:** [`tests/test_monitor.py`](https://github.com/Attrivishal/server-health-check/blob/main/tests/test_monitor.py), [`tests/test_postgres_integration.py`](https://github.com/Attrivishal/server-health-check/blob/main/tests/test_postgres_integration.py), [`scripts/scenario_smoke.sh`](https://github.com/Attrivishal/server-health-check/blob/main/scripts/scenario_smoke.sh), [`test_support/delayed_server.py`](https://github.com/Attrivishal/server-health-check/blob/main/test_support/delayed_server.py) `[IMPLEMENTED AND TESTED]` / `[CI-VERIFIED]`
- **Containers, Helm, observability, & CI/CD:** [`Dockerfile`](https://github.com/Attrivishal/server-health-check/blob/main/Dockerfile), [`compose.yaml`](https://github.com/Attrivishal/server-health-check/blob/main/compose.yaml), [`compose.public.yaml`](https://github.com/Attrivishal/server-health-check/blob/main/compose.public.yaml), [`deploy/helm/server-health-check/`](https://github.com/Attrivishal/server-health-check/tree/main/deploy/helm/server-health-check), [`observability/`](https://github.com/Attrivishal/server-health-check/tree/main/observability), [`.github/workflows/tests.yml`](https://github.com/Attrivishal/server-health-check/blob/main/.github/workflows/tests.yml), [`.github/workflows/codeql.yml`](https://github.com/Attrivishal/server-health-check/blob/main/.github/workflows/codeql.yml) `[CI-VERIFIED]`
- **AWS IaC & OIDC deploy:** [`infra/bootstrap/`](https://github.com/Attrivishal/server-health-check/tree/main/infra/bootstrap), [`infra/aws/`](https://github.com/Attrivishal/server-health-check/tree/main/infra/aws), [`.github/workflows/deploy-aws-oidc.yml`](https://github.com/Attrivishal/server-health-check/blob/main/.github/workflows/deploy-aws-oidc.yml) `[TERRAFORM SOURCE ONLY]` / `[NOT DEPLOYED]`
- **Security & book index:** [`SECURITY.md`](https://github.com/Attrivishal/server-health-check/blob/main/SECURITY.md), [`docs/threat-model.md`](https://github.com/Attrivishal/server-health-check/blob/main/docs/threat-model.md), [`book/00-table-of-contents.md`](../00-table-of-contents.md).
