locals {
  db_environment = [
    { name = "DB_HOST", value = aws_db_instance.main.address },
    { name = "DB_PORT", value = "5432" },
    { name = "DB_NAME", value = aws_db_instance.main.db_name },
    { name = "DB_USER", value = aws_db_instance.main.username },
    { name = "DB_SSLMODE", value = "require" },
  ]
  db_secrets = [
    {
      name      = "DB_PASSWORD"
      valueFrom = "${aws_db_instance.main.master_user_secret[0].secret_arn}:password::"
    },
  ]
}

resource "aws_cloudwatch_log_group" "app" {
  name              = "/ecs/${local.name}"
  retention_in_days = 30
}

resource "aws_ecs_cluster" "main" {
  name = local.name
}

resource "aws_ecs_task_definition" "migrate" {
  family                   = "${local.name}-migrate"
  requires_compatibilities = ["FARGATE"]
  network_mode             = "awsvpc"
  cpu                      = var.container_cpu
  memory                   = var.container_memory
  execution_role_arn       = aws_iam_role.task_execution.arn
  task_role_arn            = aws_iam_role.task.arn

  container_definitions = jsonencode([{
    name                   = "migrate"
    image                  = var.container_image
    essential              = true
    readonlyRootFilesystem = true
    command                = ["python", "-m", "src.migrate"]
    linuxParameters = {
      capabilities = {
        drop = ["ALL"]
      }
    }
    environment = local.db_environment
    secrets     = local.db_secrets
    logConfiguration = {
      logDriver = "awslogs"
      options = {
        awslogs-group         = aws_cloudwatch_log_group.app.name
        awslogs-region        = var.aws_region
        awslogs-stream-prefix = "migrate"
      }
    }
  }])
}

resource "aws_ecs_task_definition" "app" {
  family                   = local.name
  requires_compatibilities = ["FARGATE"]
  network_mode             = "awsvpc"
  cpu                      = var.container_cpu
  memory                   = var.container_memory
  execution_role_arn       = aws_iam_role.task_execution.arn
  task_role_arn            = aws_iam_role.task.arn

  volume {
    name = "tmp"
  }

  container_definitions = jsonencode([{
    name                   = "monitor"
    image                  = var.container_image
    essential              = true
    readonlyRootFilesystem = true
    linuxParameters = {
      capabilities = {
        drop = ["ALL"]
      }
    }
    mountPoints = [{
      sourceVolume  = "tmp"
      containerPath = "/tmp"
      readOnly      = false
    }]
    portMappings = [
      { containerPort = 8088, protocol = "tcp" },
      { containerPort = 9090, protocol = "tcp" }
    ]
    healthCheck = {
      command     = ["CMD-SHELL", "python -c \"from pathlib import Path; import os,time,sys; p=Path(os.getenv('HEARTBEAT_FILE','/tmp/monitor-heartbeat')); sys.exit(0 if p.exists() and time.time()-p.stat().st_mtime < 30 else 1)\""]
      interval    = 15
      timeout     = 5
      retries     = 3
      startPeriod = 15
    }
    environment = concat(
      local.db_environment,
      [
        { name = "LOG_FILE", value = "/tmp/monitor.jsonl" },
        { name = "HEARTBEAT_FILE", value = "/tmp/monitor-heartbeat" },
        { name = "STATUS_AUTH_USER", value = "operator" },
      ],
      var.services_json != "" ? [{ name = "SERVICES_JSON", value = var.services_json }] : [],
      var.thresholds_json != "" ? [{ name = "THRESHOLDS_JSON", value = var.thresholds_json }] : [],
    )
    secrets = concat(
      local.db_secrets,
      [{
        name      = "STATUS_AUTH_PASSWORD"
        valueFrom = "${aws_secretsmanager_secret.app.arn}:STATUS_AUTH_PASSWORD::"
      }],
    )
    logConfiguration = {
      logDriver = "awslogs"
      options = {
        awslogs-group         = aws_cloudwatch_log_group.app.name
        awslogs-region        = var.aws_region
        awslogs-stream-prefix = "monitor"
      }
    }
  }])
}

resource "aws_ecs_service" "app" {
  name            = local.name
  cluster         = aws_ecs_cluster.main.id
  task_definition = aws_ecs_task_definition.app.arn
  desired_count   = 1
  launch_type     = "FARGATE"

  deployment_circuit_breaker {
    enable   = true
    rollback = true
  }

  network_configuration {
    subnets          = aws_subnet.private[*].id
    security_groups  = [aws_security_group.ecs.id]
    assign_public_ip = false
  }

  load_balancer {
    target_group_arn = aws_lb_target_group.app.arn
    container_name   = "monitor"
    container_port   = 8088
  }

  depends_on = [aws_lb_listener.https]
}
