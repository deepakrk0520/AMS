# RabbitMQ, for the events of the shop. Without it, events wait in the database, and refunds come later.

resource "aws_mq_broker" "main" {
  broker_name                = local.name
  engine_type                = "RabbitMQ"
  engine_version             = "3.13" # the same as in docker-compose.yml. Version 4 needs mq.m7g, at three times the price.
  host_instance_type         = "mq.t3.micro"
  deployment_mode            = "SINGLE_INSTANCE"
  auto_minor_version_upgrade = true
  publicly_accessible        = false
  subnet_ids                 = [aws_subnet.data[local.zones[0]].id]
  security_groups            = [aws_security_group.data.id]

  user {
    username = "shopsphere"
    # Unlike the others, this resource has no write-only password. So this one is part of Terraform's state.
    password = random_password.rabbitmq.result
  }
}

resource "random_password" "rabbitmq" {
  length  = 32
  special = false
  keepers = { version = var.secrets_version }
}
