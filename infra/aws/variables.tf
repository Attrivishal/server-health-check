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
