# Verification Status Registry

## VERIFIED (End-to-End Local & CI Evidence)
- Python compilation (`python3 -m compileall -q src test_support tests`).
- 41 unit, configuration, state-machine, loopback HTTP/TCP, API sanitization, migration, and async-alert tests (`tests/test_monitor.py`).
- Ruff static lint (`ruff==0.17.8` with `pyproject.toml`).
- Docker image build (`Dockerfile`) with pinned `requirements.txt` and non-root `UID/GID 10001`.
- Docker Compose configuration validation (`compose.yaml`, `--profile observability`, `compose.public.yaml` override).
- Bounded fault-injection lifecycle (`scripts/scenario_smoke.sh`: `ready` → `unhealthy` → `recovered` → post-recovery `unhealthy`).

## IMPLEMENTED
- Concurrent HTTP/TCP probing, 6-state lifecycle, one-time startup grace, JSONL logging, Prometheus exposition, HTML Statuspage UI, SQLite/PostgreSQL dual persistence, idempotent `src/migrate.py`, SLO recording/burn-rate rules, Grafana provisioning, Helm chart, modular AWS Terraform, and legacy Bash monitor (`legacy/`).

## IMPLEMENTED AND TESTED
- `src/health_monitor.py` (`load_configuration`, `check_service`, `evaluate_result`, `AlertManager`, `dispatch_alert`, `HistoryStore`, `PostgresHistoryStore` mock seams, `DedicatedServer`, `ShutdownController`, `resolve_database_url`).
- `src/migrate.py` (`run_migrations` tested with mocked DB connector).
- `src/status_ui.py` (tested for live `/api/status` usage without dummy data + visually captured via headless Chrome against `compose.public.yaml`).

## CI-VERIFIED (GitHub Actions `main` commit `6dc11c5`)
- `CI and DevSecOps` run `53267281225` (12 active jobs passed): `unit-tests` (with `coverage`), `ruff-lint`, `compose-config`, `compose-smoke`, `scenario-smoke`, `postgres-integration` (real `postgres:16-alpine`), `helm-kind-smoke` (real `kind` Kubernetes cluster), `trivy-container-scan` (SARIF), `trivy-terraform-scan` (SARIF), `terraform-validation`, `tflint`, `checkov-policy-scan`.
- `CodeQL SAST` run `53267281188` passed (`actions` and `python`).

## DOCUMENTED
- `README.md`, `docs/aws-architecture.md`, `docs/aws-account-admin-handoff.md`, `docs/deployment.md`, `docs/production-requirements.md`, `docs/resume-and-interview.md`, `docs/runbook.md`, `docs/threat-model.md`, `docs/architecture-and-stack-notes.md`, `SECURITY.md`, `observability/README.md`, `TESTING_SCENARIOS.md`, `APPLY_TO_REPOSITORY.md`.

## SOURCE ONLY (`[TERRAFORM SOURCE ONLY]`)
- `infra/bootstrap/` (KMS-encrypted S3 state bucket, GitHub OIDC provider, `github-plan` and `github-deploy` IAM roles).
- `infra/aws/` (2-AZ VPC, ALB TLS 1.3 + HTTP redirect, private ECS Fargate + circuit breaker + migrate task, private encrypted RDS PostgreSQL 16 with `manage_master_user_password` and `rds.force_ssl`, VPC endpoints, ECR immutable tags, optional CloudWatch alarms, SNS, and AWS Budgets).
- `.github/workflows/deploy-aws-oidc.yml` (keyless OIDC ECR push → migration → ECS deploy workflow).

## FUTURE (`[FUTURE IMPROVEMENT]`)
- Distributed worker partitioning / sharding for 10,000+ targets.
- Durable SQS + Dead-Letter Queue alert outbox.
- Enterprise OIDC/SSO authentication (Cognito/Okta/IAP) replacing Basic Auth.
- Alertmanager routing, multi-region probing, and automated local log rotation.

## UNVERIFIED (`[NOT DEPLOYED]` / `[REQUIRES VERIFICATION]`)
- Live AWS deployment (`terraform apply`), live ALB `/health` URL, live RDS snapshot restore, live SNS email delivery, live ECS circuit-breaker rollback, and live AWS cost invoices.
- `terraform-plan` CI job (skipped until `AWS_PLAN_ROLE_ARN` and `TF_STATE_BUCKET` exist).
- `slo_rules.yml` and `alerts.yml` evaluation via `promtool test rules`.
- Visual inspection of Grafana dashboard panels in a browser.

## AMBIGUOUS / DOCUMENTATION DISCREPANCIES
- `TESTING_SCENARIOS.md` (L68–L79) still references `32` tests (historical count before Phase 1–2 additions brought `tests/` to `42` total tests: `41` unit + `1` integration).
- `APPLY_TO_REPOSITORY.md` references root `checkup.sh` / `install.sh` from an earlier overlay phase; those scripts now live under `legacy/`.
- `evidence/` contains historical measurement files from earlier `26`-test and `32`-test baselines.

## Confidence Assessment by Major Section
| Section | Confidence | Basis |
|---|---|---|
| Operational Foundations & Mental Model | High | Grounded in implemented state machine and `README.md` |
| Python Runtime, Probing, State Machine, Shutdown | High | Directly verified in `src/health_monitor.py` + 41 unit tests |
| SQLite & PostgreSQL Persistence / Migrations | High | Unit tests + CI `postgres:16-alpine` integration pass |
| Security Controls & DevSecOps CI | High | Verified in source + passing CI/Trivy/CodeQL/Checkov/TFLint runs |
| Prometheus / SLOs / Grafana / Status UI | Medium-High | Metrics & UI verified; `promtool` & Grafana browser visuals unverified |
| Docker, Compose & Helm/`kind` | High | Verified locally and in CI `compose-smoke`, `scenario-smoke`, `helm-kind-smoke` |
| AWS Architecture, OIDC & Terraform | Medium | Static validation (`fmt`/`validate`/`tflint`/`trivy`/`checkov`) passes; **not live-deployed** |
| Scaling to 10,000+ Targets | Conceptual | Explicitly marked as future architecture, not implemented |
