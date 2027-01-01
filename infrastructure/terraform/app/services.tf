# The containers (P14-T04). What docker-compose.yml is on a laptop.

resource "aws_ecs_cluster" "main" {
  name = local.name
  setting {
    name  = "containerInsights"
    value = var.production ? "enabled" : "disabled"
  }
}

# Gives every service a name inside the network, for example ams-api.shopsphere.internal.
resource "aws_service_discovery_private_dns_namespace" "main" {
  name = "${local.name}.internal"
  vpc  = aws_vpc.main.id
}

locals {
  internal = aws_service_discovery_private_dns_namespace.main.name
  # wget exists in the images of nginx, Prometheus and Alertmanager, Python in the others.
  python_check = "import sys, urllib.request as r; r.urlopen(sys.argv[1])"

  ams_environment = {
    AMS_PUBLIC_URL = "https://${local.ams_host}"
    # The executor needs a Docker socket, and there is none here (P13-T05).
    AMS_REMEDIATION_ENABLED = "false"
  }

  # The microservices of the shop (ADR-016). They find each other with discovery-service, as on a laptop.
  shop_services = {
    config-service    = {}
    discovery-service = {}
    gateway           = { CORS_ALLOWED_ORIGINS = "https://${local.shop_host}" }
    customer-service  = {}
    catalog-service   = {}
    inventory-service = {}
    cart-service      = {}
    order-service     = {}
    payment-service   = {}
  }
  shop = { for name, environment in local.shop_services : name => {
    image   = name, port = 8080, size = [contains(["config-service", "discovery-service"], name) ? 256 : 512, 1024]
    health  = ["CMD", "curl", "-fsS", "http://localhost:8080/actuator/health"]
    secrets = lookup(local.secret_refs, name, {})
    # Two registries would have to copy each other. If this one is away, every service still knows the last addresses.
    single = name == "discovery-service"
    environment = merge({
      CONFIG_URL                        = "http://config-service.${local.internal}:8080"
      DISCOVERY_URL                     = "http://discovery-service.${local.internal}:8080/eureka/"
      SHOP_URL                          = "https://${local.shop_host}"
      KEYCLOAK_URL                      = "http://keycloak.${local.internal}:8080"
      DB_HOST                           = aws_db_instance.main.address
      SPRING_DATA_REDIS_HOST            = aws_elasticache_replication_group.main.primary_endpoint_address
      SPRING_DATA_REDIS_SSL_ENABLED     = "true"
      RABBITMQ_HOST                     = trimsuffix(trimprefix(aws_mq_broker.main.instances[0].endpoints[0], "amqps://"), ":5671")
      RABBITMQ_AMQP_PORT                = "5671"
      SPRING_RABBITMQ_SSL_ENABLED       = "true"
      LOGGING_STRUCTURED_FORMAT_CONSOLE = "ecs"
      LOGGING_FILE_NAME                 = ""
      TRACING_SAMPLING                  = "0" # there is no Tempo here
    }, environment)
  } }

  # size: CPU (1024 is one core) and memory in MB
  services = merge(local.shop, {
    # Accounts, logins and tokens (ADR-019). Two instances find each other through the database.
    keycloak = {
      image   = "keycloak", port = 8080, size = [512, 1024]
      health  = ["CMD", "bash", "-c", "exec 3<>/dev/tcp/localhost/9000 && printf 'GET /health/ready HTTP/1.0\\r\\n\\r\\n' >&3 && grep -q '200 OK' <&3"]
      secrets = local.secret_refs.keycloak
      environment = {
        KC_DB_URL           = "jdbc:postgresql://${local.db_url}/shopsphere?currentSchema=keycloak&sslmode=require"
        KC_DB_SCHEMA        = "keycloak"
        KC_DB_USERNAME      = "keycloak"
        KC_DB_POOL_MAX_SIZE = "10"
        # Checks a connection before each use, so that logins work again at once after a failover of the database.
        QUARKUS_DATASOURCE_JDBC_VALIDATE_ON_BORROW = "true"
        KC_HOSTNAME                                = "https://${local.shop_host}"
        KC_HOSTNAME_BACKCHANNEL_DYNAMIC            = "true"
        KC_HTTP_ENABLED                            = "true" # the load balancer ends the encryption
        KC_PROXY_HEADERS                           = "xforwarded"
        KC_LOG_CONSOLE_OUTPUT                      = "json"
        KC_BOOTSTRAP_ADMIN_USERNAME                = "admin"
        SHOP_URL                                   = "https://${local.shop_host}"
      }
    }
    web = {
      image  = "shopsphere-web", port = 80, size = [256, 512]
      health = ["CMD", "wget", "-q", "--spider", "http://127.0.0.1/"]
    }
    ams-api = {
      image       = "ams-api", port = 8000, size = [256, 512]
      health      = ["CMD", "python", "-c", local.python_check, "http://localhost:8000/api/v1/health"]
      secrets     = local.secret_refs.ams
      environment = local.ams_environment
    }
    ams-worker = {
      image       = "ams-api", port = null, size = [256, 1024]
      command     = ["celery", "-A", "ams.tasks", "worker", "--beat", "--scheduler", "celery.beat:Scheduler", "--concurrency", "2", "--loglevel", "info"]
      secrets     = local.secret_refs.ams
      environment = local.ams_environment
      # It also contains the clock. Two clocks would start every task twice.
      single = true
    }
    ams-web = {
      image  = "ams-web", port = 80, size = [256, 512]
      health = ["CMD", "wget", "-q", "--spider", "http://127.0.0.1/"]
    }
    prometheus = {
      image   = "prometheus", port = 9090, size = [256, 512]
      health  = ["CMD", "wget", "-q", "--spider", "http://localhost:9090/-/healthy"]
      secrets = local.secret_refs.prometheus
      single  = true
    }
    alertmanager = {
      image   = "alertmanager", port = 9093, size = [256, 512]
      health  = ["CMD", "wget", "-q", "--spider", "http://localhost:9093/-/healthy"]
      secrets = local.secret_refs.alertmanager
      single  = true
    }
    ams-mcp = {
      image   = "ams-ai", port = 8002, size = [256, 512], ai = true
      command = ["uvicorn", "--factory", "ams_mcp.app:production_app", "--host", "0.0.0.0", "--port", "8002"]
      health  = ["CMD", "python", "-c", local.python_check, "http://localhost:8002/health"]
      secrets = local.secret_refs.ams-mcp
      environment = {
        AWS_DEFAULT_REGION       = var.region
        MCP_ALLOWED_HOSTS        = jsonencode(["ams-mcp.${local.internal}:*"])
        MCP_PROMETHEUS_URL       = "http://prometheus.${local.internal}:9090"
        MCP_CLOUDWATCH_LOG_GROUP = "/${local.name}/"
      }
      # The only program that may use AWS itself: it reads the logs of the shop, not those of AMS.
      permissions = [
        {
          Effect   = "Allow"
          Action   = ["logs:StartQuery"]
          Resource = [for name in concat(keys(local.shop_services), ["web", "keycloak"]) : "arn:aws:logs:${var.region}:${data.aws_caller_identity.current.account_id}:log-group:/${local.name}/${name}:*"]
        },
        # AWS cannot limit these two to a log group.
        { Effect = "Allow", Action = ["logs:DescribeLogGroups", "logs:GetQueryResults"], Resource = ["*"] },
      ]
    }
    ams-ai = {
      image   = "ams-ai", port = 8001, size = [512, 1024], ai = true
      health  = ["CMD", "python", "-c", local.python_check, "http://localhost:8001/api/v1/health"]
      secrets = merge(local.secret_refs.ams-ai, { OPENAI_API_KEY = aws_secretsmanager_secret.openai.arn })
      environment = {
        AI_AMS_URL = "http://ams-api.${local.internal}:8000"
        AI_MCP_URL = "http://ams-mcp.${local.internal}:8002/mcp"
      }
      single = true
    }
  })
}

