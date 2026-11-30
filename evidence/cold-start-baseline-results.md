# Cold-Start Baseline Experiment

## Objective
Establish the existing startup behavior before introducing artificial initialization delays.

## Observations

- slowweb container started: 2026-11-28 20:35:48.465 UTC
- monitor container started: 2026-11-28 20:35:48.598 UTC
- Difference between container start times: approximately 133 ms
- Monitor startup event: 20:35:48 UTC
- First slowweb service check: 20:35:49 UTC
- Measured slowweb response latency: 202.19 ms
- Initial service state: healthy

## Result
The monitor started checking services immediately after container startup. It did not wait for the first configured 10-second monitoring interval.

The normal cold-start experiment did not produce a slowweb failure.

## Limitation
This experiment did not include an artificial startup delay. It establishes only the normal-start baseline.
