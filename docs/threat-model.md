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

## Current portfolio/dev scope

Live AWS deployment is deferred. The cost-bounded initial scope is intended
for synthetic or controlled local/portfolio use, not for public production
traffic. Public/internal exposure, DNS/ACM, alert channel, RTO/RPO, SLO,
target scale, and cost ceiling remain undecided.

Before live AWS:

- confirm the AWS account/organization and region,
- configure a non-root IAM Identity Center/federated identity,
- provision and protect remote Terraform state,
- require HTTPS for public exposure,
- place ECS tasks and RDS in appropriate private/isolated subnets,
- gate synthetic control endpoints,
- replace or supplement Basic Auth with the selected identity boundary,
- and document accepted findings with owner and expiry.
