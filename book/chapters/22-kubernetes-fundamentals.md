# Chapter 22: Kubernetes Fundamentals

Docker Compose is built for running containers on a single machine. Once an organization needs to run containers across a fleet of servers—automatically rescheduling crashed workloads onto healthy machines, rolling out zero-downtime updates, and routing internal traffic by service name—it turns to **Kubernetes**. At the same time, Kubernetes brings significant operational complexity and is not automatically required for a single monitoring service. This chapter teaches Kubernetes from first principles, maps each concept to [`deploy/helm/server-health-check/`](https://github.com/Attrivishal/server-health-check/tree/main/deploy/helm/server-health-check), and explains why **kind** is used in CI while **AWS ECS Fargate** remains the primary cloud target (`[TERRAFORM SOURCE ONLY]`).

## Clusters, Control Plane, Nodes, and Desired State

A Kubernetes **cluster** is a pool of worker machines (**nodes**) managed by a central **control plane**. Instead of issuing imperative commands like *"start container X on server 2"*, you submit YAML describing your **desired state** (for example, *"keep 1 replica of `monitor` running"*).

Three core components make that desired state real through continuous **reconciliation** loops:
- **API Server:** The control plane's front door that validates and stores desired-state objects.
- **Scheduler:** Watches for unscheduled workloads and places them onto a node that has enough available CPU and memory.
- **Kubelet:** An agent running on every worker node that pulls container images, starts containers, runs health probes, and reports status back to the API server.

## Pods, Deployments, ReplicaSets, and Services

- **Pod:** The smallest deployable unit in Kubernetes—a wrapper around one or more tightly coupled containers sharing a network IP and storage volumes (`monitor` in `templates/deployment.yaml`).
- **ReplicaSet & Deployment:** You rarely create bare Pods directly. A **Deployment** manages a **ReplicaSet**, which ensures the desired number of Pod replicas stay running. During an update, the Deployment creates a new ReplicaSet, waits for new Pods to pass readiness checks (**rolling update**), and scales down the old ReplicaSet—or **rolls back** if the new Pods fail.
- **Service & Kubernetes DNS:** Pod IPs change whenever a Pod is replaced. A **Service** (`templates/service.yaml`, type `ClusterIP`) gives Pods a stable virtual IP and a **Kubernetes DNS** name (for example, `shc.<namespace>.svc.cluster.local`), routing traffic across healthy Pod endpoints on ports `8088` and `9090`.

## ConfigMaps, Secrets, Resources, and Probes

- **ConfigMap & Secret:** **ConfigMaps** inject non-sensitive configuration (`templates/configmap.yaml` supplies `services.json` and `thresholds.json` mounted read-only at `/app/config`), whereas **Secrets** store sensitive credentials (not used in the base Helm chart, which defaults to local SQLite).
- **Resource Requests & Limits:** In `values.yaml`, `monitor` requests `100m` CPU and `128Mi` RAM (used by the scheduler to place the Pod) and sets **limits** of `500m` CPU and `256Mi` RAM (capping CPU throttling and OOM kills). Cluster-level **autoscaling** (such as HorizontalPodAutoscaler) can scale replicas based on CPU/metrics, though it is not configured in this single-replica chart (`[FUTURE IMPROVEMENT]`—and scaling monitor replicas naively would duplicate probes and split in-memory state).
- **Liveness, Readiness, and Startup Probes:**
  - **Liveness probe (`livenessProbe`):** Checks `GET /health` on `8088` every `10s` (`initialDelaySeconds: 10`). If it fails repeatedly, `kubelet` kills and restarts the Pod.
  - **Readiness probe (`readinessProbe`):** Checks `GET /health` every `5s` (`initialDelaySeconds: 5`). If it fails, Kubernetes removes the Pod from Service traffic without killing it.
  - **Startup probe:** Protects slow-booting apps before liveness begins (not configured in `deployment.yaml`, since `monitor` starts in under 2 seconds).

## Helm, Local `kind` Clusters, and Comparing Compose, Kubernetes, and ECS

**Helm** packages Kubernetes YAML templates (`templates/`) and configurable defaults (`values.yaml`) into a single versioned chart. To test that chart without paying for a cloud cluster, CI uses **`kind` (Kubernetes in Docker)**—which runs a real multi-layer Kubernetes control plane and node inside Docker containers. In [`.github/workflows/tests.yml`](https://github.com/Attrivishal/server-health-check/blob/main/.github/workflows/tests.yml#L304-L335) (`helm-kind-smoke`, `[CI-VERIFIED]`), CI lints the chart, loads the Docker image into `kind`, installs the release with `helm install --wait`, port-forwards `svc/shc 18088:8088`, and curls `/health`.

| Dimension | Docker Compose (`[CI-VERIFIED]`) | Kubernetes + Helm (`[CI-VERIFIED]` in `kind`) | AWS ECS Fargate (`[TERRAFORM SOURCE ONLY]`) |
|---|---|---|---|
| **Best For** | Local dev & single-host smoke tests | Portable multi-node orchestration | Serverless AWS container workloads |
| **Complexity** | Very low | High (control plane, CNI, RBAC) | Medium (AWS-managed control plane) |
| **Cloud Cost** | \$0 (local) | EKS adds ~\$73/mo control-plane fee | Zero control-plane fee; pay per task |

No production EKS cluster exists in this repository (`infra/aws/` targets ECS Fargate and is `[TERRAFORM SOURCE ONLY]` / `[NOT DEPLOYED]`).

## Production Scenario: A Failed Readiness Probe Halts a Bad Rollout

Suppose a broken image tag is deployed via `helm upgrade`. The Kubernetes Deployment creates a new Pod alongside the old healthy Pod. `kubelet` starts the new container and runs `readinessProbe` (`GET /health` on `8088`) every `5` seconds. Because the broken container fails `/health`, the new Pod never becomes `Ready`, `helm install --wait` times out with an error, and the existing healthy Pod continues serving traffic on `svc/shc` without downtime.

---

## 1. Chapter Summary
**Kubernetes** uses declarative desired-state reconciliation across a control plane (API server, scheduler) and worker nodes (`kubelet`) to manage Pods, Deployments, ReplicaSets, Services, and ConfigMaps. [`deploy/helm/server-health-check/`](https://github.com/Attrivishal/server-health-check/tree/main/deploy/helm/server-health-check) packages the monitor with `livenessProbe` and `readinessProbe` on `/health`, resource requests/limits, and ConfigMap mounts—verified in CI using `helm` and `kind` (`[CI-VERIFIED]`), while AWS ECS remains the primary cloud target (`[TERRAFORM SOURCE ONLY]` / `[NOT DEPLOYED]`).

## 2. Key Terms
- **Pod / Deployment / ReplicaSet:** Running container wrapper, rollout controller, and replica-count manager.
- **Reconciliation:** Continuous control-plane loop driving actual cluster state toward desired YAML state.
- **Service (`ClusterIP`) & DNS:** Stable virtual IP and internal DNS name (`svc/shc`) over ephemeral Pod IPs.
- **Liveness vs. Readiness Probe:** Restarting a dead container versus removing an unready Pod from Service traffic.
- **`kind`:** Kubernetes in Docker—a full local Kubernetes cluster used in CI (`helm-kind-smoke`).

## 3. Architecture Decision
**Decision:** Provide a hardened Helm chart verified in `kind` CI for Kubernetes portability, while choosing AWS ECS Fargate (`infra/aws/`) over Amazon EKS for the cloud reference architecture.
**Why:** Demonstrates Kubernetes fluency in CI without incurring EKS's ~$73/mo control-plane cost and cluster-management overhead for a single-service monitor.

## 4. Failure Model
- **Pod crash:** `kubelet` restarts the container; `Deployment` maintains `replicas: 1`.
- **Bad image rollout:** `readinessProbe` fails, blocking rollout completion (`--wait`) while keeping the prior healthy Pod active.
- **Scaling `replicas > 1` without sharding (`[FUTURE IMPROVEMENT]`):** Would duplicate probes and split in-memory `ServiceState`.

## 5. Production Exercise
Inspect [`deploy/helm/server-health-check/templates/deployment.yaml`](https://github.com/Attrivishal/server-health-check/blob/main/deploy/helm/server-health-check/templates/deployment.yaml) and [`.github/workflows/tests.yml`](https://github.com/Attrivishal/server-health-check/blob/main/.github/workflows/tests.yml#L304-L335):
1. Note the exact `livenessProbe` and `readinessProbe` paths and timings.
2. Check how `helm-kind-smoke` verifies the deployed Service (`kubectl port-forward svc/shc 18088:8088` + `curl /health`) in GitHub Actions run `53267281225`.

## 6. Interview Explanation
> *"Kubernetes reconciles desired state across Pods, Deployments, Services, and ConfigMaps. We packaged Server Health Check as a Helm chart with `/health` liveness and readiness probes, resource requests/limits, and ConfigMap-mounted configs, and verified it end to end in a real `kind` cluster in GitHub Actions. For AWS, we chose ECS Fargate over EKS in Terraform to avoid EKS control-plane cost and operational overhead for a single service."*

## 7. Review Questions
1. Why does a Kubernetes `Service` exist if every `Pod` already gets an IP address?
2. What is the difference between `livenessProbe` failing and `readinessProbe` failing?
3. Why did this repository choose ECS Fargate over Amazon EKS in `infra/aws/`?

## 8. Next Chapter Link
Next: **Chapter 23: Helm and the Repository Chart** (`23-helm-and-the-repository-chart.md`), where we dissect `Chart.yaml`, `values.yaml`, Go templates, security contexts, and Helm rollbacks in detail.

## 9. Sources and Evidence
- **Helm chart & Kubernetes manifests:** [`deploy/helm/server-health-check/Chart.yaml`](https://github.com/Attrivishal/server-health-check/blob/main/deploy/helm/server-health-check/Chart.yaml), [`values.yaml`](https://github.com/Attrivishal/server-health-check/blob/main/deploy/helm/server-health-check/values.yaml), [`templates/deployment.yaml`](https://github.com/Attrivishal/server-health-check/blob/main/deploy/helm/server-health-check/templates/deployment.yaml), [`templates/service.yaml`](https://github.com/Attrivishal/server-health-check/blob/main/deploy/helm/server-health-check/templates/service.yaml), [`templates/configmap.yaml`](https://github.com/Attrivishal/server-health-check/blob/main/deploy/helm/server-health-check/templates/configmap.yaml) `[CI-VERIFIED]`
- **`kind` Kubernetes CI verification:** [`.github/workflows/tests.yml`](https://github.com/Attrivishal/server-health-check/blob/main/.github/workflows/tests.yml#L304-L335) (`helm-kind-smoke`, run `53267281225`) `[CI-VERIFIED]`
- **AWS ECS (not EKS) architecture:** [`infra/aws/ecs.tf`](https://github.com/Attrivishal/server-health-check/blob/main/infra/aws/ecs.tf) `[TERRAFORM SOURCE ONLY]` / `[NOT DEPLOYED]`
- **Not verified:** Production multi-node Kubernetes/EKS deployment, HorizontalPodAutoscaler, and local `helm` execution on the author's host Mac (where `helm` is not installed).
