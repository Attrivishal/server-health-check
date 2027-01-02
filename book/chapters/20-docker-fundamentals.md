# Chapter 20: Docker Fundamentals

Running Python on a developer's laptop works until a teammate has a different Python version, missing OS libraries, or conflicting packages. **Containers** solve this by packaging the application code, Python runtime, and exact dependencies into a portable, isolated unit. This chapter explains containers from first principles, walks through every instruction in [`Dockerfile`](https://github.com/Attrivishal/server-health-check/blob/main/Dockerfile), and clarifies what containerization guarantees—and what it does not.

## Containers vs. Virtual Machines

A **virtual machine (VM)** virtualizes an entire computer, running its own full operating-system kernel on top of a hypervisor—consuming gigabytes of RAM and tens of seconds to boot. A **container**, by contrast, is just a normal Linux **process** (or group of processes) running directly on the host kernel, isolated using two kernel features:
- **Namespaces:** Give the container its own private view of processes, network interfaces, hostnames, and filesystem mounts.
- **Control groups (`cgroups`):** Cap how much CPU and memory the container can consume (`mem_limit: 128m`, `cpus: 0.50` in `compose.yaml`).

Because containers share the host kernel, they start in under a second and add minimal memory overhead.

## Images, Layers, Caching, and Registries

A **container image** is a read-only template built from stacked filesystem **layers**, while a **container** is a running instance of that image with a thin writable layer on top. When Docker builds an image, it caches unchanged layers so rebuilds are fast. Images are stored in **registries** (such as Docker Hub or Amazon ECR `[TERRAFORM SOURCE ONLY]`) and identified by **tags**—ideally **immutable tags** like `sha-<commit>` rather than mutable `latest`.

## Walking Through `Dockerfile`

