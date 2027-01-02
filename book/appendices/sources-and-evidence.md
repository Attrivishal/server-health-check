# Appendix B: Sources and Evidence

This appendix compiles the Phase 1 repository evidence map ([`book/00-evidence-map.md`](../00-evidence-map.md)) and file index ([`book/00-file-index.md`](../00-file-index.md)), mapping every major claim in this book to its primary repository files.

## 1. Core Application, UI, and Migrations

| Component | Primary Repository Files | Verification Status |
| --- | --- | --- |
| Monitor daemon, probes, 6-state machine, pooling, metrics, alerts, shutdown | [`src/health_monitor.py`](../../src/health_monitor.py) | `[IMPLEMENTED AND TESTED]` / `[CI-VERIFIED]` |
| Statuspage operator console | [`src/status_ui.py`](../../src/status_ui.py), [`docs/images/status-dashboard.png`](../../docs/images/status-dashboard.png) | `[IMPLEMENTED AND TESTED]` |
| PostgreSQL migration runner and DDL | [`src/migrate.py`](../../src/migrate.py), [`migrations/001_init.sql`](../../migrations/001_init.sql) | `[IMPLEMENTED AND TESTED]` / `[CI-VERIFIED]` |
| Runtime configuration and dependencies | [`config/services.json`](../../config/services.json), [`config/thresholds.json`](../../config/thresholds.json), [`config/services.public.json`](../../config/services.public.json), [`config/thresholds.public.json`](../../config/thresholds.public.json), [`requirements.txt`](../../requirements.txt), [`pyproject.toml`](../../pyproject.toml) | `[IMPLEMENTED]` |

## 2. Tests and Fault-Injection Harness

| Component | Primary Repository Files | Verification Status |
| --- | --- | --- |
| 41 unit, loopback, API, migration, and shutdown tests | [`tests/test_monitor.py`](../../tests/test_monitor.py) | `[IMPLEMENTED AND TESTED]` / `[CI-VERIFIED]` |
| Opt-in PostgreSQL 16 integration test | [`tests/test_postgres_integration.py`](../../tests/test_postgres_integration.py) | `[CI-VERIFIED]` |
| Fault-injection target and Compose scenario | [`test_support/delayed_server.py`](../../test_support/delayed_server.py), [`scripts/scenario_smoke.sh`](../../scripts/scenario_smoke.sh) | `[IMPLEMENTED AND TESTED]` / `[CI-VERIFIED]` |

## 3. Containers, Kubernetes, and Observability

| Component | Primary Repository Files | Verification Status |
| --- | --- | --- |
| Hardened non-root Docker image and Compose stacks | [`Dockerfile`](../../Dockerfile), [`compose.yaml`](../../compose.yaml), [`compose.public.yaml`](../../compose.public.yaml) | `[CI-VERIFIED]` |
| Kubernetes Helm chart and `kind` smoke test | [`deploy/helm/server-health-check/Chart.yaml`](../../deploy/helm/server-health-check/Chart.yaml), [`values.yaml`](../../deploy/helm/server-health-check/values.yaml), [`templates/`](../../deploy/helm/server-health-check/templates) | `[CI-VERIFIED]` |
| Prometheus, alert/SLO rules, and Grafana provisioning | [`observability/prometheus/prometheus.yml`](../../observability/prometheus/prometheus.yml), [`alerts.yml`](../../observability/prometheus/alerts.yml), [`slo_rules.yml`](../../observability/prometheus/slo_rules.yml), [`observability/grafana/`](../../observability/grafana) | `[IMPLEMENTED]` (`compose` config `[CI-VERIFIED]`; `promtool` & Grafana UI `[REQUIRES VERIFICATION]`) |

## 4. CI/CD, Security, and AWS Infrastructure

| Component | Primary Repository Files | Verification Status |
| --- | --- | --- |
| CI and DevSecOps pipeline (12 active jobs + 1 gated) | [`.github/workflows/tests.yml`](../../.github/workflows/tests.yml) | `[CI-VERIFIED]` (`53267281225`) |
| CodeQL SAST and Dependabot | [`.github/workflows/codeql.yml`](../../.github/workflows/codeql.yml), [`.github/dependabot.yml`](../../.github/dependabot.yml) | `[CI-VERIFIED]` (`53267281188`) |
| Security policy and threat model | [`SECURITY.md`](../../SECURITY.md), [`docs/threat-model.md`](../../docs/threat-model.md) | `[DOCUMENTED]` |
| AWS bootstrap and application Terraform | [`infra/bootstrap/`](../../infra/bootstrap), [`infra/aws/`](../../infra/aws) | `[TERRAFORM SOURCE ONLY]` / `[NOT DEPLOYED]` |
| Keyless AWS OIDC deployment workflow | [`.github/workflows/deploy-aws-oidc.yml`](../../.github/workflows/deploy-aws-oidc.yml) | `[TERRAFORM SOURCE ONLY]` / `[NOT DEPLOYED]` |
| Legacy Bash scripts and secondary summaries | [`legacy/`](../../legacy), [`README.md`](../../README.md), [`TESTING_SCENARIOS.md`](../../TESTING_SCENARIOS.md), [`APPLY_TO_REPOSITORY.md`](../../APPLY_TO_REPOSITORY.md) | `[IMPLEMENTED]` / `[DOCUMENTED]` (secondary) |
