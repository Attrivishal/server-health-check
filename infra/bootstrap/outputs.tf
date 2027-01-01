output "state_bucket_name" {
  value       = aws_s3_bucket.tfstate.bucket
  description = "Encrypted S3 bucket for Terraform remote state."
}

output "plan_role_arn" {
  value       = aws_iam_role.github_plan.arn
  description = "Read-only GitHub OIDC role ARN for terraform plan."
}

output "deploy_role_arn" {
  value       = aws_iam_role.github_deploy.arn
  description = "GitHub OIDC deployment role ARN scoped to the aws-deploy environment."
}
