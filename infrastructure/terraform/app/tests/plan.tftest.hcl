# Checks the plan without an AWS account: "mock_provider" plays AWS. Nothing is created, and it costs nothing.
#   terraform init -backend=false && terraform test

mock_provider "aws" {
  mock_data "aws_availability_zones" {
    defaults = { names = ["ap-south-1a", "ap-south-1b", "ap-south-1c"] }
  }
  mock_data "aws_caller_identity" {
    defaults = { account_id = "123456789012" }
  }
}

variables {
  domain            = "example.com"
  image_tag         = "abc1234"
  ams_allowed_cidrs = ["203.0.113.7/32"]
  alarm_email       = "you@example.com"
}

run "without_running_nothing_starts" {
  command = plan
  assert {
    condition     = alltrue([for service in module.service : service.instances == 0])
    error_message = "The first deployment must not start containers"
  }
}

run "the_agents_need_a_decision_of_their_own" {
  command = plan
  variables {
    running = true
  }
  assert {
    condition     = module.service["gateway"].instances == 1 && module.service["ams-ai"].instances == 0
    error_message = "Agents cost money at OpenAI, so they are off by default"
  }
}

run "production_has_two_of_everything_except_the_clock" {
  command = plan
  variables {
    running    = true
    production = true
  }
  assert {
    condition     = module.service["gateway"].instances == 2 && module.service["ams-worker"].instances == 1
    error_message = "Two workers would start every task twice"
  }
  assert {
    condition     = length(aws_nat_gateway.main) == 2 && aws_db_instance.main.multi_az && aws_db_instance.main.deletion_protection
    error_message = "Production must survive the loss of a zone"
  }
}

run "every_service_has_its_own_database_password" {
  command = plan
  assert {
    condition     = alltrue([for name, keys in local.secret_keys : !contains(keys, "RABBITMQ_DEFAULT_PASS") || name == "broker-setup"])
    error_message = "No service may use the admin of RabbitMQ"
  }
  assert {
    condition     = toset([for name, keys in local.secret_keys : name if contains(keys, "ORDER_SERVICE_SECRET")]) == toset(["keycloak", "order-service"])
    error_message = "Only order-service may sign in as order-service"
  }
  assert {
    condition     = length([for name, keys in local.secret_keys : name if contains(keys, "DB_PASSWORD")]) == 6
    error_message = "Six services have a schema, and each has its own user"
  }
}

run "nothing_with_data_is_public" {
  command = plan
  assert {
    condition     = local.routes["keycloak"].paths == ["/realms/shopsphere/*", "/resources/*"]
    error_message = "The administration of Keycloak must not be on the internet"
  }
  assert {
    condition     = !aws_mq_broker.main.publicly_accessible && aws_db_instance.main.storage_encrypted && aws_elasticache_replication_group.main.transit_encryption_enabled
    error_message = "Data must be encrypted and private"
  }
  assert {
    condition     = alltrue([for rule in aws_vpc_security_group_ingress_rule.data : rule.cidr_ipv4 == null])
    error_message = "Only containers may reach the databases"
  }
}

run "ams_is_not_for_everybody" {
  command = plan
  variables {
    ams_allowed_cidrs = ["0.0.0.0/0"]
  }
  expect_failures = [var.ams_allowed_cidrs]
}

run "latest_is_not_a_version" {
  command = plan
  variables {
    image_tag = "latest"
  }
  expect_failures = [var.image_tag]
}
