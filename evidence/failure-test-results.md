# Redis Failure and Recovery Experiment

## Environment
- Docker Desktop
- Docker Compose
- Python monitoring container
- Redis 7 Alpine
- Monitoring interval: 10 seconds
- Consecutive failure threshold: 2

## Experiment
Stopped the Redis container while keeping the monitor and
Nginx containers running. Subsequently restarted Redis.

## Observations (UTC)

| Event | Timestamp |
|---|---|
| Last observed healthy check | 18:38:55 |
| First failed check: suspect | 18:39:05 |
| Second failed check: unhealthy | 18:39:15 |
| Recovery detected | 18:39:25 |

## Results
- Redis transitioned from healthy to suspect.
- Redis transitioned from suspect to unhealthy.
- The failure detail was a DNS resolution error.
- Redis recovery was detected after its TCP check succeeded.
- Nginx continued returning HTTP 200 during the Redis outage.
- The monitoring container remained running.
- All three containers were healthy after recovery.

## Measurements
- First failed check to unhealthy declaration: approximately 10 seconds.
- Unhealthy declaration to recovery detection: approximately 10 seconds.
- Exact Redis stop time was not recorded, so total detection time
  from failure onset cannot be calculated.

## Follow-up
Investigate distinguishing DNS resolution errors, TCP connection
refusals, and connection timeouts in monitoring events.

---

# Nginx Failure and Recovery Experiment

## Environment
- Docker Desktop
- Docker Compose
- Nginx Alpine
- Python monitoring container
- Monitoring interval: 10 seconds
- Consecutive failure threshold: 2

## Observations (UTC)

| Event | Timestamp |
|---|---|
| Last successful HTTP check | 18:41:45 |
| First failed check: suspect | 18:41:55 |
| Second failed check: unhealthy | 18:42:05 |
| Recovery detected | 18:42:25 |

## Results
- Nginx transitioned from healthy to suspect.
- Nginx transitioned from suspect to unhealthy.
- Failure detail reported DNS resolution error.
- HTTP monitoring detected recovery after receiving HTTP 200.
- Redis continued reporting healthy during the Nginx outage.
- All containers were healthy after recovery.

## Measurements
- First failed check to unhealthy declaration: approximately 10 seconds.
- Unhealthy declaration to recovery detection: approximately 20 seconds.
- Exact stop and restart times were not recorded.

## Follow-up
Improve failure classification to distinguish DNS resolution errors,
connection refusals, timeouts, and HTTP error responses.
