# Chapter 25: AWS Architecture

> **Status Notice:** Every AWS resource and runtime behavior described in this chapter is **`[TERRAFORM SOURCE ONLY]`** and **`[NOT DEPLOYED]`**. None of these resources exist in a live AWS account.

In Chapter 24, we built the virtual network (`10.40.0.0/16`) and chained security groups (`ALB → ECS → RDS`). Now we place the compute, load balancing, database, container registry, secrets, and logging services inside that network. This chapter walks through the complete AWS reference architecture defined across [`infra/aws/`](https://github.com/Attrivishal/server-health-check/tree/main/infra/aws) and [`infra/bootstrap/`](https://github.com/Attrivishal/server-health-check/tree/main/infra/bootstrap), explaining how each service works and why **ECS Fargate** was chosen over EC2 and EKS.

## Ingress Flow: ALB, TLS 1.3, and HTTP-to-HTTPS Redirect

[`infra/aws/alb.tf`](https://github.com/Attrivishal/server-health-check/blob/main/infra/aws/alb.tf) (`[TERRAFORM SOURCE ONLY]`) defines an **Application Load Balancer (ALB)** (`aws_lb.main`) with `drop_invalid_header_fields = true` to block malformed HTTP requests:
- **HTTP Listener (`:80`):** Immediately redirects all plaintext HTTP traffic with `HTTP 301` to `HTTPS` on port `443` (`aws_lb_listener.http_redirect`).
- **HTTPS Listener (`:443`):** Terminates TLS using `ssl_policy = "ELBSecurityPolicy-TLS13-1-2-2021-06"` (**TLS 1.3**) and `var.acm_certificate_arn` (enforced by `check "tls_required"` in `main.tf`), forwarding traffic to `aws_lb_target_group.app` (`target_type = "ip"`, port `8088`).
- **ALB Health Checks:** Polls `/health` every `30s` (`healthy_threshold = 2`, `unhealthy_threshold = 3`), routing traffic only to healthy Fargate task IPs.

## Compute: ECS Fargate, Migration Task, and Circuit Breakers

[`infra/aws/ecs.tf`](https://github.com/Attrivishal/server-health-check/blob/main/infra/aws/ecs.tf) (`[TERRAFORM SOURCE ONLY]`) uses **Amazon ECS** with **Fargate**—a serverless compute engine where AWS provisions and patches the underlying servers for you. Why Fargate over **EC2** or **EKS**?
- **Versus EC2:** Eliminates managing host OS patching, SSH keys, and instance autoscaling for a single `256` CPU / `512` MiB container.
- **Versus EKS:** Avoids EKS's `~$73/month` control-plane fee and Kubernetes cluster-upgrade overhead for a single-service prototype.

`ecs.tf` defines two **task definitions** (`readonlyRootFilesystem = true`, `capabilities.drop = ["ALL"]`, writable `/tmp` volume, shipping `stdout` via `awslogs` to `aws_cloudwatch_log_group.app` with 30-day retention):
1. **`aws_ecs_task_definition.migrate`:** One-off task running `python -m src.migrate` before service rollouts.
2. **`aws_ecs_task_definition.app`:** Long-running `monitor` container with a container-level `healthCheck` inspecting `/tmp/monitor-heartbeat`, `SERVICES_JSON`/`THRESHOLDS_JSON` overrides, and `desired_count = 1` in `aws_ecs_service.app`. Crucially, `aws_ecs_service.app` enables **`deployment_circuit_breaker { enable = true, rollback = true }`**: if a new task definition fails container or ALB `/health` checks, ECS automatically aborts the rollout and **rolls back** to the previous stable task definition.

## Database, Secrets, Registry, and State (`RDS`, `Secrets Manager`, `ECR`, `S3`/`KMS`)

- **RDS PostgreSQL 16 ([`infra/aws/rds.tf`](https://github.com/Attrivishal/server-health-check/blob/main/infra/aws/rds.tf), `[TERRAFORM SOURCE ONLY]`):** Private (`publicly_accessible = false`), `storage_encrypted = true`, `backup_retention_period = 7`, `rds.force_ssl = 1` via `aws_db_parameter_group.main`, and **`manage_master_user_password = true`** so AWS Secrets Manager generates and rotates the master password without storing it in Terraform state. `aws_secretsmanager_secret.app` stores `STATUS_AUTH_PASSWORD`, and ECS injects both secrets securely at task startup. Availability defaults to single-AZ (`multi_az = false`) to keep demo costs low, with `var.multi_az` available for production HA.
- **Amazon ECR ([`infra/aws/ecr.tf`](https://github.com/Attrivishal/server-health-check/blob/main/infra/aws/ecr.tf), `[TERRAFORM SOURCE ONLY]`):** Enforces `image_tag_mutability = "IMMUTABLE"` (preventing tag overwrites), `scan_on_push = true`, and a lifecycle policy keeping the 10 most recent tagged (`v`, `sha-`, `release-`) images.
- **S3 State & KMS ([`infra/bootstrap/main.tf`](https://github.com/Attrivishal/server-health-check/blob/main/infra/bootstrap/main.tf), `[TERRAFORM SOURCE ONLY]`):** Stores Terraform state in a KMS-encrypted (`aws_kms_key.tfstate`), versioned, TLS-only, public-access-blocked S3 bucket.
- **Optional Guardrails (`infra/aws/observability.tf`):** Disabled-by-default SNS topic, 4 CloudWatch alarms, and `$25` AWS Budget.

## Deployment, Database Outage, and Cost Behavior

- **Deployment & Rollback:** `deploy-aws-oidc.yml` (`[TERRAFORM SOURCE ONLY]`) pushes an immutable `sha-*` tag to ECR, runs `migrate`, and updates the ECS service; if `migrate` fails, the service is untouched, and if `app` crashes, ECS's circuit breaker rolls back automatically.
- **Database Outage:** If RDS goes down, `PostgresHistoryStore` fails fast on startup (`run_monitor()` exits), causing ECS/ALB health checks to fail rather than silently dropping data to SQLite.
- **Cost Implications (`[DOCUMENTED]` planning estimate, not a live invoice):** Leaving ALB (`~$18–$22/mo`), RDS `db.t3.micro` (`~$15–$18/mo`), and Fargate (`~$9/mo`) running 24/7 costs roughly **`~$42–$52/month`** (`us-east-1`), whereas a same-day ephemeral test followed by `terraform destroy` typically stays under `$1–$3`.

## Production Scenario (Source-Only): Circuit-Breaker Rollback on a Broken Image

Suppose an engineer pushes a bad configuration change inside a new `sha-abc123` ECR image (`[TERRAFORM SOURCE ONLY]`). The `migrate` task succeeds, and ECS starts the new `monitor` task. During startup, `load_configuration()` rejects an invalid `SERVICES_JSON` override and exits non-zero. After consecutive task failures, ECS's `deployment_circuit_breaker` detects the unhealthy rollout, stops launching broken tasks, and automatically restores the prior stable task definition so the ALB keeps serving `/health` `200`.

---

## 1. Chapter Summary
[`infra/aws/`](https://github.com/Attrivishal/server-health-check/tree/main/infra/aws) and [`infra/bootstrap/`](https://github.com/Attrivishal/server-health-check/tree/main/infra/bootstrap) (`[TERRAFORM SOURCE ONLY]` / `[NOT DEPLOYED]`) define a serverless AWS architecture: an HTTPS (TLS 1.3) ALB with HTTP→HTTPS redirect routing to private ECS Fargate tasks (`readonlyRootFilesystem`, `drop ALL`, `deployment_circuit_breaker` rollback), backed by private encrypted RDS PostgreSQL 16 (`manage_master_user_password`, `rds.force_ssl = 1`), Secrets Manager, immutable ECR images, CloudWatch Logs, and KMS-encrypted S3 Terraform state.

## 2. Key Terms
- **ECS Fargate:** Serverless container execution without managing EC2 instances or EKS control planes.
- **Deployment Circuit Breaker:** ECS feature that detects failing new tasks and rolls back automatically.
- **Immutable ECR Tags:** Setting (`IMMUTABLE`) preventing an existing `sha-*` image tag from being overwritten.
- **`manage_master_user_password`:** RDS feature delegating master password generation and rotation to Secrets Manager.

## 3. Architecture Decision
**Decision:** Run the monitor on ECS Fargate with private encrypted RDS PostgreSQL 16, Secrets Manager injection, immutable ECR tags, and `deployment_circuit_breaker` rollback.
**Why:** Minimizes operational overhead compared to EC2/EKS while enforcing TLS, secret isolation, and automated rollbacks.

## 4. Failure Model (`[TERRAFORM SOURCE ONLY]`)
- **Broken app container:** `deployment_circuit_breaker` aborts rollout and reverts to the last healthy revision.
- **RDS unavailable:** `PostgresHistoryStore` fails fast; ALB marks target unhealthy after 3 failed `/health` checks.
- **Single-AZ RDS (`multi_az = false`):** Lower cost for ephemeral demos, but has downtime during AZ failover unless `multi_az = true` is set.

## 5. Production Exercise
Inspect [`infra/aws/ecs.tf`](https://github.com/Attrivishal/server-health-check/blob/main/infra/aws/ecs.tf) and [`infra/aws/rds.tf`](https://github.com/Attrivishal/server-health-check/blob/main/infra/aws/rds.tf), and run static TFLint and Trivy scans locally:

```bash
(cd infra/aws && tflint --format=compact) && trivy config --severity HIGH,CRITICAL infra/aws
```

Verify that `aws_db_instance.main` has `manage_master_user_password = true`, `storage_encrypted = true`, and `publicly_accessible = false`.

## 6. Interview Explanation
> *"Our source-only AWS architecture places an ALB with TLS 1.3 and HTTP-to-HTTPS redirect in front of private ECS Fargate tasks (`readonlyRootFilesystem`, dropped capabilities, `deployment_circuit_breaker` rollback) backed by private encrypted RDS PostgreSQL 16 with `rds.force_ssl=1` and Secrets Manager managed passwords. We chose Fargate over EKS to avoid control-plane overhead for a single service, and ECR immutable tags ensure clean rollbacks."*

## 7. Review Questions
1. Why does `infra/aws/rds.tf` use `manage_master_user_password = true` instead of `random_password` in Terraform state?
2. What does `deployment_circuit_breaker { enable = true, rollback = true }` do if a new ECS task keeps crashing?
3. Why was ECS Fargate chosen over Amazon EKS in this repository?

## 8. Next Chapter Link
Next: **Chapter 26: AWS Identity and GitHub OIDC** (`26-aws-identity-and-github-oidc.md`), where we examine IAM roles, trust policies, `github-plan` vs. `github-deploy`, root ARN rejection, and keyless OIDC deployment (`[TERRAFORM SOURCE ONLY]`).

## 9. Sources and Evidence
- **ALB, ECS, RDS, ECR, IAM, Observability Terraform:** [`infra/aws/alb.tf`](https://github.com/Attrivishal/server-health-check/blob/main/infra/aws/alb.tf), [`ecs.tf`](https://github.com/Attrivishal/server-health-check/blob/main/infra/aws/ecs.tf), [`rds.tf`](https://github.com/Attrivishal/server-health-check/blob/main/infra/aws/rds.tf), [`ecr.tf`](https://github.com/Attrivishal/server-health-check/blob/main/infra/aws/ecr.tf), [`iam.tf`](https://github.com/Attrivishal/server-health-check/blob/main/infra/aws/iam.tf), [`observability.tf`](https://github.com/Attrivishal/server-health-check/blob/main/infra/aws/observability.tf) `[TERRAFORM SOURCE ONLY]` / `[NOT DEPLOYED]`
- **Bootstrap KMS S3 state:** [`infra/bootstrap/main.tf`](https://github.com/Attrivishal/server-health-check/blob/main/infra/bootstrap/main.tf) `[TERRAFORM SOURCE ONLY]` / `[NOT DEPLOYED]`
- **Cost planning estimates & architecture docs:** [`README.md`](https://github.com/Attrivishal/server-health-check/blob/main/README.md) (`AWS Reference Architecture & Cost Estimates`), [`docs/aws-architecture.md`](https://github.com/Attrivishal/server-health-check/blob/main/docs/aws-architecture.md) `[DOCUMENTED]`
- **Static CI checks:** [`.github/workflows/tests.yml`](https://github.com/Attrivishal/server-health-check/blob/main/.github/workflows/tests.yml) (`terraform-validation`, `tflint`, `trivy-terraform-scan`, `checkov-policy-scan`, run `53267281225`) `[CI-VERIFIED]`
- **Not verified:** Live AWS `terraform apply`, live ALB/ECS/RDS execution, live circuit-breaker rollback, and actual AWS billing invoices (`[NOT DEPLOYED]`).
