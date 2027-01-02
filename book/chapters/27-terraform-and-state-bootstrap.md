# Chapter 27: Terraform and State Bootstrap

> **Status Notice:** Both [`infra/bootstrap/`](https://github.com/Attrivishal/server-health-check/tree/main/infra/bootstrap) and [`infra/aws/`](https://github.com/Attrivishal/server-health-check/tree/main/infra/aws) are **`[TERRAFORM SOURCE ONLY]`** and **`[NOT DEPLOYED]`**. Static checks pass in CI, but no S3 state bucket, KMS key, or AWS resource has been created.

Clicking through the AWS Console to create VPCs, load balancers, and databases works once, but cannot be repeated reliably across environments or reviewed in pull requests. Worse, manual changes drift away from documentation. **Terraform** solves this using **Infrastructure as Code (IaC)**. This chapter explains Terraform from first principles and examines how this repository separates its one-time **bootstrap layer** (`infra/bootstrap/`) from its **application layer** (`infra/aws/`).

## Declarative Infrastructure, Providers, Resources, and State

Instead of writing step-by-step scripts (*"create VPC, then wait, then..."*), Terraform is **declarative**: you describe the **desired state** using `.tf` files, and Terraform computes how to reach it:
- **Providers & Lock Files:** Plugins (such as `hashicorp/aws ~> 5.0` and `hashicorp/random ~> 3.6` in `versions.tf`) pinned to exact checksums in `.terraform.lock.hcl` so every engineer and CI runner uses identical provider binaries.
- **Resources, Variables, Outputs, Modules:** `resource` blocks declare infrastructure (`aws_vpc`, `aws_ecs_service`), `variable` blocks parameterize inputs (`variables.tf`), `output` blocks expose values (`outputs.tf`), and root/child directories act as reusable **modules**.
- **Refresh, Plan, Apply, Destroy:** `terraform plan` refreshes current state against real infrastructure (detecting **configuration drift** if someone edited AWS manually) and previews changes before `terraform apply` mutates anything or `terraform destroy` tears it down.

**Terraform state** (`terraform.tfstate`) is the JSON file mapping your `.tf` resource names to real AWS resource IDs. Keeping state in local files is unsafe for teams and CI: if two people run `apply` simultaneously, state corrupts, and local files are easily lost.

## Remote State, S3 Native Locking (`use_lockfile`), and Secrets in State

In [`infra/aws/versions.tf`](https://github.com/Attrivishal/server-health-check/blob/main/infra/aws/versions.tf#L6-L7) and [`infra/aws/backend.hcl.example`](https://github.com/Attrivishal/server-health-check/blob/main/infra/aws/backend.hcl.example) (`[TERRAFORM SOURCE ONLY]`), `infra/aws/` uses an active partial `backend "s3" {}` block with `encrypt = true` and **`use_lockfile = true`**.
- **Why no DynamoDB lock table?** Historically, Terraform S3 backends required a separate DynamoDB table for **state locking** (preventing concurrent `apply` runs). Modern Terraform (`>= 1.10`; verified locally at `v1.17.3`) supports **native S3 lockfiles**, eliminating the extra DynamoDB resource and cost.
- **Secrets in state:** Terraform state stores sensitive attributes in plain JSON—which is why state buckets must be encrypted and why `infra/aws/rds.tf` uses `manage_master_user_password = true` so the RDS master password is never stored in Terraform state (though `random_password.status` for `STATUS_AUTH_PASSWORD` still lives in state, making KMS encryption mandatory).

## Bootstrap Layer (`infra/bootstrap/`) vs. Application Layer (`infra/aws/`)

You cannot store `infra/aws/` state inside an S3 bucket that does not exist yet (a classic chicken-and-egg problem). Therefore, the repository separates two layers (`docs/deployment.md`):

1. **Bootstrap Layer ([`infra/bootstrap/`](https://github.com/Attrivishal/server-health-check/tree/main/infra/bootstrap), `[TERRAFORM SOURCE ONLY]`):** Uses local state once (run by a non-root human admin) to create:
   - `aws_kms_key.tfstate` (key rotation enabled) + `aws_s3_bucket.tfstate` (KMS-encrypted, `versioning` enabled for state recovery, `public_access_block` blocking all public ACLs/policies, and a bucket policy denying any non-TLS `aws:SecureTransport = false` request).
   - GitHub OIDC provider plus `github-plan` and `github-deploy` IAM roles with S3 + KMS state access.
2. **Application Layer ([`infra/aws/`](https://github.com/Attrivishal/server-health-check/tree/main/infra/aws), `[TERRAFORM SOURCE ONLY]`):** Initializes with `terraform init -backend-config=backend.hcl` pointing to the bootstrap bucket, isolating application resources (`VPC`, `ALB`, `ECS`, `RDS`) from IAM/state ownership.

Remember: passing `terraform fmt`, `validate`, `tflint`, `trivy`, and `checkov` in CI (`[CI-VERIFIED]`) proves syntax and static policy compliance—it does **not** prove the infrastructure is live (`[NOT DEPLOYED]`).

## Production Scenario (Source-Only): Concurrent `apply` Blocked by S3 Lockfile

Suppose a developer starts `terraform -chdir=infra/aws apply` locally while a colleague also tries to run `apply` against the same `backend.hcl` state key (`[TERRAFORM SOURCE ONLY]`). Terraform creates a `.tflock` object in the KMS-encrypted S3 state bucket (`use_lockfile = true`). The second `apply` detects the lock immediately and aborts with a lock error instead of overwriting `terraform.tfstate` and orphaning AWS resources.

---

## 1. Chapter Summary
**Terraform** manages infrastructure declaratively using pinned providers (`.terraform.lock.hcl`), state mapping, and `plan`/`apply`/`destroy` workflows. This repository splits one-time account setup (`infra/bootstrap/`: KMS-encrypted, versioned, public-access-blocked, TLS-only S3 state bucket + GitHub OIDC roles) from application infrastructure (`infra/aws/`: partial `backend "s3" {}` with `use_lockfile = true` instead of DynamoDB)—all `[TERRAFORM SOURCE ONLY]` and `[NOT DEPLOYED]`.

## 2. Key Terms
- **Declarative IaC:** Describing the desired end state rather than imperative creation scripts.
- **Configuration Drift:** Divergence between `.tf` files and real cloud resources caused by manual console edits.
- **Remote State & Locking (`use_lockfile = true`):** Storing `terraform.tfstate` in encrypted S3 with native lockfiles to prevent concurrent `apply` corruption.
- **Bootstrap Layer (`infra/bootstrap/`):** One-time stack creating the S3 state bucket and OIDC roles required by `infra/aws/`.

## 3. Architecture Decision
**Decision:** Separate `infra/bootstrap/` from `infra/aws/`, enforce KMS + versioning + public-access block + TLS-only S3 policies, and use native S3 `use_lockfile = true` instead of DynamoDB.
**Why:** Solves the state-bucket chicken-and-egg problem, isolates blast radius, and removes DynamoDB lock-table management.

## 4. Failure Model (`[TERRAFORM SOURCE ONLY]`)
- **Running `infra/aws` without `backend.hcl`:** `terraform init -input=false` fails fast on missing `bucket` config (use `-backend=false` for offline validation).
- **Non-TLS S3 request:** Denied by `aws_s3_bucket_policy.tfstate_tls`.
- **Accidental state deletion:** Recoverable via `aws_s3_bucket_versioning.tfstate`.

## 5. Production Exercise
Verify both Terraform stacks offline (`-backend=false`) and inspect `infra/aws/backend.hcl.example`:

```bash
terraform -chdir=infra/aws init -backend=false && terraform -chdir=infra/aws validate && terraform -chdir=infra/bootstrap init -backend=false && terraform -chdir=infra/bootstrap validate
```

Note why `backend "s3" {}` in `infra/aws/versions.tf` requires `-backend=false` when no live AWS S3 bucket exists yet.

## 6. Interview Explanation
> *"We split Terraform into two layers: `infra/bootstrap/` provisions a KMS-encrypted, versioned, public-blocked, TLS-only S3 state bucket and GitHub OIDC roles (`github-plan` and `github-deploy`), and `infra/aws/` uses that remote S3 backend with Terraform's native `use_lockfile = true` instead of DynamoDB. Together with RDS `manage_master_user_password = true`, this minimizes secrets in state and isolates blast radius."*

## 7. Review Questions
1. Why can't `infra/bootstrap/` store its own remote state inside the S3 bucket it creates on the very first `apply`?
2. Why is a DynamoDB table not required for state locking in `infra/aws/backend.hcl.example`?
3. What four protections does `infra/bootstrap/main.tf` apply to `aws_s3_bucket.tfstate`?

## 8. Next Chapter Link
Next: **Chapter 28: CI/CD Pipeline** (`28-cicd-pipeline.md`), where we trace all 13 jobs in `.github/workflows/tests.yml` and the keyless `deploy-aws-oidc.yml` workflow.

## 9. Sources and Evidence
- **Bootstrap & Application Terraform:** [`infra/bootstrap/`](https://github.com/Attrivishal/server-health-check/tree/main/infra/bootstrap), [`infra/aws/versions.tf`](https://github.com/Attrivishal/server-health-check/blob/main/infra/aws/versions.tf), [`infra/aws/backend.hcl.example`](https://github.com/Attrivishal/server-health-check/blob/main/infra/aws/backend.hcl.example), [`docs/deployment.md`](https://github.com/Attrivishal/server-health-check/blob/main/docs/deployment.md) `[TERRAFORM SOURCE ONLY]` / `[NOT DEPLOYED]`
- **Static CI checks:** [`.github/workflows/tests.yml`](https://github.com/Attrivishal/server-health-check/blob/main/.github/workflows/tests.yml) (`terraform-validation`, `tflint`, `trivy-terraform-scan`, `checkov-policy-scan`, run `53267281225`) `[CI-VERIFIED]`
- **Not verified:** Live `terraform apply` on `infra/bootstrap/` or `infra/aws/`, live S3 `use_lockfile` locking, and CI `terraform-plan` (skipped without OIDC vars) (`[NOT DEPLOYED]`).
