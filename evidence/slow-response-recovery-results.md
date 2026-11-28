# Slow HTTP Recovery Test

## Recovery configuration
- Monitoring interval: 10 seconds
- HTTP timeout: 2 seconds
- Latency threshold: 1500 ms
- Artificial response delay restored to: 0.2 seconds

## Observed recovery

| Time (UTC) | Latency | Status |
|---|---:|---|
| 19:26:19 | 2004.01 ms | unhealthy |
| 19:26:27 | 203.86 ms | healthy |
| 19:26:37 | 206.50 ms | healthy |
| 19:26:47 | 208.05 ms | healthy |

The monitor emitted a recovered event at 19:26:27 UTC.

## Conclusion

The monitor detected the timeout condition and subsequently
restored the service to healthy after the response time returned
below the configured latency threshold.