1. **`FROM python:3.12-slim`:** Starts from the minimal Debian-based Python 3.12 image rather than the full image, cutting unused compilers and packages.
2. **`LABEL` & `ENV`:** Adds OCI image metadata (`title`, `description`, `source`) and sets `PYTHONDONTWRITEBYTECODE=1`, `PYTHONUNBUFFERED=1` (ensuring `stdout` logs appear immediately), and default paths (`SERVICES_CONFIG`, `LOG_FILE`, `HEARTBEAT_FILE`).
3. **`WORKDIR /app` & `COPY`:** Copies [`requirements.txt`](https://github.com/Attrivishal/server-health-check/blob/main/requirements.txt) (`psycopg[binary]==3.3.11`, `psycopg-pool==3.3.4`), `src/`, `migrations/`, and default configs (`services.json`, `thresholds.json`), while `.dockerignore` excludes `.git`, `tests`, `infra`, and `.env*` to keep the build context clean and secret-free.
4. **`RUN apt-get update && apt-get upgrade -y ... && pip install --no-cache-dir -r /app/requirements.txt`:** Patches OS packages (keeping `trivy-container-scan` green against `HIGH,CRITICAL` OS CVEs), removes apt caches, installs pinned Python dependencies, and sets ownership of `/app`, `/var/log/server-health-check`, `/var/lib/server-health-check`, and `/tmp` to **`10001:10001`**.
5. **`USER 10001:10001`:** Runs the container as a non-root **UID/GID** rather than `root`.
6. **Ports (`EXPOSE`):** Note that `Dockerfile` intentionally omits `EXPOSE`; ports `8088` and `9090` are explicitly published on `127.0.0.1` in `compose.yaml` and declared in Helm (`deployment.yaml`) and ECS (`ecs.tf`).
7. **`HEALTHCHECK` & `CMD`:** Every `10s` (`--retries=3`, `--start-period=5s`), Docker runs a short Python check verifying `/tmp/monitor-heartbeat` exists and was modified less than `30s` ago. Finally, `CMD ["python", "/app/src/health_monitor.py"]` launches the monitor.

## Read-Only Root Filesystems, `/tmp`, Restarts, and Shutdown

In Kubernetes (`deploy/helm/server-health-check/values.yaml`, `[CI-VERIFIED]`) and AWS ECS (`infra/aws/ecs.tf`, `[TERRAFORM SOURCE ONLY]`), the container runs with **`readOnlyRootFilesystem: true`** so an attacker cannot modify application files on disk, while mounting a writable **`/tmp`** volume (`emptyDir` in Helm, `tmp` volume in ECS) for `/tmp/monitor-heartbeat` and `/tmp/monitor.jsonl`.

In `compose.yaml`, `restart: unless-stopped` restarts the container automatically after crashes, while `ShutdownController` ensures `docker stop` finishes in `0.6s` instead of hitting `SIGKILL`.

## What the Docker Image Proves—and What It Does Not

A passing `docker build`, `trivy-container-scan`, and `compose-smoke` in CI (`[CI-VERIFIED]`) prove that dependencies resolve, non-root `UID 10001` can write to `/tmp` and `/var/...`, the `HEALTHCHECK` passes, and `/metrics` + `/api/status` respond. It does **not** prove production scalability, multi-region availability, or live AWS ECS deployment (`[NOT DEPLOYED]`).

## Production Scenario: Permission Denied Under `UID 10001` and `readOnlyRootFilesystem`

Suppose an engineer changes `LOG_FILE` in a Kubernetes or ECS deployment to `/var/log/custom/monitor.jsonl` while `readOnlyRootFilesystem: true` is active. When the container starts as `UID 10001`, `JsonlLogger` attempts to `mkdir` `/var/log/custom`, hits `PermissionError: Read-only file system`, and crashes immediately. Pointing `LOG_FILE` and `HEARTBEAT_FILE` to the writable `/tmp` mount resolves the crash while keeping `/app` immutable.

---

## 1. Chapter Summary
[`Dockerfile`](https://github.com/Attrivishal/server-health-check/blob/main/Dockerfile) packages the Python 3.12 monitor into a lean, non-root (`UID/GID 10001`) OCI image with OS upgrades (`apt-get upgrade -y`), pinned `requirements.txt`, `.dockerignore` exclusions, and a `HEALTHCHECK` watching `/tmp/monitor-heartbeat`. Together with `128 MiB` / `0.50` CPU limits in `compose.yaml` and `readOnlyRootFilesystem` + writable `/tmp` in Helm/ECS, the container isolates the monitor cleanly from the host.

## 2. Key Terms
- **Image vs. Container:** Read-only layered template versus a running isolated process instance.
- **Namespaces & `cgroups`:** Linux kernel features providing process/network isolation and CPU/memory limits.
- **`UID/GID 10001`:** Non-root user identity inside the container limiting privilege escalation.
- **`HEALTHCHECK`:** Periodic command verifying `/tmp/monitor-heartbeat` freshness (`< 30s`).

## 3. Architecture Decision
**Decision:** Build on `python:3.12-slim` with `apt-get upgrade -y`, pinned `requirements.txt`, non-root `USER 10001:10001`, and heartbeat-based `HEALTHCHECK`.
**Why:** Passes Trivy `HIGH,CRITICAL` OS/dependency scans, prevents running as `root`, and detects hung probe loops via `/tmp/monitor-heartbeat`.

## 4. Failure Model
- **Probe loop hangs:** Heartbeat ages past `30s`; after 3 retries Docker marks the container `unhealthy`.
- **Memory leak past `128 MiB`:** Kernel `cgroup` OOM-kills the container; `restart: unless-stopped` restarts it.
- **Writing outside `/tmp` under `readOnlyRootFilesystem`:** Fails fast with `OSError`/`PermissionError`.

## 5. Production Exercise
Build the image locally and verify it runs as `UID 10001` (not `root`), then clean up the temporary tag:

```bash
docker build -t shc-check:local . && docker run --rm shc-check:local id && docker rmi shc-check:local
```

Confirm the output prints `uid=10001 gid=10001 groups=10001`.

## 6. Interview Explanation
> *"We package the Python 3.12 monitor on `python:3.12-slim` with `apt-get upgrade`, pinned `requirements.txt`, `.dockerignore` exclusions, and non-root `USER 10001:10001`. A `HEALTHCHECK` checks `/tmp/monitor-heartbeat` age every 10s to catch frozen loops, `compose.yaml` binds ports to localhost with `128 MiB`/`0.5 CPU` limits, and Helm/ECS add `readOnlyRootFilesystem` with a writable `/tmp` mount."*

## 7. Review Questions
1. Why does `Dockerfile` run `apt-get upgrade -y` before installing Python packages?
2. Why does `HEALTHCHECK` inspect `/tmp/monitor-heartbeat` instead of only checking if the Python PID exists?
3. What happens when `readOnlyRootFilesystem: true` is enabled and `LOG_FILE` is pointed to `/tmp/monitor.jsonl` vs. `/app/monitor.jsonl`?

## 8. Next Chapter Link
Next: **Chapter 21: Docker Compose** (`21-docker-compose.md`), where we examine multi-container local networking, profiles (`observability`, `postgres-integration`), `compose.public.yaml`, and `slowweb` fault injection.

## 9. Sources and Evidence
- **Container definition & exclusions:** [`Dockerfile`](https://github.com/Attrivishal/server-health-check/blob/main/Dockerfile), [`.dockerignore`](https://github.com/Attrivishal/server-health-check/blob/main/.dockerignore), [`requirements.txt`](https://github.com/Attrivishal/server-health-check/blob/main/requirements.txt) `[IMPLEMENTED AND TESTED]` / `[CI-VERIFIED]`
- **Compose limits & ports:** [`compose.yaml`](https://github.com/Attrivishal/server-health-check/blob/main/compose.yaml#L48-L76) `[CI-VERIFIED]` (`compose-smoke`, `trivy-container-scan` in [`.github/workflows/tests.yml`](https://github.com/Attrivishal/server-health-check/blob/main/.github/workflows/tests.yml) run `53267281225`)
- **Read-only rootfs in K8s & AWS:** [`deploy/helm/server-health-check/values.yaml`](https://github.com/Attrivishal/server-health-check/blob/main/deploy/helm/server-health-check/values.yaml) `[CI-VERIFIED]`, [`infra/aws/ecs.tf`](https://github.com/Attrivishal/server-health-check/blob/main/infra/aws/ecs.tf) & [`infra/aws/ecr.tf`](https://github.com/Attrivishal/server-health-check/blob/main/infra/aws/ecr.tf) `[TERRAFORM SOURCE ONLY]` / `[NOT DEPLOYED]`
- **Not verified:** Live AWS ECR image push and ECS Fargate container execution (`[NOT DEPLOYED]`).
