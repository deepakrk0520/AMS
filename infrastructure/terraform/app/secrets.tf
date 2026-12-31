# Passwords and keys (P14-T07). Terraform creates them and passes them on without remembering them ("ephemeral").
# Exceptions: the password of RabbitMQ and the monitoring token.

ephemeral "random_password" "new" {
  for_each = toset([
    "db_shopsphere", "db_ams", "db_ams_ai", "db_ams_mcp", "redis",
    "shop_jwt", "actuator", "ams_jwt", "alert_webhook", "ams_ai_key", "ams_mcp_key",
  ])
  length  = 48
  special = false # they become part of addresses
}

resource "random_password" "monitoring" {
  length  = 48
  special = false
  keepers = { version = var.secrets_version }
}

locals {
  new       = { for name, password in ephemeral.random_password.new : name => password.result }
  db_url    = "${aws_db_instance.main.address}:5432"
  redis_tls = "rediss://:${local.new.redis}@${aws_elasticache_replication_group.main.primary_endpoint_address}:6379"

  # One secret per program, and each program can read only its own.
  secrets = {
    api = {
      DB_PASSWORD                = local.new.db_shopsphere
      JWT_SECRET                 = local.new.shop_jwt
      ACTUATOR_PASSWORD          = local.new.actuator
      SPRING_DATA_REDIS_PASSWORD = local.new.redis
      RABBITMQ_DEFAULT_PASS      = random_password.rabbitmq.result
    }
    ams = {
      AMS_DATABASE_URL        = "postgresql+psycopg://ams:${local.new.db_ams}@${local.db_url}/ams?sslmode=require"
      AMS_REDIS_URL           = "${local.redis_tls}/1?ssl_cert_reqs=required"
      AMS_JWT_SECRET          = local.new.ams_jwt
      AMS_ALERT_WEBHOOK_TOKEN = local.new.alert_webhook
      AMS_AI_API_KEY          = local.new.ams_ai_key
      AMS_MONITORING_TOKEN    = random_password.monitoring.result
    }
    ams-ai = {
      AI_DATABASE_URL = "postgresql://ams_ai:${local.new.db_ams_ai}@${local.db_url}/ams_ai?sslmode=require"
      AMS_AI_API_KEY  = local.new.ams_ai_key
      AMS_MCP_API_KEY = local.new.ams_mcp_key
    }
    ams-mcp = {
      MCP_DATABASE_URL = "postgresql://ams_mcp:${local.new.db_ams_mcp}@${local.db_url}/shopsphere?sslmode=require"
      AMS_MCP_API_KEY  = local.new.ams_mcp_key
    }
    alertmanager = { AMS_ALERT_WEBHOOK_TOKEN = local.new.alert_webhook }
    prometheus   = { ACTUATOR_PASSWORD = local.new.actuator }
    database-setup = {
      SHOPSPHERE_PASSWORD = local.new.db_shopsphere
      AMS_PASSWORD        = local.new.db_ams
      AMS_AI_PASSWORD     = local.new.db_ams_ai
      AMS_MCP_PASSWORD    = local.new.db_ams_mcp
    }
  }

  # What a task definition contains: not the value, but where to find it.
  secret_refs = {
    for name in local.secret_names : name => {
      for key in local.secret_keys[name] : key => "${aws_secretsmanager_secret.main[name].arn}:${key}::"
    }
  }
  # Names only, written out, because Terraform must not loop over ephemeral values.
  secret_keys = {
    api            = ["DB_PASSWORD", "JWT_SECRET", "ACTUATOR_PASSWORD", "SPRING_DATA_REDIS_PASSWORD", "RABBITMQ_DEFAULT_PASS"]
    ams            = ["AMS_DATABASE_URL", "AMS_REDIS_URL", "AMS_JWT_SECRET", "AMS_ALERT_WEBHOOK_TOKEN", "AMS_AI_API_KEY", "AMS_MONITORING_TOKEN"]
    ams-ai         = ["AI_DATABASE_URL", "AMS_AI_API_KEY", "AMS_MCP_API_KEY"]
    ams-mcp        = ["MCP_DATABASE_URL", "AMS_MCP_API_KEY"]
    alertmanager   = ["AMS_ALERT_WEBHOOK_TOKEN"]
    prometheus     = ["ACTUATOR_PASSWORD"]
    database-setup = ["SHOPSPHERE_PASSWORD", "AMS_PASSWORD", "AMS_AI_PASSWORD", "AMS_MCP_PASSWORD"]
  }
  secret_names = keys(local.secret_keys)
}

resource "aws_secretsmanager_secret" "main" {
  for_each                = toset(local.secret_names)
  name                    = "${local.name}/${each.key}"
  recovery_window_in_days = var.production ? 30 : 0
}

resource "aws_secretsmanager_secret_version" "main" {
  for_each                 = aws_secretsmanager_secret.main
  secret_id                = each.value.id
  secret_string_wo         = jsonencode(local.secrets[each.key])
  secret_string_wo_version = var.secrets_version
}

# Terraform cannot create this one: a person enters the key of OpenAI in the console of AWS.
resource "aws_secretsmanager_secret" "openai" {
  name                    = "${local.name}/openai"
  recovery_window_in_days = var.production ? 30 : 0
}
