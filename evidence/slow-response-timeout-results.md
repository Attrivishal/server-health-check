# Slow HTTP Timeout Test

## Configuration
- Monitoring interval: 10 seconds
- HTTP timeout: 2 seconds
- Maximum consecutive failures: 2
- HTTP latency threshold: 1500 ms
- Artificial response delay: 2.5 seconds

## Observed results

| Time (UTC) | Consecutive failures | Status | Latency |
|---|---:|---|---:|
| 19:24:49 | 1 | suspect | 2008.36 ms |
| 19:24:59 | 2 | unhealthy | 2004.70 ms |
| 19:25:09 | 3 | unhealthy | 2003.88 ms |
| 19:25:19 | 4 | unhealthy | 2008.28 ms |
| 19:25:29 | 5 | unhealthy | 2003.74 ms |

## Interpretation

The endpoint exceeded the configured two-second HTTP timeout.
The first consecutive timeout produced a suspect state.
The second consecutive timeout produced an unhealthy state.

Nginx and Redis remained healthy during the experiment.

The slowweb container remained running, demonstrating that
endpoint timeout detection is distinct from container failure.
