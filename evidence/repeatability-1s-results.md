# One-Second Monitoring Interval: Repeatability Results

Configuration:
- Check interval: 1 second
- Maximum consecutive failures: 2
- Tested dependency: Nginx web service
- Failure injection: Docker Compose stop/start

| Trial | Stop requested (UTC) | Unhealthy event (UTC) | Start requested (UTC) | Recovered (UTC) |
|---|---|---|---|---|
| 1 | 19:03:05 | 19:03:06 | 19:03:31 | 19:03:32 |
| 2 | 19:04:55 | 19:04:56 | 19:05:26 | 19:05:27 |
| 3 | 19:07:31 | 19:07:33 | 19:07:53 | 19:07:54 |

Approximate averages:
- Stop request to unhealthy: 1.33 seconds
- Start request to recovery: 1 second

All three trials detected the Nginx failure and recorded recovery.
Redis remained healthy during these Nginx failure tests.

Note: Manual action timestamps have one-second precision. Detection and recovery
timestamps come from monitor logs. These are observed results from this test
environment, not guaranteed production response times.
