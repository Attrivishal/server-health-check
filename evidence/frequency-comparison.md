# Monitoring Frequency Comparison

| Metric | 1-second | 10-second |
|---|---:|---:|
| Observation duration | 35 seconds | 40 seconds |
| Service-check events | 72 | 8 |
| Monitored services | 2 | 2 |
| Monitoring cycles | 36 | 4 |
| Approximate cycle frequency | 1/sec | 0.1/sec |

## Finding

The one-second configuration generated approximately ten
times as many service-check events per unit of time as the
ten-second configuration.

The experiment confirms that the configured monitoring
interval affects monitoring frequency.

Next: Compare failure-detection latency under both settings.
