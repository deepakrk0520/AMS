# Passwords and keys (P14-T07). Terraform creates them and passes them on without remembering them ("ephemeral").
# Exceptions: the password of RabbitMQ and the monitoring token.

ephemeral "random_password" "new" {
  for_each = toset([
    "db_identity", "db_catalog", "db_inventory", "db_cart", "db_order", "db_payment", "db_ams", "db_ams_ai", "db_ams_mcp", "redis",
    "order_service", "actuator", "ams_jwt", "alert_webhook", "ams_ai_key", "ams_mcp_key",
  ])
  length  = 48
  special = false # they become part of addresses
}

# The key with which identity-service signs the tokens. The others get only the public half, over HTTP.
ephemeral "tls_private_key" "jwt" {
  algorithm = "RSA"
  rsa_bits  = 2048
}

resource "random_password" "monitoring" {
  length  = 48
  special = false
  keepers = { version = var.secrets_version }
}

locals {
  new = { for name, password in ephemeral.random_password.new : name => password.result }
  # Base64 without the first and the last line of the PEM format
  jwt_private_key = replace(replace(ephemeral.tls_private_key.jwt.private_key_pem_pkcs8, "/-----[A-Z ]+-----/", ""), "\n", "")
  db_url          = "${aws_db_instance.main.address}:5432"
  redis_tls       = "rediss://:${local.new.redis}@${aws_elasticache_replication_group.main.primary_endpoint_address}:6379"

  # One secret per program, and each program can read only its own.
  secrets = {
    config-service = {
      ACTUATOR_PASSWORD = local.new.actuator
    }
    discovery-service = {
      ACTUATOR_PASSWORD = local.new.actuator
    }
    gateway = {
      ACTUATOR_PASSWORD          = local.new.actuator
      SPRING_DATA_REDIS_PASSWORD = local.new.redis
    }
    identity-service = {
      DB_PASSWORD                = local.new.db_identity
      JWT_PRIVATE_KEY            = local.jwt_private_key
      ORDER_SERVICE_SECRET       = local.new.order_service
      ACTUATOR_PASSWORD          = local.new.actuator
      SPRING_DATA_REDIS_PASSWORD = local.new.redis
    }
    catalog-service = {
      DB_PASSWORD                = local.new.db_catalog
      ACTUATOR_PASSWORD          = local.new.actuator
      SPRING_DATA_REDIS_PASSWORD = local.new.redis
      RABBITMQ_DEFAULT_PASS      = random_password.rabbitmq.result
    }
    inventory-service = {
      DB_PASSWORD           = local.new.db_inventory
      ACTUATOR_PASSWORD     = local.new.actuator
      RABBITMQ_DEFAULT_PASS = random_password.rabbitmq.result
    }
    cart-service = {
      DB_PASSWORD           = local.new.db_cart
      ACTUATOR_PASSWORD     = local.new.actuator
      RABBITMQ_DEFAULT_PASS = random_password.rabbitmq.result
    }
    order-service = {
      DB_PASSWORD           = local.new.db_order
      ORDER_SERVICE_SECRET  = local.new.order_service
      ACTUATOR_PASSWORD     = local.new.actuator
      RABBITMQ_DEFAULT_PASS = random_password.rabbitmq.result
    }
    payment-service = {
      DB_PASSWORD           = local.new.db_payment
      ACTUATOR_PASSWORD     = local.new.actuator
      RABBITMQ_DEFAULT_PASS = random_password.rabbitmq.result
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
      IDENTITY_DB_PASSWORD  = local.new.db_identity
      CATALOG_DB_PASSWORD   = local.new.db_catalog
      INVENTORY_DB_PASSWORD = local.new.db_inventory
      CART_DB_PASSWORD      = local.new.db_cart
      ORDER_DB_PASSWORD     = local.new.db_order
      PAYMENT_DB_PASSWORD   = local.new.db_payment
      AMS_PASSWORD          = local.new.db_ams
      AMS_AI_PASSWORD       = local.new.db_ams_ai
      AMS_MCP_PASSWORD      = local.new.db_ams_mcp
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
    config-service    = ["ACTUATOR_PASSWORD"]
    discovery-service = ["ACTUATOR_PASSWORD"]
    gateway           = ["ACTUATOR_PASSWORD", "SPRING_DATA_REDIS_PASSWORD"]
    identity-service  = ["DB_PASSWORD", "JWT_PRIVATE_KEY", "ORDER_SERVICE_SECRET", "ACTUATOR_PASSWORD", "SPRING_DATA_REDIS_PASSWORD"]
    catalog-service   = ["DB_PASSWORD", "ACTUATOR_PASSWORD", "SPRING_DATA_REDIS_PASSWORD", "RABBITMQ_DEFAULT_PASS"]
    inventory-service = ["DB_PASSWORD", "ACTUATOR_PASSWORD", "RABBITMQ_DEFAULT_PASS"]
    cart-service      = ["DB_PASSWORD", "ACTUATOR_PASSWORD", "RABBITMQ_DEFAULT_PASS"]
    order-service     = ["DB_PASSWORD", "ORDER_SERVICE_SECRET", "ACTUATOR_PASSWORD", "RABBITMQ_DEFAULT_PASS"]
    payment-service   = ["DB_PASSWORD", "ACTUATOR_PASSWORD", "RABBITMQ_DEFAULT_PASS"]
    ams               = ["AMS_DATABASE_URL", "AMS_REDIS_URL", "AMS_JWT_SECRET", "AMS_ALERT_WEBHOOK_TOKEN", "AMS_AI_API_KEY", "AMS_MONITORING_TOKEN"]
    ams-ai            = ["AI_DATABASE_URL", "AMS_AI_API_KEY", "AMS_MCP_API_KEY"]
    ams-mcp           = ["MCP_DATABASE_URL", "AMS_MCP_API_KEY"]
    alertmanager      = ["AMS_ALERT_WEBHOOK_TOKEN"]
    prometheus        = ["ACTUATOR_PASSWORD"]
    database-setup    = ["IDENTITY_DB_PASSWORD", "CATALOG_DB_PASSWORD", "INVENTORY_DB_PASSWORD", "CART_DB_PASSWORD", "ORDER_DB_PASSWORD", "PAYMENT_DB_PASSWORD", "AMS_PASSWORD", "AMS_AI_PASSWORD", "AMS_MCP_PASSWORD"]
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
