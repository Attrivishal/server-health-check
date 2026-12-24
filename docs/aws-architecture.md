# AWS Portfolio Architecture & Cost Planning

> **Status:** Reference Terraform source only (`infra/aws/`). **No live AWS
> deployment, public URL, or cloud cost invoice is claimed.** Primary region:
> `us-east-1`.

```mermaid
flowchart LR
  User[Operator] -->|HTTPS when ACM cert + DNS supplied| ALB[Application Load Balancer]
  ALB --> ECS[ECS Fargate Monitor\npsycopg_pool + SIGTERM]
  ECS --> RDS[(RDS PostgreSQL 16\nPrivate, Encrypted)]
  ECS --> Targets[HTTP/TCP Targets]
  ECS --> SM[Secrets Manager]
  ECS --> CW[CloudWatch Logs\n+ Optional Alarms]
  ECR[ECR Immutable Tags\n+ Lifecycle Policy] --> ECS
  CW -.optional.-> SNS[SNS Topic / Email]
  Budget[Optional AWS Budget\n$25/mo default] -.optional.-> SNS
```

## Components in `infra/aws/`

- **VPC & Networking:** 2 AZs, public subnets for ALB/ECS, private subnets for RDS, strict security groups (`ALB -> ECS -> RDS`).
- **ECR:** `image_tag_mutability = "IMMUTABLE"`, `scan_on_push = true`, lifecycle policy expiring untagged images older than 7 days and keeping the 10 most recent tagged images (`v*`, `sha-*`, `release-*`).
- **ECS Fargate:** Serverless container task (`0.25 vCPU / 512 MiB` default), least-privilege execution/task IAM roles, Secrets Manager injection (`DATABASE_URL`, `STATUS_AUTH_PASSWORD`).
- **RDS PostgreSQL 16:** Private-only, encrypted storage, `db.t3.micro` default, 7-day backup retention.
- **ALB:** Internal by default; public mode requires `acm_certificate_arn` (DNS configured separately).
- **Optional (all disabled by default):**
  - CloudWatch alarms (`enable_cloudwatch_alarms = false`): ECS CPU `>80%`, ECS memory `>85%`, ALB `UnHealthyHostCount >= 1`, RDS `FreeStorageSpace < 2 GiB`.
  - SNS alerts topic & email subscription (`enable_sns_alerts = false`, `alert_email = ""`).
  - AWS Budgets monthly cost alert (`enable_budget_alert = false`, `monthly_budget_limit_usd = "25"`).
- **Remote state template:** [infra/aws/backend.hcl.example](file:///Users/tozo/server-health-check/infra/aws/backend.hcl.example) (encrypted S3 bucket + locking; not provisioned yet).

Local mode uses SQLite. Cloud mode uses `DATABASE_URL` + PostgreSQL with
`psycopg_pool.ConnectionPool` and **refuses to silently fall back to SQLite**.

## Planning-Only Monthly Cost Estimate (`us-east-1`, Estimates Only)

Approximate always-on (730 hrs/month) planning figures for a minimal single-AZ
portfolio demo environment. **Actual AWS pricing varies by region, usage, free
tier eligibility, and data transfer — this is NOT an invoice.**

| Service | Sizing / Assumption | Estimated USD / Month |
|---|---|---:|
| **ECS Fargate** | 1 task, 0.25 vCPU, 0.5 GiB RAM (730 hrs) | ~\$9 |
| **RDS PostgreSQL** | `db.t3.micro`, Single-AZ, 20 GiB gp2/gp3 | ~\$15–\$18 |
| **Application Load Balancer** | 1 ALB + minimal LCU usage | ~\$18–\$22 |
| **CloudWatch Logs & Alarms** | <1 GiB logs/mo + up to 4 optional alarms | ~\$0–\$2 |
| **ECR** | <1 GiB stored images (with lifecycle pruning) | ~\$0–\$1 |
| **SNS** | Optional email notifications (low volume) | ~\$0 |
| **Estimated Total (if left running 24/7)** | | **~\$42–\$52 / month** |

> **Cost-saving tip:** For a portfolio demo, deploy temporarily to record
> verification evidence, then destroy the stack the same day so actual spend is
> typically under **\$1–\$2**.

## Prerequisites Before Any Live Deployment

See [aws-account-admin-handoff.md](aws-account-admin-handoff.md):
1. Configure a non-root IAM Identity Center (SSO) or federated role (do **not** use root).
2. Provision encrypted S3 state bucket + locking table and create `backend.hcl` from `backend.hcl.example`.
3. Build and push an immutable image tag to ECR and pass `container_image`.
4. Enable `enable_budget_alert = true` with your `alert_email` before applying.

## Cleanup / Destroy Instructions

```bash
# Always review the destroy plan first:
terraform -chdir=infra/aws plan -destroy

# Destroy all demo resources when finished to stop recurring charges:
terraform -chdir=infra/aws destroy
```

Verify in the AWS Console (or CLI) that no ALB, RDS instance, ECS service, or
untagged ECR images remain running or incurring charges.
