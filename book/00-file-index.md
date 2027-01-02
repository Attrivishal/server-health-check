# Repository File Index

## Application Runtime (`src/`)
| File | Purpose | Proves | Key Symbols / Details |
|---|---|---|---|
| [src/health_monitor.py](file:///Users/tozo/server-health-check/src/health_monitor.py) | Core monitor daemon, probing, state machine, persistence, HTTP servers, alerts, shutdown | Runtime behavior (`[IMPLEMENTED AND TESTED]`) | `Service`, `Thresholds`, `CheckResult`, `ServiceState`, `Metrics`, `HistoryStore`, `PostgresHistoryStore`, `create_history_store`, `resolve_database_url`, `ShutdownController`, `load_configuration`, `check_service`, `evaluate_result`, `JsonlLogger`, `AlertManager`, `dispatch_alert`, `_sanitize_target`, `DedicatedServer`, `run_monitor` (1,090 lines) |
| [src/status_ui.py](file:///Users/tozo/server-health-check/src/status_ui.py) | Single-page Statuspage operator console | Live `/api/status` UI (`[IMPLEMENTED AND TESTED]`) | `DASHBOARD_HTML`, `render_status_dashboard_html` (1,475 lines) |
| [src/migrate.py](file:///Users/tozo/server-health-check/src/migrate.py) | Idempotent PostgreSQL schema migration runner | Cloud DB init (`[IMPLEMENTED AND TESTED]`) | `run_migrations`, `main` (49 lines) |
| [src/__init__.py](file:///Users/tozo/server-health-check/src/__init__.py) | Package marker | Package structure | 1 line |

## Tests & Fault-Injection Support (`tests/`, `test_support/`, `scripts/`)
| File | Purpose | Proves | Key Symbols / Details |
|---|---|---|---|
| [tests/test_monitor.py](file:///Users/tozo/server-health-check/tests/test_monitor.py) | 41 unit, loopback, API, migration & shutdown tests | Tested app behavior (`[IMPLEMENTED AND TESTED]`) | `ConfigurationTests`, `StateTransitionTests`, `StartupGraceTests`, `RecoveryAndSubsequentFailureTests`, `FoundationTests`, `ReliabilityAndShutdownTests`, `MonitorHeartbeatTests`, `NetworkCheckTests` (1,310 lines) |
| [tests/test_postgres_integration.py](file:///Users/tozo/server-health-check/tests/test_postgres_integration.py) | Live PostgreSQL 16 integration test | Cloud DB round-trip (`[CI-VERIFIED]`) | `PostgresIntegrationTests` (requires `SHC_RUN_POSTGRES_INTEGRATION=1` & `DATABASE_URL`) |
| [test_support/delayed_server.py](file:///Users/tozo/server-health-check/test_support/delayed_server.py) | Controllable HTTP target (`slowweb`) | Fault-injection target (`[IMPLEMENTED AND TESTED]`) | `DelayedHandler`, `TEST_CONTROL_ENABLED`, `/slow`, `/control`, `/healthz` |
| [scripts/scenario_smoke.sh](file:///Users/tozo/server-health-check/scripts/scenario_smoke.sh) | Automated Compose fault/recovery smoke test | End-to-end transitions (`[IMPLEMENTED AND TESTED]`, `[CI-VERIFIED]`) | Verifies `ready` → `unhealthy` → `recovered` → `unhealthy` |

## Configuration & Database (`config/`, `migrations/`, root)
| File | Purpose | Proves | Key Keys / Details |
|---|---|---|---|
| [config/services.json](file:///Users/tozo/server-health-check/config/services.json) | Default Compose targets (`web`, `redis`, `slowweb`) | Local demo targets | `type`, `url`/`host`/`port`, `expected_status`, `max_latency_ms`, `startup_grace_seconds` |
| [config/thresholds.json](file:///Users/tozo/server-health-check/config/thresholds.json) | Global probe timing & failure threshold | Cycle & timeout contract | `check_interval_seconds` (9), `timeout_seconds` (2), `max_consecutive_failures` (2) |
| [config/services.public.json](file:///Users/tozo/server-health-check/config/services.public.json) | Public internet targets (`githubstatus`, `1.1.1.1`, etc.) | Real public probing config | Paired with `compose.public.yaml` & `config/thresholds.public.json` |
| [config/services.aws.example.json](file:///Users/tozo/server-health-check/config/services.aws.example.json) | Example AWS `SERVICES_JSON` override | Cloud target template (`[DOCUMENTED]`) | `self-health`, `github-status` |
| [migrations/001_init.sql](file:///Users/tozo/server-health-check/migrations/001_init.sql) | PostgreSQL schema DDL | Idempotent schema (`[CI-VERIFIED]`) | `checks` & `transitions` tables + timestamp indexes |
| [requirements.txt](file:///Users/tozo/server-health-check/requirements.txt) | Pinned runtime Python dependencies | Reproducible container install | `psycopg[binary]==3.3.11`, `psycopg-pool==3.3.4` |
| [pyproject.toml](file:///Users/tozo/server-health-check/pyproject.toml) | Ruff linter configuration | Lint rules (`[CI-VERIFIED]`) | `target-version = "py312"`, `E501` ignored |

## Containers, Compose & Kubernetes (`Dockerfile`, `compose*.yaml`, `deploy/helm/`)
| File | Purpose | Proves | Key Details |
|---|---|---|---|
| [Dockerfile](file:///Users/tozo/server-health-check/Dockerfile) | Hardened container image build | Non-root runtime (`[CI-VERIFIED]`) | `python:3.12-slim`, `USER 10001:10001`, `HEALTHCHECK` |
| [compose.yaml](file:///Users/tozo/server-health-check/compose.yaml) | Local stack & `observability` / `postgres-integration` profiles | Local orchestration (`[CI-VERIFIED]`) | `web`, `redis`, `slowweb`, `monitor`, `prometheus`, `grafana` |
| [compose.public.yaml](file:///Users/tozo/server-health-check/compose.public.yaml) | Compose override for public endpoints | Real-target override | Mounts `services.public.json` & `thresholds.public.json` |
| [deploy/helm/server-health-check/](file:///Users/tozo/server-health-check/deploy/helm/server-health-check/Chart.yaml) | Kubernetes Helm chart | K8s portability (`[CI-VERIFIED]` via `kind`) | `Chart.yaml`, `values.yaml`, `templates/{deployment,service,configmap,_helpers.tpl}` |

## Observability (`observability/`)
| File | Purpose | Proves | Key Details |
|---|---|---|---|
| [observability/prometheus/prometheus.yml](file:///Users/tozo/server-health-check/observability/prometheus/prometheus.yml) | Prometheus scrape & rule config | Scrape target `monitor:9090` | Loads `alerts.yml` & `slo_rules.yml` |
| [observability/prometheus/alerts.yml](file:///Users/tozo/server-health-check/observability/prometheus/alerts.yml) | Operational alert rules | Alert definitions (`[IMPLEMENTED]`) | `MonitorStale`, `ServiceUnhealthy`, `ServiceDegraded`, `AlertDeliveryFailed` |
| [observability/prometheus/slo_rules.yml](file:///Users/tozo/server-health-check/observability/prometheus/slo_rules.yml) | 99.9% SLO recording & burn-rate alerts | Multi-window burn rules (`[IMPLEMENTED]`) | `ServiceErrorBudgetBurnFast` (14.4x), `ServiceErrorBudgetBurnSlow` (6x) |
| [observability/grafana/provisioning/](file:///Users/tozo/server-health-check/observability/grafana/provisioning/datasources/prometheus.yml) | Auto-provisioned datasource & dashboard | Dashboard-as-code (`[IMPLEMENTED]`) | `server-health-overview.json` |

## AWS Terraform (`infra/bootstrap/`, `infra/aws/`) — `[TERRAFORM SOURCE ONLY]`
| File | Purpose | Key Resources / Details |
|---|---|---|
| [infra/bootstrap/main.tf](file:///Users/tozo/server-health-check/infra/bootstrap/main.tf) | Account bootstrap | KMS key, versioned/TLS-only S3 bucket, GitHub OIDC provider, `github-plan` & `github-deploy` roles |
| [infra/aws/main.tf](file:///Users/tozo/server-health-check/infra/aws/main.tf) | Shared locals & TLS check | `check "tls_required"` (`acm_certificate_arn != ""`) |
| [infra/aws/network.tf](file:///Users/tozo/server-health-check/infra/aws/network.tf) | 2-AZ VPC & endpoints | Public/private subnets, IGW, optional NAT, 4 Interface Endpoints, S3 Gateway Endpoint |
| [infra/aws/security.tf](file:///Users/tozo/server-health-check/infra/aws/security.tf) | Security groups | Chained `alb` → `ecs` → `rds` (`5432`) & `vpc_endpoints` (`443`) |
| [infra/aws/alb.tf](file:///Users/tozo/server-health-check/infra/aws/alb.tf) | Load balancer | TLS 1.3 HTTPS listener, HTTP:80→443 redirect, `/health` target group |
| [infra/aws/ecs.tf](file:///Users/tozo/server-health-check/infra/aws/ecs.tf) | ECS Fargate & migration | `migrate` task (`python -m src.migrate`), `app` task (`readonlyRootFilesystem`, `drop ALL`), `deployment_circuit_breaker` |
| [infra/aws/rds.tf](file:///Users/tozo/server-health-check/infra/aws/rds.tf) | RDS PostgreSQL 16 | `manage_master_user_password = true`, `rds.force_ssl = 1`, `storage_encrypted = true` |
| [infra/aws/ecr.tf](file:///Users/tozo/server-health-check/infra/aws/ecr.tf) | Container registry | `IMMUTABLE` tags, `scan_on_push = true`, lifecycle policy |
| [infra/aws/iam.tf](file:///Users/tozo/server-health-check/infra/aws/iam.tf) | ECS IAM roles | `task_execution` (Secrets Manager access) & `task` role |
| [infra/aws/observability.tf](file:///Users/tozo/server-health-check/infra/aws/observability.tf) | Optional alarms & budget | Disabled-by-default SNS topic, 4 CloudWatch alarms, `$25` AWS Budget |
| [infra/aws/versions.tf](file:///Users/tozo/server-health-check/infra/aws/versions.tf) | Terraform & S3 backend | Active partial `backend "s3" {}`, `aws ~> 5.0`, `random ~> 3.6` |

## CI/CD, Security & Legacy (`.github/workflows/`, `legacy/`, `docs/`)
| File | Purpose | Proves |
|---|---|---|
| [.github/workflows/tests.yml](file:///Users/tozo/server-health-check/.github/workflows/tests.yml) | 13-job CI/DevSecOps workflow | `[CI-VERIFIED]` on `main` (`53267281225`, 12 active jobs + 1 gated `terraform-plan`) |
| [.github/workflows/deploy-aws-oidc.yml](file:///Users/tozo/server-health-check/.github/workflows/deploy-aws-oidc.yml) | Manual OIDC ECS deploy workflow | `[TERRAFORM SOURCE ONLY]` / `[NOT DEPLOYED]` |
| [.github/workflows/codeql.yml](file:///Users/tozo/server-health-check/.github/workflows/codeql.yml) | CodeQL SAST (`python`, `actions`) | `[CI-VERIFIED]` (`53267281188`) |
| [.github/dependabot.yml](file:///Users/tozo/server-health-check/.github/dependabot.yml) | Weekly dependency updates | Automated `github-actions`, `pip`, `docker` PRs |
| [SECURITY.md](file:///Users/tozo/server-health-check/SECURITY.md) | Vulnerability disclosure policy | Private GitHub Security Advisories workflow |
| [legacy/](file:///Users/tozo/server-health-check/legacy/checkup.sh) | Legacy Bash host checker | Archived brownfield scripts (`checkup.sh`, `install.sh`, `config/*.txt`) |
| Missing: `src/status_api.py` | — | Does not exist; `/api/status` is in `src/health_monitor.py` (`DedicatedServer`) |
