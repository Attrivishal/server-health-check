# Chapter 13: Application and Supply-Chain Security

A monitoring system sits at a privileged vantage point: it knows every critical endpoint in your organization, holds database credentials, and exposes live operational status. If an attacker compromises the monitor or its delivery pipeline, they gain reconnaissance into your infrastructure—or worse, a foothold inside your private network. This chapter explains security from first principles and examines every protective layer in **Server Health Check**, from constant-time password checks in Python to container hardening, supply-chain scanning, and source-only cloud IAM boundaries.

## Security Foundations: CIA, Identity, and Least Privilege

Security rests on three core properties: **Confidentiality** (only authorized parties can read data), **Integrity** (data and code cannot be tampered with), and **Availability** (authorized users can reach the service). Two distinct mechanisms enforce access:
- **Authentication:** Verifying *who* is making a request (for example, checking a username and password or an OIDC token).
- **Authorization:** Deciding *what* an authenticated identity is allowed to do (for example, `github-plan` can only read AWS state, whereas `github-deploy` can update ECS).

Across every layer, **least privilege** means granting each process, container, user, and CI job only the minimum permissions required to do its job—nothing more.

## Application Security in `src/health_monitor.py`

### HTTP Basic Authentication and `hmac.compare_digest`
`DedicatedServer` ([`src/health_monitor.py`](https://github.com/Attrivishal/server-health-check/blob/main/src/health_monitor.py#L813-L855)) serves `/health`, `/metrics`, `/`, and `/api/status`. The `/health` endpoint remains unauthenticated so Docker, Kubernetes, and load balancers can probe liveness. When `STATUS_AUTH_USER` or `METRICS_AUTH_USER` is set—and *mandatorily* whenever cloud `DATABASE_URL` mode is enabled—all other paths require **HTTP Basic Authentication**.

In `_authorized()` (L813–L830), the server decodes the `Authorization: Basic ...` header and verifies the credentials using **`hmac.compare_digest(provided, expected)`** rather than `provided == expected`:
- **Why constant-time comparison matters:** A standard `==` comparison stops at the first mismatched byte, taking slightly fewer nanoseconds for wrong prefixes than right prefixes. An attacker measuring thousands of response times (**timing side-channel attack**) can guess passwords byte by byte. `hmac.compare_digest()` takes the same amount of time regardless of where characters differ.

### Limitations of Basic Auth vs. Enterprise SSO
Basic Authentication is simple and requires zero external identity servers, making it suitable for local or single-operator prototypes. However, it has real limitations: static shared passwords have no MFA, no automatic short-lived token expiration, and no per-user audit trail or role-based access control. In enterprise production, Basic Auth should be replaced by **OIDC / SSO** (such as Amazon Cognito, Okta, or an Identity-Aware Proxy at the load balancer `[FUTURE IMPROVEMENT]`).

### URL Credential Sanitization and Secret Handling
Because monitoring configs might accidentally include URLs like `https://user:secret@api.example.com/health`, `_sanitize_target()` ([L779–L786](https://github.com/Attrivishal/server-health-check/blob/main/src/health_monitor.py#L779-L786)) parses HTTP URLs with `urlsplit()` and strips `username` and `password` before returning `/api/status`. Secrets (`.env`, `*.tfvars`, `*.tfstate*`) are excluded in `.gitignore` and passed via environment variables or AWS Secrets Manager rather than committed to source control.

## Container, Kubernetes, and AWS Security Boundaries

| Layer | Security Controls in This Repository | Status |
|---|---|---|
| **Docker & Compose** | Non-root `USER 10001:10001`, `apt-get upgrade -y`, `128.0.0.1` host port binding, `TEST_CONTROL_ENABLED=false` default | `[IMPLEMENTED AND TESTED]` / `[CI-VERIFIED]` |
| **Kubernetes Helm Chart** | `runAsNonRoot: true`, `runAsUser: 10001`, `readOnlyRootFilesystem: true`, `capabilities.drop: ["ALL"]`, writable `/tmp` `emptyDir` | `[CI-VERIFIED]` (via `helm-kind-smoke`) |
| **AWS Infrastructure** | Private subnets for ECS & RDS, chained Security Groups (`ALB → ECS → RDS:5432`), TLS 1.3 ALB + HTTP→HTTPS redirect, KMS-encrypted S3 state, `rds.force_ssl=1`, `manage_master_user_password=true`, Secrets Manager, OIDC roles refusing `:root` | `[TERRAFORM SOURCE ONLY]` / `[NOT DEPLOYED]` |

Notice the difference between **application security** (code-level checks like `hmac.compare_digest` and `_sanitize_target`) and **infrastructure security** (network segmentation, read-only root filesystems, dropped Linux capabilities, and IAM boundaries). Both are necessary: if an attacker bypasses a web check, a non-root, read-only container in a private subnet limits the blast radius.

## Software Supply-Chain Security & DevSecOps CI

Modern breaches often target **dependencies and CI pipelines** rather than application code directly (**supply-chain attacks**). This repository defends its build and IaC pipeline through multiple `[CI-VERIFIED]` gates in [`.github/workflows/tests.yml`](https://github.com/Attrivishal/server-health-check/blob/main/.github/workflows/tests.yml), [`codeql.yml`](https://github.com/Attrivishal/server-health-check/blob/main/.github/workflows/codeql.yml), [`.github/dependabot.yml`](https://github.com/Attrivishal/server-health-check/blob/main/.github/dependabot.yml), and [`SECURITY.md`](https://github.com/Attrivishal/server-health-check/blob/main/SECURITY.md):
- **Pinned runtime dependencies:** `requirements.txt` pins exact `psycopg` and `psycopg-pool` versions.
- **Trivy (Container & Terraform):** Scans both the built Docker image and `infra/aws` for `HIGH,CRITICAL` CVEs and misconfigurations, uploading **SARIF** reports and failing CI on unfixed/misconfigured findings.
- **CodeQL SAST & Ruff:** Static analysis scans Python and GitHub Actions workflows for injection, unsafe permissions, and lint defects.
- **TFLint & Checkov:** Validate Terraform against AWS rulesets and policy-as-code checks.
- **Dependabot & `SECURITY.md`:** Weekly automated dependency PRs plus private vulnerability reporting via GitHub Security Advisories.
- **Immutable ECR tags (`[TERRAFORM SOURCE ONLY]`):** Prevents overwriting an existing image tag (`sha-*`) in production.

## Production Scenario: Leaked URL Password & Vulnerable Base Image

Suppose an engineer temporarily configures a health check URL containing an API password (`https://svc:prodpass123@internal.api/health`) and pushes a Docker build containing an unpatched OpenSSL vulnerability in `python:3.12-slim`. Two defenses catch both risks automatically: `_sanitize_target()` strips `svc:prodpass123@` from `/api/status` so operators viewing the dashboard never see the credential, while `trivy-container-scan` in GitHub Actions detects the `HIGH` CVE during CI (`apt-get upgrade -y` patches OS packages at build time, and Trivy blocks any remaining unpatched `HIGH,CRITICAL` image from passing).

---

## 1. Chapter Summary
Security in **Server Health Check** spans application code (`hmac.compare_digest` Basic Auth, `_sanitize_target`, fail-fast cloud auth), hardened containers (`UID 10001`, `readOnlyRootFilesystem`, dropped Linux capabilities), `[TERRAFORM SOURCE ONLY]` AWS boundaries (private subnets, chained Security Groups, TLS 1.3, Secrets Manager, KMS S3 state, keyless OIDC), and `[CI-VERIFIED]` supply-chain gates (pinned `requirements.txt`, Trivy SARIF, CodeQL, Ruff, TFLint, Checkov, Dependabot, `SECURITY.md`).

## 2. Key Terms
- **Authentication vs. Authorization:** Verifying identity versus enforcing what that identity may access.
- **`hmac.compare_digest`:** Constant-time string/byte comparison that prevents timing side-channel attacks.
- **Target Sanitization:** Removing embedded credentials from URLs before exposing them via `/api/status`.
- **SARIF:** Standard Static Analysis Results Interchange Format uploaded by Trivy/CodeQL to GitHub Security.
- **Least Privilege:** Restricting users, containers, security groups, and IAM roles to the minimum required permissions.

## 3. Architecture Decision
**Decision:** Combine stdlib constant-time Basic Auth and URL sanitization at the app layer with non-root/read-only container isolation and automated CI security scanning (Trivy, CodeQL, Checkov, TFLint).
**Why:** Protects local and CI-verified workloads with zero external auth dependencies while clearly documenting that enterprise deployments require OIDC/SSO (`[FUTURE IMPROVEMENT]`).

## 4. Failure Model
- **Missing `STATUS_AUTH_*` in cloud mode:** `create_history_store()` refuses to start (`ValueError`).
- **Invalid Basic Auth header:** `DedicatedServer` returns `HTTP 401` with `WWW-Authenticate`.
- **`HIGH` or `CRITICAL` CVE / IaC misconfiguration:** `trivy-container-scan` and `trivy-terraform-scan` exit `1` and fail CI.

## 5. Production Exercise
Run the Basic Auth and URL sanitization unit tests in [`tests/test_monitor.py`](https://github.com/Attrivishal/server-health-check/blob/main/tests/test_monitor.py), and run Ruff lint locally:

```bash
python3 -m unittest tests.test_monitor.FoundationTests.test_status_basic_auth_accepts_and_rejects_credentials tests.test_monitor.NetworkCheckTests.test_status_api_exposes_sanitized_targets_and_thresholds -v && ruff check --no-cache --config pyproject.toml src tests
```

Notice how `/health` remains accessible without credentials while `/api/status` enforces Basic Auth and strips `supersecret`.

## 6. Interview Explanation
> *"We apply defense in depth: the Python app uses `hmac.compare_digest` for constant-time Basic Auth, enforces auth in cloud mode, and strips embedded URL credentials in `_sanitize_target()`. Containers run as non-root UID 10001 with `readOnlyRootFilesystem` and dropped capabilities in Helm/ECS, and our CI pipeline enforces Ruff, CodeQL SAST, Trivy image/Terraform SARIF gates, TFLint, and Checkov—while documenting that Basic Auth should be replaced by OIDC/SSO for enterprise multi-user access."*

## 7. Review Questions
1. Why does `_authorized()` use `hmac.compare_digest()` instead of Python's `==` operator?
2. Why does `/health` bypass Basic Authentication on `DedicatedServer` while `/api/status` and `/metrics` enforce it?
3. What is the difference between what Trivy scans and what CodeQL scans in this repository?

## 8. Next Chapter Link
Next: **Chapter 14: Prometheus Metrics** (`14-prometheus-metrics.md`), where we examine pull-based metrics, counters, gauges, one-hot status encoding, and `monitor_probe_freshness_seconds`.

## 9. Sources and Evidence
- **App auth, sanitization & threat model:** [`src/health_monitor.py`](https://github.com/Attrivishal/server-health-check/blob/main/src/health_monitor.py) (`_sanitize_target` L779–L786, `DedicatedServer._authorized` L813–L830), [`docs/threat-model.md`](https://github.com/Attrivishal/server-health-check/blob/main/docs/threat-model.md) `[IMPLEMENTED AND TESTED]`
- **Container & Helm security:** [`Dockerfile`](https://github.com/Attrivishal/server-health-check/blob/main/Dockerfile#L23), [`deploy/helm/server-health-check/values.yaml`](https://github.com/Attrivishal/server-health-check/blob/main/deploy/helm/server-health-check/values.yaml) `[CI-VERIFIED]`
- **DevSecOps CI & SAST:** [`.github/workflows/tests.yml`](https://github.com/Attrivishal/server-health-check/blob/main/.github/workflows/tests.yml) (run `53267281225`), [`.github/workflows/codeql.yml`](https://github.com/Attrivishal/server-health-check/blob/main/.github/workflows/codeql.yml) (run `53267281188`), [`.github/dependabot.yml`](https://github.com/Attrivishal/server-health-check/blob/main/.github/dependabot.yml), [`SECURITY.md`](https://github.com/Attrivishal/server-health-check/blob/main/SECURITY.md) `[CI-VERIFIED]`
- **AWS security architecture:** [`infra/aws/`](https://github.com/Attrivishal/server-health-check/tree/main/infra/aws), [`infra/bootstrap/`](https://github.com/Attrivishal/server-health-check/tree/main/infra/bootstrap), [`.github/workflows/deploy-aws-oidc.yml`](https://github.com/Attrivishal/server-health-check/blob/main/.github/workflows/deploy-aws-oidc.yml) `[TERRAFORM SOURCE ONLY]` / `[NOT DEPLOYED]`
- **Not verified:** Enterprise OIDC/SSO integration (`[FUTURE IMPROVEMENT]`) and live AWS IAM/Secrets Manager/KMS enforcement (`[NOT DEPLOYED]`).
