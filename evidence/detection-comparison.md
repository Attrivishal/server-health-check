# Failure Detection Comparison

## Experimental configuration

- Monitored service: Nginx
- Failure threshold: 2 consecutive failures
- Request timeout: 2 seconds
- Resource limits: 128 MiB memory and 0.5 CPU

## Results

| Measurement | 1-second | 10-second |
|---|---|---|
| Stop requested | 18:58:11 | 19:00:22 |
| First failed check | 18:58:12 | 19:00:23 |
| Unhealthy declaration | 18:58:13 | 19:00:33 |
| Start requested | 18:58:38 | 19:00:48 |
| Recovery detected | 18:58:38 | 19:00:53 |
| Stop to unhealthy | ~2 seconds | ~11 seconds |
| Start to recovery | Same recorded second | ~5 seconds |

## Findings

The one-second configuration declared Nginx unhealthy
approximately 9 seconds earlier than the ten-second
configuration in these experiments.

Both configurations detected recovery successfully.

The first failed check happened approximately one second
after the stop request in both experiments.

## Limitations

- Only one failure trial was performed at each interval.
- Stop and start timestamps were recorded before Docker commands.
- Measurements have one-second timestamp granularity.
- Results may vary depending on the phase of the monitoring cycle.

Repeated trials are required before establishing reliable
average detection and recovery times.
