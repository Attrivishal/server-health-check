# Slow HTTP Response Test

## Configuration
- Monitoring interval: 10 seconds
- HTTP timeout: 2 seconds
- Maximum consecutive failures: 2
- HTTP latency threshold: 1500 ms
- Artificial response delay: 1.7 seconds

## Observed results

| Check | Measured latency | HTTP status | Classification |
|---|---:|---|---|
| 1 | 1707.62 ms | 200 | degraded |
| 2 | 1707.78 ms | 200 | degraded |
| 3 | 1702.91 ms | 200 | degraded |
| 4 | 1704.32 ms | 200 | degraded |

## Interpretation

The HTTP endpoint returned status 200 successfully, but its
response latency exceeded the configured 1500 ms threshold.

The monitor classified the service as degraded, not unhealthy.
No consecutive failures were recorded.

This confirms that the monitor distinguishes slow successful
responses from failed service checks.
