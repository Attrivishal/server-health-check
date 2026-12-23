# Threat model and limitations

Assets: check history, monitor configuration, database credentials, alert
credentials, and operator access.

Trust boundaries: public/tenant network -> ALB; ALB -> ECS; ECS -> RDS; ECS ->
targets; CI -> ECR; Terraform operator -> AWS.

Controls: private RDS, Secrets Manager, encrypted RDS storage, non-root
container, IAM task roles, bounded CloudWatch retention, basic-auth status
surface (configure credentials), test-control disablement outside Compose.

Remaining risks: basic auth is not an identity provider, metrics/status should
not be public without stronger authentication, webhook delivery is best-effort,
Terraform state may contain sensitive values and must use an encrypted remote
backend, and no dedicated least-privilege AWS deployment identity was available
for this pass.