module "service" {
  source   = "./modules/service"
  for_each = local.services

  name        = each.key
  project     = local.name
  region      = var.region
  image       = "${local.registry}/${each.value.image}:${var.image_tag}"
  command     = lookup(each.value, "command", null)
  port        = each.value.port
  cpu         = each.value.size[0]
  memory      = each.value.size[1]
  health      = lookup(each.value, "health", null)
  environment = lookup(each.value, "environment", {})
  secrets     = lookup(each.value, "secrets", {})
  permissions = lookup(each.value, "permissions", [])

  instances = !var.running || (lookup(each.value, "ai", false) && !var.ai_enabled) ? 0 : var.production && !lookup(each.value, "single", false) ? 2 : 1
  # A second worker must not start before the first has ended.
  replace_first = lookup(each.value, "single", false)

  cluster_id       = aws_ecs_cluster.main.id
  namespace_id     = aws_service_discovery_private_dns_namespace.main.id
  subnet_ids       = [for subnet in aws_subnet.private : subnet.id]
  security_groups  = [aws_security_group.containers.id]
  target_group_arn = contains(keys(local.routes), each.key) ? aws_lb_target_group.main[each.key].arn : null

  # A target group must belong to a load balancer before a service may use it.
  depends_on = [aws_lb_listener_rule.main, aws_secretsmanager_secret_version.main]
}

# Creates databases and users. The pipeline starts it before the containers; it can run as often as you like.
module "database_setup" {
  source = "./modules/service"

  name    = "database-setup"
  project = local.name
  region  = var.region
  image   = "public.ecr.aws/docker/library/postgres:16-alpine"
  # The second script is the one that Docker Compose uses too: a schema and a user for each service of the shop.
  command = ["sh", "-c", join("\n", [
    file("${path.module}/files/database-setup.sh"),
    "export PGDATABASE=shopsphere",
    file("${path.module}/../../docker/create-service-schemas.sh"),
  ])]
  cpu    = 256
  memory = 512
  environment = {
    PGHOST     = aws_db_instance.main.address
    PGDATABASE = "postgres"
    PGSSLMODE  = "require"
  }
  secrets = merge(local.secret_refs.database-setup, {
    PGUSER     = "${aws_db_instance.main.master_user_secret[0].secret_arn}:username::"
    PGPASSWORD = "${aws_db_instance.main.master_user_secret[0].secret_arn}:password::"
  })
  run_once = true

  cluster_id      = aws_ecs_cluster.main.id
  subnet_ids      = [for subnet in aws_subnet.private : subnet.id]
  security_groups = [aws_security_group.containers.id]
}

# Creates the login of each service at RabbitMQ, with only the rights it needs. The pipeline starts it too.
module "broker_setup" {
  source = "./modules/service"

  name    = "broker-setup"
  project = local.name
  region  = var.region
  image   = "public.ecr.aws/docker/library/rabbitmq:3.13-management-alpine" # it contains Python
  command = ["python3", "-c", file("${path.module}/../../rabbitmq/create_service_logins.py")]
  cpu     = 256
  memory  = 512
  environment = {
    RABBITMQ_URL          = aws_mq_broker.main.instances[0].console_url
    RABBITMQ_DEFAULT_USER = "shopsphere"
  }
  secrets  = local.secret_refs.broker-setup
  run_once = true

  cluster_id      = aws_ecs_cluster.main.id
  subnet_ids      = [for subnet in aws_subnet.private : subnet.id]
  security_groups = [aws_security_group.containers.id]
}
