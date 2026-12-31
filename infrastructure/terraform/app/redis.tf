# Cache of the shop, and queue of the AMS worker (P14-T06). Valkey is the open continuation of Redis, and cheaper here.

resource "aws_elasticache_subnet_group" "main" {
  name       = local.name
  subnet_ids = [for subnet in aws_subnet.data : subnet.id]
}

resource "aws_elasticache_parameter_group" "main" {
  name   = local.name
  family = "valkey8"
  # If the memory is full, only entries with an expiry date may go. So the queue of the worker is never thrown away.
  parameter {
    name  = "maxmemory-policy"
    value = "volatile-lru"
  }
}

resource "aws_elasticache_replication_group" "main" {
  replication_group_id = local.name
  description          = "Cache and task queue"
  engine               = "valkey"
  engine_version       = "8.0"
  node_type            = "cache.t4g.micro"
  parameter_group_name = aws_elasticache_parameter_group.main.name

  num_cache_clusters         = var.production ? 2 : 1
  automatic_failover_enabled = var.production
  multi_az_enabled           = var.production

  subnet_group_name          = aws_elasticache_subnet_group.main.name
  security_group_ids         = [aws_security_group.data.id]
  at_rest_encryption_enabled = true
  transit_encryption_enabled = true
  auth_token_wo              = ephemeral.random_password.new["redis"].result
  auth_token_wo_version      = var.secrets_version
  auth_token_update_strategy = "SET"
}
