output "task_definition_arn" {
  value = aws_ecs_task_definition.main.arn
}

output "log_group" {
  value = aws_cloudwatch_log_group.main.name
}

output "instances" {
  value = var.instances
}
