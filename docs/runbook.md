# Operations runbook

> **Current scope:** portfolio/dev and source/template work. Live AWS procedures
> below are planned and must not be treated as executed or verified.

## Monitor outage
Check ECS service events and task logs; verify heartbeat and restart task.

## Probe outage
Check probe targets and security groups; inspect consecutive failures and stale
timestamps. Restart or replace tasks only after target health is understood.

## Database outage
Check RDS status/events and ECS task logs. The application will not silently
fall back to SQLite in cloud mode. Restore connectivity or RDS before restarting.

## Alert outage
Inspect webhook delivery logs and cooldown state. Webhook delivery is
best-effort unless a durable queue is implemented. Escalate manually.

## Deployment rollback
Pin and redeploy the previous verified ECR image tag. Roll back Terraform only
after database compatibility is reviewed.

## Data recovery
Restore RDS from an automated snapshot or point-in-time recovery per AWS backup
policy. Test restores before relying on them.

## Before live AWS execution

- verify the selected non-root SSO/federated identity,
- verify the intended account and region,
- review Terraform plan/resource/cost/rollback/cleanup,
- confirm remote state and lock ownership,
- confirm DNS/ACM, ECS/RDS networking, alert destination, and rollback target,
- obtain the separate approval required for apply, DNS/ACM, deployment, and
  alert-channel changes,
- and record evidence for any live operation.
