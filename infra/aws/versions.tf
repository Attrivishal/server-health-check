terraform {
  required_version = ">= 1.6.0"

  # Active partial S3 backend configuration (values supplied via backend.hcl).
  # For local/CI validation without AWS credentials or remote state:
  #   terraform -chdir=infra/aws init -backend=false
  backend "s3" {}

  required_providers {
    aws = {
      source  = "hashicorp/aws"
      version = "~> 5.0"
    }
    random = {
      source  = "hashicorp/random"
      version = "~> 3.6"
    }
  }
}

provider "aws" {
  region = var.aws_region
  default_tags {
    tags = {
      Project = var.project_name
      Managed = "terraform"
      Env     = var.environment
    }
  }
}
