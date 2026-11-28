# Ten-Second Monitoring Interval: Repeatability Results

Configuration:
- Check interval: 10 seconds
- Timeout: 2 seconds
- Maximum consecutive failures: 2
- Tested dependency: Nginx web service
- Failure injection: Docker Compose stop/start

| Trial | Stop requested (UTC) | Unhealthy (UTC) | Start requested (UTC) | Recovered (UTC) | Stop to unhealthy | Start to recovered |
|---|---|---|---|---|---|---|
| 1 | 19:11:19 | 19:11:32 | 19:11:44 | 19:11:52 | 13 sec | 8 sec |
| 2 | 19:13:09 | 19:13:22 | 19:13:32 | 19:13:42 | 13 sec | 10 sec |
| 3 | 19:14:09 | 19:14:22 | 19:14:40 | 19:14:42 | 13 sec | 2 sec |

Average stop request to unhealthy: 13 seconds.
Average start request to recovery: 6.67 seconds.

All three trials detected the Nginx failure and subsequent recovery.
Redis remained healthy during these tests.

Note: Trial 3 included repeated stop commands during the same outage.
Only the first stop request is used as the trial's start time.
Manual action timestamps have one-second precision. Results are
specific to this test environment and are not production guarantees.
