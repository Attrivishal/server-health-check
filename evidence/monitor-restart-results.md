# Monitor Container Restart Experiment

Date: 2026-11-28

## Objective
Verify Docker's `unless-stopped` restart policy when the monitor process exits unexpectedly.

## Method
A temporary Compose override replaced the monitor entrypoint with a Python process that waited five seconds and exited with status code 42.

The combined Compose configuration validated successfully before the test.

## Results
The probe container reported:

- RestartPolicy: unless-stopped
- RestartCount: 1
- Status: running
- ExitCode: 0

The restart count of 1 confirms that Docker restarted the exited process. ExitCode 0 was observed after the restart, while the replacement process was running.

## Restoration
The original monitor service was recreated using the production Compose configuration.

Final observed state:
- Monitor: running, healthy
- Redis: running, healthy
- Web: running, healthy
- Slowweb: running
- Monitor restart policy: unless-stopped
- Monitor JSONL log file: 2,230 lines after restoration

The monitor log is stored through the host bind mount at ./logs. The observed line count confirms that the log file remained available after the container recreation.

## Limitations
This was a controlled process-exit test, not a host crash or Docker daemon failure test. The probe's restart count is the evidence for automatic restart. The restored monitor is a newly created container, so its restart count starts at zero.
