output "shop_url" {
  value = "https://${local.shop_host}"
}

output "ams_url" {
  value = "https://${local.ams_host}"
}

output "cluster" {
  value = aws_ecs_cluster.main.name
}

# For "aws ecs run-task", see Jenkinsfile.deploy
output "database_setup" {
  value = {
    task_definition = module.database_setup.task_definition_arn
    network = jsonencode({
      awsvpcConfiguration = {
        subnets        = [for subnet in aws_subnet.private : subnet.id]
        securityGroups = [aws_security_group.containers.id]
      }
    })
  }
}
