output "alb_dns_name" {
  value = aws_lb.main.dns_name
}

output "ecr_repository_url" {
  value = aws_ecr_repository.app.repository_url
}

output "ecs_cluster_name" {
  value = aws_ecs_cluster.main.name
}

output "ecs_service_name" {
  value = aws_ecs_service.app.name
}

output "database_endpoint" {
  value = aws_db_instance.main.address
}

output "sns_alerts_topic_arn" {
  value       = var.enable_sns_alerts ? aws_sns_topic.alerts[0].arn : null
  description = "Optional SNS topic ARN when enable_sns_alerts is true."
}
