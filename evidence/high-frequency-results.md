# High-Frequency Monitoring Experiment

## Configuration
- Check interval: 1 second
- Request timeout: 2 seconds
- Failure threshold: 2 consecutive failures
- Memory limit: 128 MiB
- CPU limit: 0.5 CPU
- Monitored services: Nginx and Redis

## Resource observations

| Metric | Result |
|---|---:|
| Average memory | 17.74 MiB |
| Minimum memory | 17.48 MiB |
| Maximum memory | 18.01 MiB |
| Memory variation | 0.53 MiB |
| Average memory utilization | 13.86% |
| Median sampled CPU | 0.31% |
| Highest sampled CPU | 7.98% |

## Monitoring frequency

72 service-check events were recorded over approximately
35 seconds, representing 36 monitoring cycles.

The logs show approximately one-second intervals between checks.

## Preliminary finding

The monitor maintained stable memory consumption during
the short observation period under one-second monitoring.

One transient CPU reading of 7.98% was observed.

## Limitation

The original 10-second baseline was collected before the
monitor container was rebuilt. A controlled 10-second
measurement is required before comparing resource usage.
