# Evidence Gaps & Discrepancies

> **Rule:** Any claim listed below must **never** be written as a verified production fact in the book unless the closing evidence is collected and verified.

## 1. AWS Claims Lacking Live Deployment Evidence (`[NOT DEPLOYED]`)
- **Gap:** `infra/bootstrap/` and `infra/aws/` have never been executed with `terraform apply`.
- **What cannot be claimed:** Live VPC/ALB/ECS/RDS existence, live HTTPS endpoint, live Secrets Manager rotation, live CloudWatch log delivery, live SNS email alerts, live AWS Budgets alerts, live ECS deployment circuit-breaker rollback, or actual AWS billing cost.
- **Evidence needed to close:** Non-root IAM Identity Center deployment, `terraform apply` outputs, ALB `/health` `200` response, ECS service stability output, CloudWatch log export, RDS snapshot restore test log, `terraform destroy` confirmation, and Cost Explorer screenshot saved under `evidence/`.

## 2. CI / Workflow Gaps
- **Gap A (`terraform-plan` job):** In `.github/workflows/tests.yml`, `terraform-plan` is gated on `github.event_name == 'pull_request' && vars.AWS_PLAN_ROLE_ARN != '' && vars.TF_STATE_BUCKET != ''` and has not run on GitHub.
- **Gap B (`deploy-aws-oidc.yml`):** Keyless OIDC ECS deployment workflow has never been executed against live AWS.
- **Evidence needed to close:** Successful PR `terraform-plan` run and successful `workflow_dispatch` run of `deploy-aws-oidc.yml` against bootstrapped AWS resources.

## 3. Kubernetes & Helm Claims
- **Gap:** `helm lint` and `kind` cluster deployment + `/health` curl are `[CI-VERIFIED]` in `.github/workflows/tests.yml` (`helm-kind-smoke`), but `helm` is not installed locally on the author's Mac, and no production EKS/GKE deployment exists.
- **What cannot be claimed:** Production Kubernetes cluster operation, multi-node HA, or Ingress TLS termination on K8s.

## 4. Observability & Alerting Claims
- **Gap A (`slo_rules.yml` & `alerts.yml`):** Rules are present and mounted in `compose.yaml`, but no `promtool test rules` unit test exists in CI.
- **Gap B (Grafana UI):** Provisioning files validate via `docker compose --profile observability config -q`, and Prometheus target scraping was screenshotted (`docs/images/prometheus-targets.png`), but Grafana dashboard panels have not been visually screenshotted in a browser.
- **Gap C (Alertmanager):** Not included in `compose.yaml`; Prometheus rules fire internally without an Alertmanager routing target.
- **Evidence needed to close:** Add `promtool test rules` to CI and capture a sanitized Grafana dashboard screenshot.

## 5. PDF & Documentation Discrepancies
- **PDF (`Server-Health-Check-Engineering-Guide.pdf`):** Secondary 7-page summary generated from repository state; must not be cited as primary proof of behavior—always cite `src/`, `tests/`, `infra/`, and `.github/workflows/` directly.
- **`TESTING_SCENARIOS.md` (L68–L79):** Mentions `32` tests (historical count); actual repository now has `42` tests (`41` in `tests/test_monitor.py` + `1` in `tests/test_postgres_integration.py`).
- **`APPLY_TO_REPOSITORY.md`:** References `checkup.sh` and `install.sh` at repository root; those legacy Bash files were moved to `legacy/`.
- **`evidence/` folder:** Contains historical logs from earlier `26`-test and `32`-test phases; must be labelled as historical baseline evidence.
- **Missing referenced file:** `src/status_api.py` does not exist; `/api/status` is implemented inside `DedicatedServer` in `src/health_monitor.py`.

## 6. Aspirational / Future-Only Features (`[FUTURE IMPROVEMENT]`)
- Sharded/partitioned workers for 10,000+ targets.
- Durable SQS + Dead-Letter Queue alert outbox (current webhook delivery is best-effort).
- Enterprise OIDC/SSO (Cognito/Okta/IAP) replacing HTTP Basic Auth.
- Multi-region synthetic probing and automated local log rotation.
