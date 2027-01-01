data "aws_availability_zones" "available" {
  state = "available"
}

locals {
  azs  = slice(data.aws_availability_zones.available.names, 0, 2)
  name = "${var.project_name}-${var.environment}"
}

check "tls_required" {
  assert {
    condition     = var.acm_certificate_arn != ""
    error_message = "acm_certificate_arn is required; configure public/private DNS separately."
  }
}
