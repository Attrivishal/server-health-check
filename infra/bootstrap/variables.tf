variable "aws_region" {
  type        = string
  default     = "us-east-1"
  description = "AWS region for bootstrap resources."
}

variable "project_name" {
  type        = string
  default     = "shc-portfolio"
  description = "Project prefix for IAM roles."
}

variable "state_bucket_name" {
  type        = string
  description = "Globally unique S3 bucket name for Terraform remote state."
}

variable "github_repo" {
  type        = string
  default     = "Attrivishal/server-health-check"
  description = "GitHub repository in owner/name format."
}

variable "github_environment" {
  type        = string
  default     = "aws-deploy"
  description = "GitHub Actions environment name required for deployment role."
}
