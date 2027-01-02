# Chapter 26: AWS Identity and GitHub OIDC

> **Status Notice:** Every AWS IAM role, OIDC provider, and deployment workflow described in this chapter is **`[TERRAFORM SOURCE ONLY]`** and **`[NOT DEPLOYED]`**. None of these roles or OIDC trusts exist in a live AWS account.

To deploy containers or run `terraform plan` from GitHub Actions, CI needs permission to talk to AWS. Historically, teams created static **IAM users** and pasted long-lived `AWS_ACCESS_KEY_ID` and `AWS_SECRET_ACCESS_KEY` strings into GitHub Secrets. Those static keys never expire on their own: if leaked in a log or third-party action, an attacker holds permanent access. **IAM Roles** paired with **GitHub OIDC (OpenID Connect)** eliminate long-lived keys completely. This chapter explains cloud identity from first principles and walks through [`infra/bootstrap/main.tf`](https://github.com/Attrivishal/server-health-check/blob/main/infra/bootstrap/main.tf), [`infra/aws/iam.tf`](https://github.com/Attrivishal/server-health-check/blob/main/infra/aws/iam.tf), and [`.github/workflows/deploy-aws-oidc.yml`](https://github.com/Attrivishal/server-health-check/blob/main/.github/workflows/deploy-aws-oidc.yml).

## Cloud Identity: IAM Users, Roles, Trust Policies, and Permissions

In AWS **IAM (Identity and Access Management)**, an **IAM user** is a permanent identity with long-lived credentials, whereas an **IAM role** is a temporary identity that trusted workloads **assume** to receive short-lived **session credentials** (`AccessKeyId`, `SecretAccessKey`, and `SessionToken`) that expire automatically.

Every IAM role has two separate policies:
- **Trust policy (`assume_role_policy`):** Answers *"Who is allowed to assume this role?"* (Authentication).
- **Permissions policy:** Answers *"Once assumed, what AWS APIs can this role call?"* (Authorization).

For example, inside [`infra/aws/iam.tf`](https://github.com/Attrivishal/server-health-check/blob/main/infra/aws/iam.tf) (`[TERRAFORM SOURCE ONLY]`), `task_execution` trusts `ecs-tasks.amazonaws.com` and is granted `AmazonECSTaskExecutionRolePolicy` plus `secretsmanager:GetSecretValue` scoped strictly to `aws_secretsmanager_secret.app.arn` and `aws_db_instance.main.master_user_secret[0].secret_arn`.

## How GitHub Actions OIDC Works (Keyless Workload Identity)

With **OIDC**, GitHub Actions proves its **workload identity** cryptographically without stored AWS keys:
1. A workflow declares `permissions: id-token: write`.
2. GitHub signs a short-lived **OIDC JWT token** containing claims about *which repository*, *which branch/ref*, and *which GitHub environment* triggered the job (`sub` claim) and *who* the token is for (`aud: sts.amazonaws.com`).
3. `aws-actions/configure-aws-credentials` sends that token to AWS STS (`AssumeRoleWithWebIdentity`).
4. AWS verifies the signature against `aws_iam_openid_connect_provider.github` (`https://token.actions.githubusercontent.com`), checks the role's **trust-policy conditions**, and issues temporary credentials for that single job.

## `github-plan` vs. `github-deploy`: Separating Read-Only Plan From Deployment

[`infra/bootstrap/main.tf`](https://github.com/Attrivishal/server-health-check/blob/main/infra/bootstrap/main.tf#L67-L194) (`[TERRAFORM SOURCE ONLY]`) creates two distinct OIDC roles so pull requests cannot mutate production:

| Role | Trust Policy `sub` Condition | Permissions Policy | Used By |
|---|---|---|---|
| **`github-plan`** | `StringLike`: `repo:Attrivishal/server-health-check:*` | AWS `ReadOnlyAccess` | PR `terraform-plan` job (`tests.yml`). |
| **`github-deploy`** | `StringEquals`: `repo:Attrivishal/server-health-check:environment:aws-deploy` | ECR push, ECS deploy/run-task, `iam:PassRole` (`ecs-tasks.amazonaws.com`), S3 state + KMS | Manual `deploy-aws-oidc.yml` (`environment: aws-deploy`). |

Because `github-deploy` requires `:environment:aws-deploy`, even a compromised pull request on a feature branch **cannot** assume the deploy role—only jobs authorized to enter the protected `aws-deploy` GitHub environment can.

## Refusing `:root` ARNs and Verification Gaps

In [`.github/workflows/deploy-aws-oidc.yml`](https://github.com/Attrivishal/server-health-check/blob/main/.github/workflows/deploy-aws-oidc.yml#L62-L65), the workflow explicitly checks `AWS_DEPLOY_ROLE_ARN` and exits `1` if it ends in `:root`—enforcing the repository rule never to deploy with the AWS account root identity (`arn:aws:iam::434927108661:root`).

**Verification status:** Both `infra/bootstrap/` and `deploy-aws-oidc.yml` pass static Terraform/Trivy/CodeQL checks (`[CI-VERIFIED]`), but **neither OIDC role assumption nor live ECS deployment has been executed against AWS** (`[NOT DEPLOYED]`, `[REQUIRES VERIFICATION]`).

## Production Scenario (Source-Only): Blocked Pull-Request Role Assumption

Suppose a contributor opens a pull request modifying `infra/aws/` and tries to run `deploy-aws-oidc.yml` or assume `github-deploy` from a PR workflow (`[TERRAFORM SOURCE ONLY]`). Because the PR's OIDC `sub` claim is `repo:Attrivishal/server-health-check:pull_request`—not `:environment:aws-deploy`—AWS STS rejects `AssumeRoleWithWebIdentity` with `AccessDenied`. Meanwhile, `terraform-plan` can only assume the read-only `github-plan` role, keeping live infrastructure safe from untrusted PR code.

---

## 1. Chapter Summary
[`infra/bootstrap/main.tf`](https://github.com/Attrivishal/server-health-check/blob/main/infra/bootstrap/main.tf) and [`.github/workflows/deploy-aws-oidc.yml`](https://github.com/Attrivishal/server-health-check/blob/main/.github/workflows/deploy-aws-oidc.yml) (`[TERRAFORM SOURCE ONLY]` / `[NOT DEPLOYED]`) replace static AWS access keys with **GitHub Actions OIDC** temporary session credentials. Separating read-only `github-plan` (any repo ref) from `github-deploy` (strictly locked to `environment:aws-deploy`), scoping `iam:PassRole` to `ecs-tasks.amazonaws.com`, and rejecting `:root` ARNs enforce least privilege across CI/CD.

## 2. Key Terms
- **IAM Role:** A temporary assumable identity with a trust policy (*who*) and permissions policy (*what*).
- **GitHub OIDC:** Protocol exchanging signed GitHub JWT tokens for short-lived AWS STS credentials.
- **Trust Policy Condition (`sub` / `aud`):** Rules restricting role assumption to a specific GitHub repository and environment.
- **`iam:PassRole`:** Permission allowing ECS deployment to attach execution/task roles, scoped to `ecs-tasks.amazonaws.com`.

## 3. Architecture Decision
**Decision:** Use keyless GitHub OIDC with separate `github-plan` (read-only) and `github-deploy` (environment-locked) roles instead of storing static IAM user keys in GitHub Secrets.
**Why:** Eliminates permanent credential theft risk and prevents unapproved pull requests from mutating AWS resources.

## 4. Failure Model (`[TERRAFORM SOURCE ONLY]`)
- **Wrong repo/environment in OIDC `sub`:** AWS STS denies `AssumeRoleWithWebIdentity`.
- **Root ARN supplied to `deploy-aws-oidc.yml`:** Workflow aborts before contacting AWS.
- **Missing GitHub `aws-deploy` variables:** Workflow skips or fails fast in validation.

## 5. Production Exercise
Inspect [`infra/bootstrap/main.tf`](https://github.com/Attrivishal/server-health-check/blob/main/infra/bootstrap/main.tf) (`L67–L194`) and run static Terraform + Trivy validation on the bootstrap stack:

```bash
terraform -chdir=infra/bootstrap fmt -check -recursive && terraform -chdir=infra/bootstrap init -backend=false && terraform -chdir=infra/bootstrap validate && trivy config --severity HIGH,CRITICAL infra/bootstrap
```

Compare the `StringLike` trust condition on `github_plan` with the `StringEquals` `:environment:` condition on `github_deploy`.

## 6. Interview Explanation
> *"Instead of storing long-lived AWS access keys in GitHub Secrets, our source-only bootstrap Terraform creates a GitHub OIDC provider and two separate roles: `github-plan` with `ReadOnlyAccess` for PRs, and `github-deploy` locked strictly via `StringEquals` to `environment:aws-deploy` with scoped ECR, ECS, S3/KMS state, and `iam:PassRole` permissions. The workflow also refuses `:root` ARNs."*

## 7. Review Questions
1. What is the difference between an IAM role's *trust policy* and its *permissions policy*?
2. Why does `github-deploy` require `environment:aws-deploy` in its OIDC `sub` condition while `github-plan` uses `StringLike`?
3. Why does `deploy-aws-oidc.yml` check `if echo "$AWS_DEPLOY_ROLE_ARN" | grep -q ':root$'`?

## 8. Next Chapter Link
Next: **Chapter 27: Terraform and State Bootstrap** (`27-terraform-and-state-bootstrap.md`), where we examine declarative IaC, KMS-encrypted S3 state, native `use_lockfile = true` locking, and static validation (`fmt`, `validate`, TFLint, Trivy, Checkov).

## 9. Sources and Evidence
- **OIDC provider, `github-plan`, `github-deploy`, KMS S3 state:** [`infra/bootstrap/main.tf`](https://github.com/Attrivishal/server-health-check/blob/main/infra/bootstrap/main.tf) `[TERRAFORM SOURCE ONLY]` / `[NOT DEPLOYED]`
- **ECS task & execution IAM roles:** [`infra/aws/iam.tf`](https://github.com/Attrivishal/server-health-check/blob/main/infra/aws/iam.tf) `[TERRAFORM SOURCE ONLY]` / `[NOT DEPLOYED]`
- **OIDC deployment & plan workflows:** [`.github/workflows/deploy-aws-oidc.yml`](https://github.com/Attrivishal/server-health-check/blob/main/.github/workflows/deploy-aws-oidc.yml), [`.github/workflows/tests.yml`](https://github.com/Attrivishal/server-health-check/blob/main/.github/workflows/tests.yml) (`terraform-plan`) `[TERRAFORM SOURCE ONLY]` / `[NOT EXECUTED]`
- **Account admin handoff & root restriction:** [`docs/aws-account-admin-handoff.md`](https://github.com/Attrivishal/server-health-check/blob/main/docs/aws-account-admin-handoff.md) `[DOCUMENTED]`
- **Not verified:** Live AWS STS `AssumeRoleWithWebIdentity` exchange and live `deploy-aws-oidc.yml` execution (`[NOT DEPLOYED]`).
