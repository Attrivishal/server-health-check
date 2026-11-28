# Nginx Failure Detection — 1-Second Interval

## Configuration
- Check interval: 1 second
- Timeout: 2 seconds
- Consecutive failure threshold: 2
- Memory limit: 128 MiB
- CPU limit: 0.5 CPU

## Recorded timestamps (UTC)

| Event | Timestamp |
|---|---|
| Stop requested | 18:58:11 |
| First failure / suspect | 18:58:12 |
| Unhealthy declaration | 18:58:13 |
| Start requested | 18:58:38 |
| Recovery detected | 18:58:38 |

## Results
- First failure detected approximately 1 second after stop request.
- Unhealthy status declared approximately 2 seconds after stop request.
- Recovery detected in the same recorded second as start request.
- Redis remained healthy during the Nginx outage.
- Failure detail indicated Docker DNS resolution failure.

## Measurement limitation
Stop and start timestamps were recorded before Docker commands.
They do not represent exact container stop and start completion times.
