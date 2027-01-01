output "alb_dns_name" {
  value       = aws_lb.main.dns_name
  description = "DNS name of the Application Load Balancer."
}

output "ecr_repository_url" {
  value       = aws_ecr_repository.app.repository_url
  description = "ECR repository URL for monitor images."
}

output "ecs_cluster_name" {
  value       = aws_ecs_cluster.main.name
  description = "ECS cluster name."
}

output "ecs_service_name" {
  value       = aws_ecs_service.app.name
  description = "ECS service name."
}

output "migration_task_definition_arn" {
  value       = aws_ecs_task_definition.migrate.arn
  description = "One-off ECS task definition ARN for PostgreSQL schema migrations."
}

output "database_endpoint" {
  value       = aws_db_instance.main.address
  description = "RDS PostgreSQL endpoint address."
}

output "sns_alerts_topic_arn" {
  value       = var.enable_sns_alerts ? aws_sns_topic.alerts[0].arn : null
  description = "Optional SNS topic ARN when enable_sns_alerts is true."
}
