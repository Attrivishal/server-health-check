# Deployment & Rollback Guide (AWS ECS Fargate + RDS PostgreSQL)

## 1. Account Bootstrap (`infra/bootstrap`)
Bootstrap creates the encrypted S3 state bucket (versioned, public access blocked, TLS-only policy) and two GitHub OIDC IAM roles (no long-lived AWS keys):
- `shc-portfolio-github-plan`: read-only role for pull-request `terraform plan`.
- `shc-portfolio-github-deploy`: deployment role scoped strictly to the `aws-deploy` GitHub environment.

```bash
terraform -chdir=infra/bootstrap init
terraform -chdir=infra/bootstrap apply -var="state_bucket_name=<unique-bucket-name>"
```

## 2. Application Stack (`infra/aws`)
Copy `infra/aws/backend.hcl.example` to `backend.hcl` and `infra/aws/environments/dev.tfvars.example` to `dev.tfvars` (both gitignored):

```bash
terraform -chdir=infra/aws init -backend-config=backend.hcl
terraform -chdir=infra/aws plan -var-file=dev.tfvars
terraform -chdir=infra/aws apply -var-file=dev.tfvars
```

## 3. CI/CD Deployment (`.github/workflows/deploy-aws-oidc.yml`)
1. Builds the Docker image tagged `sha-<12-char-commit>` and scans it with Trivy (`HIGH,CRITICAL` fail gate).
2. Pushes the immutable tag to ECR.
3. Runs the one-off `migrate` ECS task (`python -m src.migrate`) and fails fast if exit code != 0.
4. Updates the ECS service task definition and waits for stability. The ECS deployment circuit breaker automatically rolls back if health checks fail.

## 4. Rollback & Destroy
- **Automatic rollback:** ECS `deployment_circuit_breaker` reverts to the previous stable task definition on failed health checks.
- **Manual rollback:** Re-run `deploy-aws-oidc.yml` with the previous immutable `sha-*` tag.
- **Full teardown (ephemeral demo cleanup):**
```bash
terraform -chdir=infra/aws destroy -var-file=dev.tfvars
```
