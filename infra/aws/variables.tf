variable "aws_region" {
  type    = string
  default = "us-east-1"
}

variable "project_name" {
  type    = string
  default = "shc-portfolio"
}

variable "environment" {
  type    = string
  default = "dev"
}

variable "container_image" {
  type        = string
  description = "ECR image URI including tag."
}

variable "public_alb" {
  type    = bool
  default = false
}

variable "acm_certificate_arn" {
  type        = string
  default     = ""
  description = "Required for HTTPS/public endpoint; no public DNS is created."
}

variable "db_instance_class" {
  type    = string
  default = "db.t3.micro"
}

variable "container_cpu" {
  type    = number
  default = 256
}

variable "container_memory" {
  type    = number
  default = 512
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
