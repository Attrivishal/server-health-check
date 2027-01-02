# Chapter 23: Helm and the Repository Chart

Writing raw Kubernetes YAML files works for one environment, but copying and editing manifests for every change—changing image tags, port numbers, or monitored service lists—quickly drifts out of sync. **Helm** solves this by acting as a package manager and templating engine for Kubernetes. This chapter explains Helm from first principles, walks through every file in [`deploy/helm/server-health-check/`](https://github.com/Attrivishal/server-health-check/tree/main/deploy/helm/server-health-check), examines its hardened security context, and compares Helm against Docker Compose and Terraform.

## Helm Fundamentals: Charts, Values, Templates, and Releases

A **Helm chart** is a packaged collection of parameterized Kubernetes YAML **templates** (`templates/`), default configuration **values** (`values.yaml`), and metadata (`Chart.yaml`). When you run `helm install shc ...` or `helm upgrade shc ...`, Helm merges `values.yaml` (plus any `--set` flags) into the Go templates, **renders** final Kubernetes YAML, sends it to the Kubernetes API server, and records a versioned **release** (`shc` revision `1`, `2`, `3`...). If revision `2` breaks, `helm rollback shc 1` restores the prior working manifests.

## Repository Chart Structure (`deploy/helm/server-health-check/`)

1. **[`Chart.yaml`](https://github.com/Attrivishal/server-health-check/blob/main/deploy/helm/server-health-check/Chart.yaml):** Declares `apiVersion: v2`, `name: server-health-check`, `type: application`, chart `version: 0.1.0`, and `appVersion: "1.0.0"`.
2. **[`templates/_helpers.tpl`](https://github.com/Attrivishal/server-health-check/blob/main/deploy/helm/server-health-check/templates/_helpers.tpl):** Defines reusable label and naming helpers (`shc.fullname` and `shc.labels`).
3. **[`templates/configmap.yaml`](https://github.com/Attrivishal/server-health-check/blob/main/deploy/helm/server-health-check/templates/configmap.yaml):** Renders `values.yaml`'s `config.services` and `config.thresholds` into `services.json` and `thresholds.json` via `toPrettyJson`. (Note: There is **no** `templates/secret.yaml` in this chart; adding PostgreSQL `DATABASE_URL` support in Kubernetes would require a `Secret` template or External Secrets `[FUTURE IMPROVEMENT]`.)
4. **[`templates/service.yaml`](https://github.com/Attrivishal/server-health-check/blob/main/deploy/helm/server-health-check/templates/service.yaml):** Exposes `ClusterIP` ports `8088` (`status`) and `9090` (`metrics`).
5. **[`templates/deployment.yaml`](https://github.com/Attrivishal/server-health-check/blob/main/deploy/helm/server-health-check/templates/deployment.yaml):** Configures the Pod spec, environment variables (`SERVICES_CONFIG`, `THRESHOLDS_CONFIG`, `LOG_FILE=/tmp/monitor.jsonl`, `HEARTBEAT_FILE=/tmp/monitor-heartbeat`), Prometheus scrape annotations (`prometheus.io/scrape: "true"`, `port: "9090"`, `path: "/metrics"`), `/health` liveness and readiness probes, and volume mounts.

## Security Context, Read-Only Root, and Writable `/tmp`

Both `podSecurityContext` and `containerSecurityContext` in [`values.yaml`](https://github.com/Attrivishal/server-health-check/blob/main/deploy/helm/server-health-check/values.yaml#L20-L31) enforce strict runtime hardening:
- **`runAsNonRoot: true` and `runAsUser: 10001`:** Refuses to start the Pod if the image ever tries to run as `root`.
- **`readOnlyRootFilesystem: true` and `capabilities.drop: ["ALL"]`:** Prevents any writes to `/app` or OS binaries and strips all Linux root capabilities.
- **Writable `/tmp` `emptyDir`:** Because `/app` and `/var/log` are read-only, `deployment.yaml` mounts an ephemeral `emptyDir` volume at `/tmp` so `LOG_FILE` (`/tmp/monitor.jsonl`) and `HEARTBEAT_FILE` (`/tmp/monitor-heartbeat`) succeed cleanly.

## Helm Lint, `kind` Smoke Testing, and Immutable Tags

Notice that `values.yaml` defaults `image.tag` to `"latest"` for local convenience, whereas immutable deployments should pass a commit-SHA tag via `--set image.tag=sha-...`. In [`.github/workflows/tests.yml`](https://github.com/Attrivishal/server-health-check/blob/main/.github/workflows/tests.yml#L304-L335) (`helm-kind-smoke`, `[CI-VERIFIED]`):
1. `helm lint deploy/helm/server-health-check` validates chart syntax and template rendering.
2. `docker build -t server-health-check-monitor:kind .` builds the image and loads it into a `kind` cluster (`cluster_name: kind`).
3. `helm install shc ... --set image.tag=kind --wait --timeout 120s` deploys the chart and blocks until `readinessProbe` (`GET /health`) passes.
4. `kubectl port-forward svc/shc 18088:8088` + `curl -fsS http://127.0.0.1:18088/health` verifies live HTTP `200` `{"status":"ok"}`.

## Comparing Helm with Docker Compose and Terraform

| Tool | What It Manages | Role in This Repository |
|---|---|---|
| **Docker Compose** | Local multi-container stacks on one host. | Local dev & fault-injection (`compose.yaml`, `[CI-VERIFIED]`). |
| **Helm** | Versioned *application releases inside* an existing Kubernetes cluster. | K8s portability (`deploy/helm/`, `[CI-VERIFIED]` via `kind`). |
| **Terraform** | Underlying *cloud infrastructure* (VPC, RDS, ECS, S3, IAM). | AWS target (`infra/`, `[TERRAFORM SOURCE ONLY]` / `[NOT DEPLOYED]`). |

## Production Scenario: A Bad `values.yaml` Override Caught by `readinessProbe` and Rollback

Suppose an operator runs `helm upgrade shc ... --set image.tag=broken-build --wait --timeout 120s`. Kubernetes creates a new Pod, `kubelet` checks `readinessProbe` (`GET /health`), and the broken container fails to answer. `helm upgrade --wait` aborts with a timeout error while the prior healthy Pod stays up; running `helm rollback shc` restores the previous release cleanly.

---

## 1. Chapter Summary
[`deploy/helm/server-health-check/`](https://github.com/Attrivishal/server-health-check/tree/main/deploy/helm/server-health-check) packages the monitor into a versioned Helm chart (`Chart.yaml`, `values.yaml`, `_helpers.tpl`, `configmap.yaml`, `service.yaml`, `deployment.yaml`). It enforces `runAsNonRoot`, `runAsUser: 10001`, `readOnlyRootFilesystem: true`, `drop: ["ALL"]`, writable `/tmp` `emptyDir`, `/health` probes, and Prometheus scrape annotations—verified in CI via `helm lint` and a live `kind` cluster smoke test (`[CI-VERIFIED]`).

## 2. Key Terms
- **Helm Chart & Release:** Parameterized Kubernetes template package and a specific deployed instance/revision of it.
- **`values.yaml`:** Default configuration inputs merged into `templates/`.
- **`securityContext`:** Pod/container settings enforcing non-root UID, read-only rootfs, and dropped capabilities.
- **`emptyDir`:** Ephemeral Pod-scoped writable directory mounted at `/tmp`.

## 3. Architecture Decision
**Decision:** Hardcode `runAsNonRoot`, `readOnlyRootFilesystem: true`, and `capabilities.drop: ["ALL"]` in `values.yaml`, and direct `LOG_FILE` and `HEARTBEAT_FILE` to a writable `/tmp` `emptyDir`.
**Why:** Meets Kubernetes Pod Security restricted-style best practices while allowing the Python monitor to write heartbeats and JSONL logs cleanly.

## 4. Failure Model
- **Template syntax error:** Caught immediately by `helm lint` in CI.
- **Broken container image:** `readinessProbe` on `/health` fails, preventing `helm --wait` from marking the release healthy.
- **PostgreSQL secrets in K8s:** Not included (`templates/secret.yaml` does not exist; `[FUTURE IMPROVEMENT]`).

## 5. Production Exercise
Inspect [`deploy/helm/server-health-check/values.yaml`](https://github.com/Attrivishal/server-health-check/blob/main/deploy/helm/server-health-check/values.yaml) and [`templates/deployment.yaml`](https://github.com/Attrivishal/server-health-check/blob/main/deploy/helm/server-health-check/templates/deployment.yaml), and trace every setting that allows `monitor` to run with `readOnlyRootFilesystem: true`. (Note: `helm` is not installed locally on the host Mac, so `helm lint` and `kind` are verified in GitHub Actions `helm-kind-smoke`.)

## 6. Interview Explanation
> *"Our Helm chart packages the monitor's Deployment, ClusterIP Service, and ConfigMap (`services.json` and `thresholds.json`), enforcing `runAsNonRoot` UID 10001, `readOnlyRootFilesystem`, dropped Linux capabilities, a writable `/tmp` `emptyDir`, Prometheus scrape annotations, and `/health` liveness/readiness probes. Every push lints the chart and installs it into a `kind` cluster in CI, while Terraform—not Helm—manages underlying AWS infrastructure."*

## 7. Review Questions
1. Why does `deployment.yaml` mount an `emptyDir` at `/tmp` when `readOnlyRootFilesystem: true` is set?
2. What is the difference between what Helm manages and what Terraform manages?
3. Why does `helm-kind-smoke` pass `--set image.tag=kind` instead of relying on `values.yaml`'s default `"latest"`?

## 8. Next Chapter Link
Next: **Chapter 24: AWS Networking** (`24-aws-networking.md`), where we study AWS accounts, regions, Availability Zones, 2-AZ VPCs, public/private subnets, VPC endpoints, NAT trade-offs, and chained security groups (`[TERRAFORM SOURCE ONLY]`).

## 9. Sources and Evidence
- **Helm chart files:** [`deploy/helm/server-health-check/Chart.yaml`](https://github.com/Attrivishal/server-health-check/blob/main/deploy/helm/server-health-check/Chart.yaml), [`values.yaml`](https://github.com/Attrivishal/server-health-check/blob/main/deploy/helm/server-health-check/values.yaml), [`templates/_helpers.tpl`](https://github.com/Attrivishal/server-health-check/blob/main/deploy/helm/server-health-check/templates/_helpers.tpl), [`templates/configmap.yaml`](https://github.com/Attrivishal/server-health-check/blob/main/deploy/helm/server-health-check/templates/configmap.yaml), [`templates/deployment.yaml`](https://github.com/Attrivishal/server-health-check/blob/main/deploy/helm/server-health-check/templates/deployment.yaml), [`templates/service.yaml`](https://github.com/Attrivishal/server-health-check/blob/main/deploy/helm/server-health-check/templates/service.yaml) `[CI-VERIFIED]`
- **CI `helm lint` + `kind` smoke test:** [`.github/workflows/tests.yml`](https://github.com/Attrivishal/server-health-check/blob/main/.github/workflows/tests.yml#L304-L335) (`helm-kind-smoke`, run `53267281225`) `[CI-VERIFIED]`
- **AWS ECS/EKS status:** [`infra/aws/`](https://github.com/Attrivishal/server-health-check/tree/main/infra/aws) targets ECS Fargate (not EKS) and is `[TERRAFORM SOURCE ONLY]` / `[NOT DEPLOYED]`.
- **Not verified:** Kubernetes `Secret` template for PostgreSQL (`[FUTURE IMPROVEMENT]`), local host `helm` execution (`helm` not installed on Mac), and live EKS deployment.
