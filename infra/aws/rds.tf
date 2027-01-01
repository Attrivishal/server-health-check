resource "aws_db_subnet_group" "main" {
  name       = "${local.name}-db"
  subnet_ids = aws_subnet.private[*].id
}

resource "aws_db_parameter_group" "main" {
  name   = "${local.name}-pg16"
  family = "postgres16"

  parameter {
    name  = "rds.force_ssl"
    value = "1"
  }
}

resource "random_password" "status" {
  length  = 24
  special = false
}

resource "aws_secretsmanager_secret" "app" {
  name = "${local.name}/app"
}

resource "aws_db_instance" "main" {
  identifier                  = "${local.name}-postgres"
  allocated_storage           = 20
  max_allocated_storage       = 20
  engine                      = "postgres"
  engine_version              = "16"
  instance_class              = var.db_instance_class
  db_name                     = "healthcheck"
  username                    = "healthcheck"
  manage_master_user_password = true
  db_subnet_group_name        = aws_db_subnet_group.main.name
  parameter_group_name        = aws_db_parameter_group.main.name
  vpc_security_group_ids      = [aws_security_group.rds.id]
  publicly_accessible         = false
  multi_az                    = var.multi_az
  skip_final_snapshot         = var.skip_final_snapshot
  final_snapshot_identifier   = var.skip_final_snapshot ? null : "${local.name}-final-snapshot"
  backup_retention_period     = 7
  deletion_protection         = var.deletion_protection
  storage_encrypted           = true
}

resource "aws_secretsmanager_secret_version" "app" {
  secret_id = aws_secretsmanager_secret.app.id
  secret_string = jsonencode({
    STATUS_AUTH_PASSWORD = random_password.status.result
  })
}
