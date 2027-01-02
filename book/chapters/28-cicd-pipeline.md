# Chapter 28: CI/CD Pipeline

Running tests manually on a developer laptop does not guarantee that a repository works on a clean machine, passes security scans, or deploys safely. **Continuous Integration (CI)** automatically builds and tests every commit on clean runners, while **Continuous Delivery (CD)** packages verified artifacts and drives repeatable deployments. This chapter traces the repository's complete CI/CD pipeline across [`.github/workflows/tests.yml`](https://github.com/Attrivishal/server-health-check/blob/main/.github/workflows/tests.yml), [`codeql.yml`](https://github.com/Attrivishal/server-health-check/blob/main/.github/workflows/codeql.yml), [`.github/dependabot.yml`](https://github.com/Attrivishal/server-health-check/blob/main/.github/dependabot.yml), and [`deploy-aws-oidc.yml`](https://github.com/Attrivishal/server-health-check/blob/main/.github/workflows/deploy-aws-oidc.yml)—strictly separating CI-verified checks from source-only AWS deployment.

## CI/CD Fundamentals: Triggers, Jobs, Runners, and Dependency Graphs

In **GitHub Actions**, workflows are triggered by repository events (`push`, `pull_request`, `schedule`, or manual `workflow_dispatch`). Each workflow splits work into parallel **jobs** running on fresh, ephemeral **Ubuntu runners** (`ubuntu-latest`), using `needs:` edges to ensure slow integration tests only run after fast unit and config checks pass.

## The 13-Job CI & DevSecOps Workflow (`.github/workflows/tests.yml`)

On every `push` and `pull_request`, `tests.yml` executes **12 active `[CI-VERIFIED]` jobs** (verified green on `main` commit `6dc11c5`, run `53267281225`) plus **1 gated job** (`terraform-plan`):

1. **Fast Static & Unit Gates:**
   - `unit-tests`: Compiles `src`, `test_support`, and `tests`, then discovers all 42 tests with `coverage report -m` (executing 41 unit/loopback tests and skipping 1 opt-in PostgreSQL test, which executes in `postgres-integration`).
   - `ruff-lint`: Runs pinned `ruff==0.17.8` against `pyproject.toml`.
   - `compose-config`: Validates `compose.yaml` and `--profile observability`.
   - `terraform-validation`, `tflint` (using `GITHUB_TOKEN` to avoid GitHub API rate limits), `trivy-terraform-scan` (SARIF artifact + fail on `HIGH,CRITICAL`), and `checkov-policy-scan`.
2. **Dependent Integration & Security Gates (`needs:`):**
   - `compose-smoke` & `scenario-smoke`: Build the container and verify `/health`, `/api/status`, `/metrics`, and the `ready → unhealthy → recovered → unhealthy` fault-injection lifecycle (`scripts/scenario_smoke.sh`).
   - `postgres-integration`: Spins up a real `postgres:16-alpine` **service container**, applies `migrations/001_init.sql`, and runs `tests/test_postgres_integration.py`.
   - `trivy-container-scan`: Builds the Docker image, uploads a SARIF report, and fails on unfixed-excluded `HIGH,CRITICAL` CVEs.
   - `helm-kind-smoke`: Runs `helm lint`, creates a `kind` cluster (`cluster_name: kind`), installs the Helm chart, and curls `/health`.
3. **Gated PR Plan (`terraform-plan`, `[NOT EXECUTED]`):** Runs on `pull_request` only when `AWS_PLAN_ROLE_ARN` and `TF_STATE_BUCKET` are configured, assuming the read-only `github-plan` OIDC role.

