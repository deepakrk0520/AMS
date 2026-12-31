# One program on ECS Fargate: its rights, its logs, its description, and the service that keeps it running.

locals {
  log_group = "/${var.project}/${var.name}"
  # "arn:...:secret:name:KEY::" becomes "arn:...:secret:name"
  secret_arns = distinct([for reference in values(var.secrets) : join(":", slice(split(":", reference), 0, 7))])
  assume_role = jsonencode({
    Version   = "2012-10-17"
    Statement = [{ Effect = "Allow", Action = "sts:AssumeRole", Principal = { Service = "ecs-tasks.amazonaws.com" } }]
  })
  boundary = "arn:aws:iam::aws:policy/PowerUserAccess"
}

resource "aws_cloudwatch_log_group" "main" {
  name              = local.log_group
  retention_in_days = 30
}

# --- For ECS: load the image, write logs, read the secrets of this program and no others

resource "aws_iam_role" "execution" {
  name                 = "${var.project}-${var.name}-execution"
  path                 = "/${var.project}/"
  assume_role_policy   = local.assume_role
  permissions_boundary = local.boundary
}

resource "aws_iam_role_policy_attachment" "execution" {
  role       = aws_iam_role.execution.name
  policy_arn = "arn:aws:iam::aws:policy/service-role/AmazonECSTaskExecutionRolePolicy"
}

resource "aws_iam_role_policy" "secrets" {
  count = length(var.secrets) > 0 ? 1 : 0
  name  = "own-secrets"
  role  = aws_iam_role.execution.id
  policy = jsonencode({
    Version   = "2012-10-17"
    Statement = [{ Effect = "Allow", Action = "secretsmanager:GetSecretValue", Resource = local.secret_arns }]
  })
}

# --- For the program itself: usually nothing at all

resource "aws_iam_role" "task" {
  name                 = "${var.project}-${var.name}-task"
  path                 = "/${var.project}/"
  assume_role_policy   = local.assume_role
  permissions_boundary = local.boundary
}

resource "aws_iam_role_policy" "task" {
  count  = length(var.permissions) > 0 ? 1 : 0
  name   = "permissions"
  role   = aws_iam_role.task.id
  policy = jsonencode({ Version = "2012-10-17", Statement = var.permissions })
}

# --- The program

resource "aws_ecs_task_definition" "main" {
  family                   = "${var.project}-${var.name}"
  requires_compatibilities = ["FARGATE"]
  network_mode             = "awsvpc"
  cpu                      = var.cpu
  memory                   = var.memory
  execution_role_arn       = aws_iam_role.execution.arn
  task_role_arn            = aws_iam_role.task.arn

  runtime_platform {
    operating_system_family = "LINUX"
    cpu_architecture        = "ARM64" # about 44 % cheaper than X86 in Mumbai
  }

  container_definitions = jsonencode([{
    name         = var.name
    image        = var.image
    command      = var.command
    essential    = true
    portMappings = var.port == null ? [] : [{ containerPort = var.port, hostPort = var.port, protocol = "tcp" }]
    environment  = [for name, value in var.environment : { name = name, value = value }]
    secrets      = [for name, reference in var.secrets : { name = name, valueFrom = reference }]
    healthCheck  = var.health == null ? null : { command = var.health, interval = 15, timeout = 5, retries = 5, startPeriod = 90 }
    logConfiguration = {
      logDriver = "awslogs"
      options = {
        awslogs-group         = aws_cloudwatch_log_group.main.name
        awslogs-region        = var.region
        awslogs-stream-prefix = var.name
      }
    }
  }])
}

resource "aws_service_discovery_service" "main" {
  count = !var.run_once && var.port != null ? 1 : 0
  name  = var.name
  dns_config {
    namespace_id = var.namespace_id
    dns_records {
      type = "A"
      ttl  = 10
    }
  }
}

resource "aws_ecs_service" "main" {
  count           = var.run_once ? 0 : 1
  name            = var.name
  cluster         = var.cluster_id
  task_definition = aws_ecs_task_definition.main.arn
  desired_count   = var.instances
  launch_type     = "FARGATE"

  # Usually the new container starts first, and the old one ends when the new one is healthy.
  deployment_minimum_healthy_percent = var.replace_first ? 0 : 100
  deployment_maximum_percent         = var.replace_first ? 100 : 200
  # If the new version does not get healthy, ECS goes back to the old one by itself.
  deployment_circuit_breaker {
    enable   = true
    rollback = true
  }

  network_configuration {
    subnets         = var.subnet_ids
    security_groups = var.security_groups
  }

  dynamic "load_balancer" {
    for_each = var.target_group_arn == null ? [] : [var.target_group_arn]
    content {
      target_group_arn = load_balancer.value
      container_name   = var.name
      container_port   = var.port
    }
  }

  dynamic "service_registries" {
    for_each = aws_service_discovery_service.main
    content {
      registry_arn = service_registries.value.arn
    }
  }
}
