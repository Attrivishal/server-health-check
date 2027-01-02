# Chapter 29: DevSecOps and Supply-Chain Security

Traditional software teams treated security as a final gate: developers wrote code, operations built servers, and a separate security team audited the system right before release. That model breaks under continuous delivery because findings arrive too late, fixes require expensive rework, and modern applications assemble most of their runtime from third-party libraries, base container images, and CI/CD plugins. **DevSecOps** integrates automated security verification directly into the developer workflow and CI/CD pipeline so every commit is checked for code flaws, vulnerable dependencies, misconfigured infrastructure, and supply-chain risks before anything ships.

This chapter examines how `server-health-check` implements DevSecOps and supply-chain controls across [`.github/workflows/tests.yml`](https://github.com/Attrivishal/server-health-check/blob/main/.github/workflows/tests.yml), [`codeql.yml`](https://github.com/Attrivishal/server-health-check/blob/main/.github/workflows/codeql.yml), [`deploy-aws-oidc.yml`](https://github.com/Attrivishal/server-health-check/blob/main/.github/workflows/deploy-aws-oidc.yml), [`.github/dependabot.yml`](https://github.com/Attrivishal/server-health-check/blob/main/.github/dependabot.yml), [`SECURITY.md`](https://github.com/Attrivishal/server-health-check/blob/main/SECURITY.md), and [`docs/threat-model.md`](https://github.com/Attrivishal/server-health-check/blob/main/docs/threat-model.md)—while clearly stating what is `[CI-VERIFIED]`, what is `[TERRAFORM SOURCE ONLY]` / `[NOT DEPLOYED]`, and where CI scanning has inherent limits.

## Shift-Left Security and Defense in Depth

**Shift-left security** means moving security checks earlier in the software lifecycle—from production audits into local linting, pull-request checks, and pre-push image scans. No single scanner catches every class of risk, so the repository layers multiple specialized tools across different artifact types:

| Layer | Tool / Control | Target | Enforcement in This Repository |
| --- | --- | --- | --- |
| Code lint & bug patterns | **Ruff** (`ruff==0.17.8`) | `src/`, `tests/` | Fails CI (`[CI-VERIFIED]`) |
| Semantic SAST | **CodeQL** | `python`, `actions` | Uploads SARIF & alerts (`[CI-VERIFIED]`) |
| Container CVEs | **Trivy** (`v0.77.0`) | Built Docker image | SARIF artifact + fails on `HIGH,CRITICAL` (`[CI-VERIFIED]`) |
| IaC misconfigurations | **Trivy** (`config`) | `infra/aws` | SARIF artifact + fails on `HIGH,CRITICAL` (`[CI-VERIFIED]`) |
| IaC linting | **TFLint** (`aws` `0.33.0`) | `infra/aws` | Fails CI on lint errors (`[CI-VERIFIED]`) |
| Policy-as-Code | **Checkov** | `infra/aws`, `infra/bootstrap` | Advisory `--soft-fail` (`[CI-VERIFIED]`) |
| Dependency updates | **Dependabot** | `github-actions`, `pip`, `docker` | Weekly automated PRs (`[CI-VERIFIED]`) |
| Coordinated disclosure | **GitHub Security Advisories** | All repo components | Documented in `SECURITY.md` (`[DOCUMENTED]`) |

## Static Analysis: Ruff and CodeQL

### Ruff (`ruff-lint`)

**Ruff** is a fast Python linter that checks source code without executing it. In [`pyproject.toml`](https://github.com/Attrivishal/server-health-check/blob/main/pyproject.toml), the repository enables rule families `E`, `F`, `W`, `B` (flake8-bugbear), `SIM` (simplify), `BLE` (blind-except), `EXE` (executable-script permissions), and `RUF`, while ignoring `E501` (long SQL/Prometheus strings) and excluding `TRY` so `load_configuration()` preserves its uniform `ValueError` contract. CI pins `ruff==0.17.8` in `tests.yml` so new upstream rules cannot unexpectedly break unrelated pull requests.

### CodeQL SAST (`.github/workflows/codeql.yml`)

**Static Application Security Testing (SAST)** analyzes source code for security vulnerabilities such as injection, unsafe deserialization, path traversal, and workflow-expression injection. Unlike a style linter, **CodeQL** builds a relational database of code syntax and data flow and runs semantic queries (`queries: security-extended,security-and-quality`) across two languages: `python` and `actions` (GitHub Actions workflow files themselves). Scanning `actions` is critical because untrusted pull-request inputs interpolated into `run:` blocks can compromise CI runners.

## Container and IaC Scanning: Trivy, TFLint, Checkov, and SARIF

### Vulnerability Severity, `HIGH,CRITICAL` Gates, and `ignore-unfixed`

Vulnerability databases (such as NVD and OS distro advisories) classify CVEs as `LOW`, `MEDIUM`, `HIGH`, or `CRITICAL` based on exploitability and impact. In `tests.yml`, `TRIVY_SEVERITY: "HIGH,CRITICAL"` and `TRIVY_EXIT_CODE: "1"` enforce a hard build gate:

- **Container image scan (`trivy-container-scan`):** Builds `server-health-check-monitor:ci` (which runs `apt-get upgrade -y` in [`Dockerfile`](https://github.com/Attrivishal/server-health-check/blob/main/Dockerfile) to pull patched Debian packages) and runs Trivy with `ignore-unfixed: true`. Ignoring unfixed CVEs prevents CI from blocking permanently on upstream base-image packages that have no vendor patch yet, while the SARIF artifact preserves visibility for periodic review.
- **Pre-push gate (`deploy-aws-oidc.yml`):** Before pushing an image to Amazon ECR (`[TERRAFORM SOURCE ONLY]` / `[NOT DEPLOYED]`), the deployment workflow scans the exact built image with `severity: HIGH,CRITICAL` and `exit-code: "1"`, stopping vulnerable artifacts from ever reaching the registry.

### IaC Scanning and Policy-as-Code

Infrastructure-as-Code (IaC) mistakes—like public S3 buckets, unencrypted databases, or overly broad security groups—create cloud exposure before a single line of application code runs:

- **TFLint (`tflint`):** Validates AWS-specific Terraform syntax, deprecated types, and provider rules (`plugin "aws"` `0.33.0` in [`infra/aws/.tflint.hcl`](https://github.com/Attrivishal/server-health-check/blob/main/infra/aws/.tflint.hcl)).
- **Trivy IaC (`trivy-terraform-scan`):** Scans `infra/aws` (`scan-type: config`) and fails the build on `HIGH,CRITICAL` misconfigurations.
- **Checkov (`checkov-policy-scan`):** Evaluates **policy-as-code** checks across both `infra/aws` and `infra/bootstrap`. Because `tests.yml` runs Checkov with `--compact --soft-fail`, Checkov surfaces advisory compliance findings in logs without blocking merges, while Trivy enforces the hard `HIGH,CRITICAL` gate.

### SARIF (Static Analysis Results Interchange Format)

Both Trivy jobs run twice: first with `format: sarif` and `exit-code: "0"` to upload `trivy-image-sarif` and `trivy-terraform-sarif` workflow artifacts, and second with `format: table` and `exit-code: "1"` to fail the job. **SARIF** is a standardized JSON schema for static-analysis findings that records rule IDs, severity, file paths, line numbers, and remediation links so tools and GitHub Security tabs can ingest results uniformly.

## Software Supply-Chain Security

Modern software supply chains extend beyond your own `src/` directory to include PyPI packages, Docker base images, GitHub Actions, and deployment pipelines.

### Pinned Dependencies, Dependabot, and SBOM Concepts

- **Pinned dependencies:** [`requirements.txt`](https://github.com/Attrivishal/server-health-check/blob/main/requirements.txt) pins exact versions (`psycopg[binary]==3.3.11`, `psycopg-pool==3.3.4`) rather than floating ranges like `>=3.0`, ensuring reproducible builds and preventing surprise upstream updates from breaking or compromising a release.
- **Dependabot (`.github/dependabot.yml`):** Automated weekly checks across `github-actions`, `pip`, and `docker` open pull requests when newer versions or security patches appear, letting CI validate every upgrade before merge.
- **SBOM concepts:** A **Software Bill of Materials (SBOM)** is a machine-readable inventory (such as CycloneDX or SPDX) listing every OS package, Python wheel, and transitive dependency inside a release artifact. While Trivy can generate SBOMs and inspects the image's package inventory during scans, this repository does not currently publish standalone SBOM artifacts (`[FUTURE IMPROVEMENT]`).

### Immutable Image Tags, SHA-Based Deployments, and Third-Party Actions

- **Immutable image tags & SHA-based deployments:** Mutable tags like `:latest` can be overwritten silently, making rollbacks unreliable and obscuring what code is actually running. In `deploy-aws-oidc.yml`, builds default to `sha-$(git rev-parse --short=12 HEAD)` and push to an ECR repository configured with immutable tags (`[TERRAFORM SOURCE ONLY]` / `[NOT DEPLOYED]`), binding every deployed container to an exact Git commit.
- **Third-party GitHub Actions:** Every `uses:` step in CI executes third-party code inside your runner. As noted explicitly in `tests.yml`, this repository uses explicit release tags (such as `actions/checkout@v7` and `aquasecurity/trivy-action@v0.36.0`) and recommends pinning to full 40-character commit SHAs during organization hardening, because git tags can theoretically be moved if an upstream maintainer account is compromised.

## CI/CD Trust Boundaries, Secrets, and Least Privilege

[`docs/threat-model.md`](https://github.com/Attrivishal/server-health-check/blob/main/docs/threat-model.md) defines explicit trust boundaries (`public/tenant network -> ALB -> ECS -> RDS`, `CI -> ECR`, `Terraform operator -> AWS`) and security controls:

- **Least-privilege workflow permissions:** `tests.yml` and `deploy-aws-oidc.yml` declare `permissions: id-token: write` and `contents: read` rather than broad `write-all` tokens; `codeql.yml` requests only `security-events: write`, `packages: read`, `actions: read`, and `contents: read`.
- **Secrets in logs & OIDC:** Neither `tests.yml` nor `deploy-aws-oidc.yml` stores long-lived `AWS_ACCESS_KEY_ID` secrets. `deploy-aws-oidc.yml` uses short-lived OIDC tokens, requires manual `confirm_deploy == 'DEPLOY'` inside the protected `aws-deploy` environment, and explicitly refuses any ARN ending in `:root` (`[TERRAFORM SOURCE ONLY]` / `[NOT DEPLOYED]`). Application logs sanitize probe URLs so embedded credentials are never written to stdout or JSONL files (`[IMPLEMENTED AND TESTED]`).
- **Secret scanning & advisories:** GitHub native secret scanning/push protection is a repository-level platform setting (`[REQUIRES VERIFICATION]` in GitHub Settings), while [`SECURITY.md`](https://github.com/Attrivishal/server-health-check/blob/main/SECURITY.md) directs researchers to report vulnerabilities privately via **GitHub Security Advisories** with a 72-hour acknowledgment target (`[DOCUMENTED]`).

## Triage, False Positives, and What CI Scanning Cannot Prove

**Test evidence is not security evidence:** 42 passing unit and integration tests prove functional behavior, not that dependencies lack CVEs or IAM policies are least-privilege. Conversely, **security scans have limits**:

1. **False positives & triage:** Scanners flag theoretical issues (for example, a CVE in a library function the application never calls, or a Checkov rule assuming a multi-tenant production VPC rather than a cost-bounded dev scope). Teams must triage findings—patching real risks, documenting accepted risks with owner and expiry (`docs/threat-model.md`), and avoiding blind suppression.
2. **Runtime & platform gaps:** CI scanners cannot verify live GitHub repository protection rules, IAM Identity Center setup, TLS certificate issuance, or zero-day vulnerabilities not yet in CVE databases.

## Production Incident: A Compromised Upstream Action Tag

Consider a realistic supply-chain incident: a maintainer account for a popular third-party GitHub Action is phished, and the attacker force-pushes malicious code onto the `@v4` release tag to exfiltrate `GITHUB_TOKEN` and environment variables from runner memory.

- **Blast radius in this repository:** Because `tests.yml` uses `contents: read` and holds no live AWS deployment credentials (`terraform-plan` and `deploy-aws-oidc.yml` require configured OIDC role variables and protected environments), the attacker cannot push directly to `main` or assume the production deploy role without environment approval.
- **Remediation:** Pin every third-party `uses:` step to an audited 40-character commit SHA, enable Dependabot (`github-actions`) to propose verified SHA bumps, and restrict workflow permissions to the minimum required scopes.

---

## 1. Chapter Summary
`server-health-check` implements layered DevSecOps across code, containers, dependencies, and IaC: Ruff (`ruff==0.17.8`), CodeQL (`python`, `actions`), Trivy container and Terraform scans (`HIGH,CRITICAL` fail gate + SARIF artifacts), TFLint, Checkov (`--soft-fail`), pinned `requirements.txt`, weekly Dependabot PRs, and coordinated disclosure via GitHub Security Advisories (`[CI-VERIFIED]` / `[DOCUMENTED]`). Source-only AWS delivery (`deploy-aws-oidc.yml`) adds pre-push Trivy blocking, immutable `sha-<12>` tags, and keyless OIDC (`[TERRAFORM SOURCE ONLY]` / `[NOT DEPLOYED]`).

## 2. Key Terms
- **Shift-Left Security:** Running automated security checks during coding and CI rather than waiting for post-build audits.
- **SAST:** Static analysis of source code and workflow definitions (CodeQL, Ruff) without executing the program.
- **SARIF:** Standardized JSON output format for exchanging static-analysis and vulnerability findings.
- **Policy-as-Code:** Automated compliance rules evaluated against IaC definitions (Checkov, Trivy `config`).
- **SBOM:** Machine-readable inventory of all software components and transitive dependencies in an artifact.

## 3. Architecture Decision
**Decision:** Enforce `HIGH,CRITICAL` failure gates in Trivy (with `ignore-unfixed: true` for OS packages in container scans) and run Checkov with `--soft-fail`, while pinning Python packages in `requirements.txt` and planning SHA pinning for third-party actions.
**Why:** Prevents known fixable critical vulnerabilities from blocking on unpatchable upstream OS packages while preserving full SARIF and Checkov audit visibility.

## 4. Failure Model
- **Critical CVE in `python:3.12-slim` or `psycopg`:** `trivy-container-scan` exits `1` in CI, and `deploy-aws-oidc.yml` aborts before `docker push` (`[TERRAFORM SOURCE ONLY]`).
- **High-severity Terraform misconfiguration:** `trivy-terraform-scan` exits `1` and blocks PRs before `terraform-plan` runs.
- **Stale unfixed CVEs ignored by `ignore-unfixed: true`:** Remain visible in `trivy-image-sarif` artifacts and require periodic human triage.

## 5. Production Exercise
Run the exact local static and policy checks that mirror CI (assuming `ruff` and `checkov` are installed locally) and inspect the SARIF upload steps in `.github/workflows/tests.yml`:

```bash
ruff check --no-cache --config pyproject.toml src tests
checkov -d infra/aws -d infra/bootstrap --framework terraform --compact --soft-fail
```

## 6. Interview Explanation
> *"We embed DevSecOps directly into CI/CD rather than treating security as a manual post-build step. Every push runs pinned Ruff linting, CodeQL SAST across Python and GitHub Actions, Trivy container and Terraform scans that upload SARIF reports and fail on fixable `HIGH,CRITICAL` findings, TFLint, Checkov policy checks, and weekly Dependabot updates. Dependencies are pinned in `requirements.txt`, the container runs non-root (`10001:10001`), and our source-only AWS deploy workflow scans `sha-*` images with Trivy before pushing to ECR via keyless OIDC."*

## 7. Review Questions
1. Why does `trivy-container-scan` enable `ignore-unfixed: true`, and what operational risk does that create if SARIF artifacts are never reviewed?
2. What is the difference between `trivy-terraform-scan` and `checkov-policy-scan` in `.github/workflows/tests.yml`?
3. Why is pinning third-party GitHub Actions to full commit SHAs stronger than pinning to `@v4` release tags?

## 8. Next Chapter Link
Next: **Chapter 30: Fault Injection and Smoke Testing** (`30-fault-injection-and-smoke-testing.md`), where we trace how `slowweb` and `scripts/scenario_smoke.sh` verify `ready -> unhealthy -> recovered -> unhealthy` state transitions under real container networking.

## 9. Sources and Evidence
- **CI security gates (Ruff, Trivy SARIF/fail, TFLint, Checkov):** [`.github/workflows/tests.yml`](https://github.com/Attrivishal/server-health-check/blob/main/.github/workflows/tests.yml), [`pyproject.toml`](https://github.com/Attrivishal/server-health-check/blob/main/pyproject.toml), [`infra/aws/.tflint.hcl`](https://github.com/Attrivishal/server-health-check/blob/main/infra/aws/.tflint.hcl) `[CI-VERIFIED]`
- **CodeQL SAST & Dependabot:** [`.github/workflows/codeql.yml`](https://github.com/Attrivishal/server-health-check/blob/main/.github/workflows/codeql.yml), [`.github/dependabot.yml`](https://github.com/Attrivishal/server-health-check/blob/main/.github/dependabot.yml) `[CI-VERIFIED]`
- **Security policy, threat model, pinned deps, non-root image:** [`SECURITY.md`](https://github.com/Attrivishal/server-health-check/blob/main/SECURITY.md), [`docs/threat-model.md`](https://github.com/Attrivishal/server-health-check/blob/main/docs/threat-model.md), [`requirements.txt`](https://github.com/Attrivishal/server-health-check/blob/main/requirements.txt), [`Dockerfile`](https://github.com/Attrivishal/server-health-check/blob/main/Dockerfile) `[IMPLEMENTED]` / `[DOCUMENTED]`
- **OIDC pre-push Trivy gate & immutable `sha-*` ECR tags:** [`.github/workflows/deploy-aws-oidc.yml`](https://github.com/Attrivishal/server-health-check/blob/main/.github/workflows/deploy-aws-oidc.yml) `[TERRAFORM SOURCE ONLY]` / `[NOT DEPLOYED]`
- **Platform settings & future gaps:** GitHub Secret Scanning (`[REQUIRES VERIFICATION]`), standalone SBOM artifact publishing (`[FUTURE IMPROVEMENT]`).
