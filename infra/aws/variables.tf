variable "aws_region" {
  type        = string
  default     = "us-east-1"
  description = "AWS region for deployment."
}

variable "project_name" {
  type        = string
  default     = "shc-portfolio"
  description = "Project name prefix for AWS resources."
}

variable "environment" {
  type        = string
  default     = "dev"
  description = "Deployment environment name."
}

variable "container_image" {
  type        = string
  description = "ECR image URI including immutable tag."
}

variable "public_alb" {
  type        = bool
  default     = false
  description = "Expose ALB publicly when true; keep internal to VPC when false."
}

variable "enable_nat_gateway" {
  type        = bool
  default     = false
  description = "Provision a single NAT gateway for outbound external HTTP/TCP probes."
}

variable "acm_certificate_arn" {
  type        = string
  default     = ""
  description = "Required for HTTPS/public endpoint; no public DNS is created."
}

variable "db_instance_class" {
  type        = string
  default     = "db.t3.micro"
  description = "RDS PostgreSQL instance class."
}

variable "multi_az" {
  type        = bool
  default     = false
  description = "Enable Multi-AZ standby for RDS PostgreSQL."
}

variable "skip_final_snapshot" {
  type        = bool
  default     = true
  description = "Skip final RDS snapshot on destroy (set false for production)."
}

variable "deletion_protection" {
  type        = bool
  default     = false
  description = "Protect RDS instance from accidental deletion (set true for production)."
}

variable "container_cpu" {
  type        = number
  default     = 256
  description = "Fargate task CPU units."
}

variable "container_memory" {
  type        = number
  default     = 512
  description = "Fargate task memory in MiB."
}

variable "services_json" {
  type        = string
  default     = ""
  description = "Optional JSON string overriding /app/config/services.json via SERVICES_JSON."
}

variable "thresholds_json" {
  type        = string
  default     = ""
  description = "Optional JSON string overriding /app/config/thresholds.json via THRESHOLDS_JSON."
}

variable "enable_sns_alerts" {
  type        = bool
  default     = false
  description = "Create an optional SNS topic for CloudWatch alarm notifications."
}

variable "alert_email" {
  type        = string
  default     = ""
  description = "Optional email address for SNS alarm and AWS Budgets notifications."
}

variable "enable_cloudwatch_alarms" {
  type        = bool
  default     = false
  description = "Create optional CloudWatch alarms for ECS CPU/memory, ALB unhealthy targets, and RDS free storage."
}

variable "enable_budget_alert" {
  type        = bool
  default     = false
  description = "Create an optional AWS Budgets monthly cost alert."
}

variable "monthly_budget_limit_usd" {
  type        = string
  default     = "25"
  description = "Low default monthly budget threshold (USD) when enable_budget_alert is true."
}
