# Watches what Prometheus cannot see: the parts that AWS runs for us (P14-T10).
#
#   CloudWatch alarm --+--> SNS --> mail
#                      +--> EventBridge --> AMS, which opens an incident

resource "aws_sns_topic" "alarms" {
  name = "${local.name}-alarms"
}

resource "aws_sns_topic_subscription" "mail" {
  topic_arn = aws_sns_topic.alarms.arn
  protocol  = "email"
  endpoint  = var.alarm_email
}

locals {
  alarms = {
    database-cpu = {
      text      = "The database uses more than 80 % CPU"
      namespace = "AWS/RDS", metric = "CPUUtilization", statistic = "Average", above = 80
      of        = { DBInstanceIdentifier = aws_db_instance.main.identifier }
    }
    database-connections = {
      text      = "The database has many connections" # db.t4g.micro allows about 110
      namespace = "AWS/RDS", metric = "DatabaseConnections", statistic = "Maximum", above = 80
      of        = { DBInstanceIdentifier = aws_db_instance.main.identifier }
    }
    database-storage = {
      text      = "The database has less than 2 GB of free storage"
      namespace = "AWS/RDS", metric = "FreeStorageSpace", statistic = "Minimum", below = 2 * 1024 * 1024 * 1024
      of        = { DBInstanceIdentifier = aws_db_instance.main.identifier }
    }
    redis-memory = {
      text      = "Redis has used more than 80 % of its memory"
      namespace = "AWS/ElastiCache", metric = "DatabaseMemoryUsagePercentage", statistic = "Maximum", above = 80
      of        = { CacheClusterId = "${local.name}-001" }
    }
    rabbitmq-messages = {
      text      = "More than 1000 messages are waiting in RabbitMQ"
      namespace = "AWS/AmazonMQ", metric = "MessageCount", statistic = "Maximum", above = 1000
      of        = { Broker = aws_mq_broker.main.broker_name }
    }
    shop-errors = {
      text      = "The shop answers with errors (5xx)"
      namespace = "AWS/ApplicationELB", metric = "HTTPCode_Target_5XX_Count", statistic = "Sum", above = 20
      of        = { LoadBalancer = aws_lb.main.arn_suffix, TargetGroup = aws_lb_target_group.main["gateway"].arn_suffix }
    }
    shop-unreachable = {
      text      = "The load balancer finds no healthy container of the shop"
      namespace = "AWS/ApplicationELB", metric = "HealthyHostCount", statistic = "Minimum", below = 1
      of        = { LoadBalancer = aws_lb.main.arn_suffix, TargetGroup = aws_lb_target_group.main["gateway"].arn_suffix }
    }
  }
}

resource "aws_cloudwatch_metric_alarm" "main" {
  for_each          = local.alarms
  alarm_name        = "${local.name}-${each.key}"
  alarm_description = each.value.text
  # While nothing should be running, a missing container is no alarm.
  actions_enabled = var.running

  namespace           = each.value.namespace
  metric_name         = each.value.metric
  dimensions          = each.value.of
  statistic           = each.value.statistic
  comparison_operator = can(each.value.above) ? "GreaterThanThreshold" : "LessThanThreshold"
  threshold           = try(each.value.above, each.value.below)
  period              = 60
  evaluation_periods  = 5
  datapoints_to_alarm = 3
  treat_missing_data  = "notBreaching"

  alarm_actions = [aws_sns_topic.alarms.arn]
  ok_actions    = [aws_sns_topic.alarms.arn]
}

# --- From CloudWatch to AMS

resource "aws_cloudwatch_event_connection" "ams" {
  name               = "${local.name}-ams"
  authorization_type = "API_KEY"
  auth_parameters {
    api_key {
      key   = "Authorization"
      value = "Bearer ${random_password.monitoring.result}"
    }
  }
}

resource "aws_cloudwatch_event_api_destination" "ams" {
  name                = "${local.name}-ams"
  connection_arn      = aws_cloudwatch_event_connection.ams.arn
  invocation_endpoint = "https://${local.ams_host}/api/v1/monitoring/events"
  http_method         = "POST"
}

resource "aws_cloudwatch_event_rule" "alarm" {
  for_each = { ALARM = "firing", OK = "resolved" }
  name     = "${local.name}-alarm-${each.value}"
  state    = var.running ? "ENABLED" : "DISABLED"
  event_pattern = jsonencode({
    source      = ["aws.cloudwatch"]
    detail-type = ["CloudWatch Alarm State Change"]
    detail      = { alarmName = [{ prefix = "${local.name}-" }], state = { value = [each.key] } }
  })
}

resource "aws_cloudwatch_event_target" "ams" {
  for_each = { ALARM = "firing", OK = "resolved" }
  rule     = aws_cloudwatch_event_rule.alarm[each.key].name
  arn      = aws_cloudwatch_event_api_destination.ams.arn
  role_arn = aws_iam_role.events.arn
  input_transformer {
    input_paths = { name = "$.detail.alarmName", text = "$.detail.configuration.description" }
    # The form that AMS knows from other monitoring systems (P11-T03).
    input_template = <<-JSON
      {"key": "<name>", "status": "${each.value}", "service": "aws", "title": "<text>", "severity": "warning"}
    JSON
  }
}

resource "aws_iam_role" "events" {
  name                 = "${local.name}-events"
  path                 = "/${local.name}/"
  permissions_boundary = "arn:aws:iam::aws:policy/PowerUserAccess"
  assume_role_policy = jsonencode({
    Version   = "2012-10-17"
    Statement = [{ Effect = "Allow", Action = "sts:AssumeRole", Principal = { Service = "events.amazonaws.com" } }]
  })
}

resource "aws_iam_role_policy" "events" {
  name = "call-ams"
  role = aws_iam_role.events.id
  policy = jsonencode({
    Version   = "2012-10-17"
    Statement = [{ Effect = "Allow", Action = "events:InvokeApiDestination", Resource = aws_cloudwatch_event_api_destination.ams.arn }]
  })
}

# --- Costs

resource "aws_budgets_budget" "monthly" {
  name         = local.name
  budget_type  = "COST"
  limit_amount = tostring(var.monthly_budget_usd)
  limit_unit   = "USD"
  time_unit    = "MONTHLY"

  dynamic "notification" {
    for_each = { ACTUAL = 50, FORECASTED = 100 }
    content {
      notification_type          = notification.key
      threshold                  = notification.value
      threshold_type             = "PERCENTAGE"
      comparison_operator        = "GREATER_THAN"
      subscriber_email_addresses = [var.alarm_email]
    }
  }
}
