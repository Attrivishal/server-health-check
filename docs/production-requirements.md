# Production and Environment Requirements

> **Current scope:** cost-bounded portfolio/dev AWS work. Live AWS
> deployment is deferred. This document does not claim production readiness.

## Scope

- Repository: `server-health-check`
- Initial environment: one region, portfolio/dev
- Architecture target: ECS Fargate, Application Load Balancer, RDS PostgreSQL,
  and ECR
- Synthetic fault-injection mode is permitted only in local/demo or explicitly
  isolated non-production environments
- Production-like controls may be implemented, but production deployment
  requires separate approval and evidence

## Decisions required before live AWS

| Item | Current state |
|---|---|
| AWS account/organization | Not selected |
| AWS region | Not selected |
| Public versus internal application | Not selected |
| Domain and ACM certificate | Not selected |
| RDS availability design | Not selected |
| Target count/check frequency | Not selected |
| Availability target/SLO/error budget | Not selected |
| RTO/RPO | Not selected |
| Alert channel and escalation owner | Not selected |
| Cost ceiling | Not selected |
| GitHub repository/environment | Repository known; environment `aws-deploy` planned |
| AWS identity | IAM Identity Center/federated role required; not configured |

Do not invent these values. Each live-environment decision must be recorded
before Terraform apply.

## Minimum safety requirements

- Synthetic control endpoints are not exposed or enabled in production.
- Production configuration fails closed.
- Cloud database mode requires PostgreSQL and does not silently fall back to
  SQLite.
- ECS tasks run with least-privilege execution/task roles.
- ECS tasks do not receive public IPs.
- RDS is private and not publicly accessible.
- Public access uses HTTPS and an ACM certificate.
- HTTP 80 may exist only for explicit redirect behavior.
- Remote Terraform state is encrypted, locked, restricted, and recoverable.
- GitHub deployment uses OIDC/federation rather than long-lived AWS keys.
- Alert delivery, ownership, escalation, and test destinations are explicit.

## Operational requirements

- SLO and alert policy must be approved.
- RTO/RPO must be tested.
- RDS backups and restore procedures must be documented and evidenced.
- ECS deployment and rollback procedures must be documented and tested.
- Structured/redacted logs and central metrics/alarms are required.
- A stale/frozen monitor must be detectable.
- Synthetic and real telemetry must be clearly distinguished.
- Secrets and alert credentials remain in approved secret stores.

## Out of scope for the initial portfolio/dev phase

- Kubernetes
- multi-region active-active deployment
- multi-tenancy
- enterprise managed identity provider
- production PagerDuty/Opsgenie/SMS/SQS design unless separately selected
- live AWS deployment

## Go/no-go gates

Live AWS work may proceed only after:

1. scope decisions are recorded,
2. non-root AWS identity is configured,
3. remote state bootstrap is approved and provisioned,
4. Terraform network/security/IaC findings are reviewed,
5. ECS deploy/rollback is implemented,
6. alert ownership and test destination are selected,
7. database backup/restore and application failure behavior are tested,
8. cleanup/cost and rollback plans are approved.
