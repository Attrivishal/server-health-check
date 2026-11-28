# Docker Desktop validation scenarios

Run these only after `docker compose up --build -d` succeeds.

## 1. Establish a healthy baseline

```bash
docker compose ps
docker compose logs --tail=30 monitor
```

Expected: `web` and `redis` are running; monitor records show `healthy` for both. Open `http://localhost:8080` and confirm the Nginx welcome page loads.

## 2. Test dependency failure and recovery

```bash
docker compose stop redis
```

Wait up to 25 seconds, then inspect:

```bash
docker compose logs --since=1m monitor
```

Expected: Redis first becomes `suspect`, then `unhealthy` after the configured consecutive-failure threshold. Restart it:

```bash
docker compose start redis
```

Expected: the next successful TCP check changes the state to `healthy` and emits a `recovered` event.

## 3. Test HTTP service failure and recovery

```bash
docker compose stop web
```

Wait up to 25 seconds and inspect monitor logs. Nginx should transition to `suspect` and then `unhealthy`.

Restart it:

```bash
docker compose start web
```

Expected: the monitor reports recovery after it receives the expected HTTP status again.

## 4. Verify configured resource constraints

```bash
CONTAINER_ID=$(docker compose ps -q monitor)
docker inspect "$CONTAINER_ID" --format 'MemoryBytes={{.HostConfig.Memory}} NanoCPUs={{.HostConfig.NanoCpus}}'
```

Expected values for this initial setup: `MemoryBytes=134217728` and `NanoCPUs=500000000`.

Use Docker Desktop's container resource view to observe actual CPU and memory use. Record the observed values; do not infer resource behaviour from configured limits alone.

## 5. Clean up

```bash
docker compose down
```

These are controlled test scenarios. Record timestamps and observed transition times in a separate experiment log before making any detection- or recovery-time claims.
