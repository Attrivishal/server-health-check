# Appendix A: Verification Status

This appendix consolidates the Phase 1 verification registry ([`book/00-verification-status.md`](../00-verification-status.md)) and evidence-gap ledger ([`book/00-evidence-gaps.md`](../00-evidence-gaps.md)) for the compiled manuscript.

## 1. Verified and CI-Verified Capabilities (`[IMPLEMENTED AND TESTED]` / `[CI-VERIFIED]`)

- **Python compilation and 41 unit/loopback tests:** `python3 -m compileall -q src test_support tests` and `tests/test_monitor.py` (`load_configuration`, `check_service`, `evaluate_result`, `AlertManager`, `dispatch_alert`, `HistoryStore`, `PostgresHistoryStore` mock seams, `DedicatedServer`, `ShutdownController`, and `resolve_database_url`).
- **CI and DevSecOps (`main` commit `6dc11c5`, run `53267281225`):** Twelve active jobs passed: `unit-tests` (41 unit/loopback tests executed, 1 opt-in PostgreSQL test skipped, with `coverage report -m`), `ruff-lint` (`ruff==0.17.8`), `compose-config`, `compose-smoke`, `scenario-smoke` (`scripts/scenario_smoke.sh`: `ready -> unhealthy -> recovered -> unhealthy`), `postgres-integration` (real `postgres:16-alpine` + `migrations/001_init.sql` + `tests/test_postgres_integration.py`), `helm-kind-smoke` (`helm lint` + `kind` cluster `/health`), `trivy-container-scan` (SARIF + `HIGH,CRITICAL`), `trivy-terraform-scan` (SARIF + `HIGH,CRITICAL`), `terraform-validation` (`fmt -check`, `init -backend=false`, `validate`), `tflint`, and `checkov-policy-scan` (`--soft-fail`).
- **CodeQL SAST (`main` commit `6dc11c5`, run `53267281188`):** Passed across `actions` and `python`.

## 2. Implemented Capabilities (`[IMPLEMENTED]`)

- Concurrent HTTP/TCP probing, six-state lifecycle, one-time startup grace, `JsonlLogger`, Prometheus `/metrics` exposition, single-page Statuspage UI (`src/status_ui.py`), SQLite/PostgreSQL dual persistence, idempotent `src/migrate.py`, SLO recording/burn-rate rules (`observability/prometheus/slo_rules.yml`), Grafana provisioning, Helm chart, modular AWS Terraform, and archived legacy Bash scripts (`legacy/`).

## 3. Source-Only and Undeployed Infrastructure (`[TERRAFORM SOURCE ONLY]` / `[NOT DEPLOYED]`)

- `infra/bootstrap/`: KMS-encrypted S3 state bucket, GitHub OIDC provider, `github-plan` and `github-deploy` IAM roles.
- `infra/aws/`: 2-AZ VPC, ALB (TLS 1.3 + HTTP redirect), private ECS Fargate with deployment circuit breaker and one-off migration task, private encrypted RDS PostgreSQL 16 (`manage_master_user_password`, `rds.force_ssl`), VPC endpoints, ECR immutable tags, optional CloudWatch alarms, SNS, and AWS Budgets.
- `.github/workflows/deploy-aws-oidc.yml`: Manual `workflow_dispatch` OIDC deployment workflow (never executed against live AWS).
- `terraform-plan` CI job in `.github/workflows/tests.yml`: Gated on `pull_request` plus `AWS_PLAN_ROLE_ARN` and `TF_STATE_BUCKET` (`[NOT EXECUTED]`).

## 4. Remaining Verification Gaps (`[REQUIRES VERIFICATION]` / `[AMBIGUOUS]`)

1. **Observability rules and Grafana UI:** `observability/prometheus/alerts.yml` and `observability/prometheus/slo_rules.yml` have not been tested via `promtool test rules`, and Grafana dashboard panels have not been visually verified in a browser (`[REQUIRES VERIFICATION]`).
2. **GitHub platform settings:** Branch protection rulesets and GitHub native Secret Scanning / Push Protection reside in GitHub repository settings rather than repository files (`[REQUIRES VERIFICATION]`).
3. **Live AWS deployment and disaster recovery:** Live `terraform apply`, ALB `/health` checks, RDS snapshot restores, and actual AWS cost invoices remain `[NOT DEPLOYED]`.
4. **Documentation drift (`[AMBIGUOUS]`):**
   - `TESTING_SCENARIOS.md` (L68–L79) references `32` tests; the suite now contains `42` total tests (`41` unit/loopback + `1` opt-in PostgreSQL).
   - `APPLY_TO_REPOSITORY.md` references root `checkup.sh` and `install.sh`, which are now archived in `legacy/`.
   - `src/status_api.py` does not exist; `/api/status` is implemented inside `DedicatedServer` in `src/health_monitor.py`.
   - `monitor_service_failures_total` does not exist; the implemented metric is `monitor_consecutive_failures`.

## 5. Future Proposals (`[FUTURE IMPROVEMENT]`)

- Bounded `asyncio` or capped worker pools and batched DB writes for 100–10,000+ targets.
- Redis or PostgreSQL shared `ServiceState` with target partitioning and distributed leases.
- Durable SQS + Dead-Letter Queue alert outbox and Alertmanager routing.
- Enterprise OIDC/SSO (Cognito/Okta/IAP) replacing HTTP Basic Auth.
- Multi-region synthetic probing, automated local log rotation, and standalone SBOM artifact export.