Alongside `tests.yml`, **[`codeql.yml`](https://github.com/Attrivishal/server-health-check/blob/main/.github/workflows/codeql.yml)** (`[CI-VERIFIED]`, run `53267281188`) runs CodeQL SAST across `python` and `actions`, and **[`.github/dependabot.yml`](https://github.com/Attrivishal/server-health-check/blob/main/.github/dependabot.yml)** opens weekly PRs for `github-actions`, `pip`, and `docker` updates.

## Keyless AWS Deployment Workflow (`deploy-aws-oidc.yml` — `[TERRAFORM SOURCE ONLY]` / `[NOT DEPLOYED]`)

[`deploy-aws-oidc.yml`](https://github.com/Attrivishal/server-health-check/blob/main/.github/workflows/deploy-aws-oidc.yml) is a manual `workflow_dispatch` pipeline gated by `confirm_deploy == 'DEPLOY'` and the protected `aws-deploy` GitHub environment:

```text
Manual Dispatch ("DEPLOY") -> Refuse :root ARN -> GitHub OIDC STS AssumeRole
  -> ECR Login -> Build sha-<12> Image -> Trivy Scan (fail HIGH/CRITICAL)
  -> Push Immutable Image -> Run One-Off ECS Migration Task (src.migrate)
  -> Render Task Def -> ECS Deploy + Wait for Stability (Circuit Breaker)
  -> Optional ALB /health Smoke Test
```

Because this workflow targets AWS resources that have not been provisioned, it has **never been executed against live AWS** (`[NOT DEPLOYED]`).

## Production Incident: When CI Catches Both Rate Limits and Cluster Naming Drift

During early `main` CI runs on this repository, two real CI failures occurred before reaching green run `53267281225`:
1. `tflint --init` made unauthenticated requests to `api.github.com` from a shared runner IP and failed with `HTTP 403 API rate limit exceeded`—resolved by passing `GITHUB_TOKEN: ${{ github.token }}`.
2. `helm-kind-smoke` failed on `kind load docker-image` because `helm/kind-action@v1` defaulted the cluster name to `chart-testing` instead of `kind`—resolved by setting `cluster_name: kind`.

Fixing both in `tests.yml` turned the entire 12-job pipeline green without touching application code.

---

## 1. Chapter Summary
The repository separates **`[CI-VERIFIED]` verification** ([`.github/workflows/tests.yml`](https://github.com/Attrivishal/server-health-check/blob/main/.github/workflows/tests.yml), [`codeql.yml`](https://github.com/Attrivishal/server-health-check/blob/main/.github/workflows/codeql.yml), [`.github/dependabot.yml`](https://github.com/Attrivishal/server-health-check/blob/main/.github/dependabot.yml)) from **`[TERRAFORM SOURCE ONLY]` / `[NOT DEPLOYED]` AWS delivery** ([`deploy-aws-oidc.yml`](https://github.com/Attrivishal/server-health-check/blob/main/.github/workflows/deploy-aws-oidc.yml)). Every commit on `main` runs unit tests, coverage, Ruff, PostgreSQL 16 integration, Docker Compose smoke/fault tests, Helm/`kind` Kubernetes tests, Trivy SARIF scans, TFLint, Checkov, and CodeQL, while manual OIDC deployment stops behind protected environment gates until AWS is bootstrapped.

## 2. Key Terms
- **Service Container:** Ephemeral database container (`postgres:16-alpine`) attached to a CI job for real integration tests.
- **`needs:` Dependency Graph:** Ensuring integration and image scans run only after fast unit/config checks pass.
- **Artifact Promotion (`sha-*`):** Building and scanning a single immutable commit-tagged image before deploying it.
- **Idempotent Pipeline:** Re-running CI or migration steps (`src.migrate`) safely produces the same state.

## 3. Architecture Decision
**Decision:** Gate slow Docker/`kind`/Postgres jobs behind fast static checks via `needs:`, enforce Trivy `HIGH,CRITICAL` failure before pushing ECR images, and run `src.migrate` before updating the ECS service.
**Why:** Gives developers rapid feedback on syntax/unit errors while preventing vulnerable images or broken schemas from reaching production.

## 4. Failure Model
- **Trivy finds `HIGH`/`CRITICAL` CVE:** `deploy-aws-oidc.yml` fails *before* `docker push`, keeping vulnerable images out of ECR (`[TERRAFORM SOURCE ONLY]`).
- **One-off migration fails (`exitCode != 0`):** Workflow aborts before modifying the running ECS service.
- **New ECS task fails health checks:** ECS `deployment_circuit_breaker` automatically rolls back (`[TERRAFORM SOURCE ONLY]`).

## 5. Production Exercise
Inspect the job dependency graph in [`.github/workflows/tests.yml`](https://github.com/Attrivishal/server-health-check/blob/main/.github/workflows/tests.yml) and verify the latest `main` runs with the GitHub CLI (if authenticated) or locally run the exact `unit-tests` and `ruff-lint` commands:

```bash
python3 -m compileall -q src test_support tests && python3 -m unittest discover -s tests -v && ruff check --no-cache --config pyproject.toml src tests
```

## 6. Interview Explanation
> *"Our CI/CD pipeline runs 12 active jobs on every push—splitting fast unit/coverage, Ruff, Compose, and Terraform static checks (`fmt`, `validate`, `TFLint`, `Trivy`, `Checkov`) from dependent Docker Compose fault-injection tests, real PostgreSQL 16 service-container tests, and Helm/`kind` Kubernetes smoke tests, plus CodeQL SAST and Dependabot. For AWS, our source-only `deploy-aws-oidc.yml` workflow uses keyless GitHub OIDC, blocks `:root` ARNs, scans images with Trivy before pushing immutable `sha-*` tags to ECR, runs `src.migrate` as a one-off ECS task, and deploys with circuit-breaker rollback."*

## 7. Review Questions
1. Why does `deploy-aws-oidc.yml` run Trivy *before* `docker push`?
2. Why does `tests.yml` use a `postgres:16-alpine` service container in `postgres-integration` instead of mocking `psycopg`?
3. What is the difference between what is `[CI-VERIFIED]` in `tests.yml` and what is `[NOT DEPLOYED]` in `deploy-aws-oidc.yml`?

## 8. Next Chapter Link
Next: **Chapter 29: DevSecOps and Supply-Chain Security** (`29-devsecops.md`), where we examine CI/CD threat vectors, fork PR risks, workflow injection, secret masking, and artifact integrity.

## 9. Sources and Evidence
- **CI & DevSecOps workflow:** [`.github/workflows/tests.yml`](https://github.com/Attrivishal/server-health-check/blob/main/.github/workflows/tests.yml) (run `53267281225`, 12 active jobs passed; `terraform-plan` skipped without OIDC vars) `[CI-VERIFIED]`
- **CodeQL SAST & Dependabot:** [`.github/workflows/codeql.yml`](https://github.com/Attrivishal/server-health-check/blob/main/.github/workflows/codeql.yml) (run `53267281188`), [`.github/dependabot.yml`](https://github.com/Attrivishal/server-health-check/blob/main/.github/dependabot.yml) `[CI-VERIFIED]`
- **OIDC ECS deploy workflow:** [`.github/workflows/deploy-aws-oidc.yml`](https://github.com/Attrivishal/server-health-check/blob/main/.github/workflows/deploy-aws-oidc.yml) `[TERRAFORM SOURCE ONLY]` / `[NOT DEPLOYED]`
- **Not verified:** Live execution of `deploy-aws-oidc.yml` and `terraform-plan` against bootstrapped AWS accounts (`[NOT DEPLOYED]`).
