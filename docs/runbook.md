# Operations runbook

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
