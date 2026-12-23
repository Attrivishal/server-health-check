# AWS account-admin handoff

AWS deployment is stopped: the only configured CLI profile (`default`) resolves
to account root (`arn:aws:iam::434927108661:root`) and no SSO profiles are
configured. Do not use root or the pipeline `AdministratorAccess` user for
ongoing deployment.

## Required account-admin actions

1. Create or designate AWS Identity Center SSO permission sets and assignments,
   or create a federated role, for this repository.
2. Configure an SSO profile locally:
   `aws configure sso --profile shc-deploy`
   and verify:
   `aws sts get-caller-identity --profile shc-deploy`.
3. Confirm the result is a role or assumed-role ARN, not `arn:aws:iam::<acct>:root`.
4. Prefer a bootstrap role for Terraform remote-state/ECR/IAM bootstrapping and
   a separate ongoing deployment role with narrower ECS/ECR/RDS/ALB/SM/Logs
   permissions.
5. Do not attach `AdministratorAccess` permanently. Build separate allowlists and
   add only required managed actions/resources.

## Remote encrypted Terraform state

Remote state is blocked until a non-root identity can call S3/DynamoDB/IAM
bootstrap APIs. Required account-admin bootstrap resources:

- encrypted S3 bucket with block-public-access, TLS-only policy, versioning,
  object lock/retention if policy requires;
- DynamoDB (or supported native S3 locking) lock table;
- bootstrap policy allowing only bucket/table/bootstrap resources;
- ongoing deploy role policy without state bucket administration.

No backend is claimed as provisioned.
