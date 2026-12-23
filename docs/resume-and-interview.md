# Resume-ready summary

## Project summary

Built and validated a containerized service-monitoring platform with concurrent
HTTP/TCP probes, startup/failure/recovery semantics, SQLite and PostgreSQL
persistence modes, Prometheus-compatible metrics, webhook alerting, authenticated
status surfaces, Docker Compose local execution, and reference AWS ECS/RDS/ALB
Terraform foundation. AWS deployment is not claimed.

## Example truthful bullets

- Built a containerized health-monitoring platform with concurrent HTTP/TCP
  probes, startup grace, sustained-failure, recovery, and post-recovery detection.
- Added PostgreSQL/SQLite persistence modes, Prometheus-compatible observability,
  webhook alert hooks, and authenticated status/metrics endpoints.
- Added Docker Compose foundations and reference AWS ECS/RDS/ALB Terraform files;
  AWS deployment and cloud readiness are not claimed.
- Automated unit/static/Compose checks and documented local operations, threat,
  future AWS planning, cost estimates, cleanup, and operations runbooks.

## Interview prompts

- Why ECS Fargate/RDS/ALB for a small portfolio workload?
- How do startup grace and first-ready versus recovered differ?
- How would you make alert delivery durable?
- How would you move basic auth to a managed identity provider?
- What fails first under probe volume growth, and how would you scale?
- What is intentionally not enterprise-ready (HA, multi-region, Kubernetes,
  multi-tenancy)?
