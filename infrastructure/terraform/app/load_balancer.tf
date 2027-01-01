# The only way in. Decides by name and path which container answers (P14-T04).

data "aws_route53_zone" "main" {
  name = var.domain
}

resource "aws_acm_certificate" "main" {
  domain_name               = local.shop_host
  subject_alternative_names = [local.ams_host]
  validation_method         = "DNS"
  lifecycle {
    create_before_destroy = true
  }
}

resource "aws_route53_record" "certificate" {
  for_each = toset([local.shop_host, local.ams_host])
  zone_id  = data.aws_route53_zone.main.zone_id
  name     = one([for o in aws_acm_certificate.main.domain_validation_options : o.resource_record_name if o.domain_name == each.key])
  type     = one([for o in aws_acm_certificate.main.domain_validation_options : o.resource_record_type if o.domain_name == each.key])
  records  = [one([for o in aws_acm_certificate.main.domain_validation_options : o.resource_record_value if o.domain_name == each.key])]
  ttl      = 300
}

resource "aws_acm_certificate_validation" "main" {
  certificate_arn         = aws_acm_certificate.main.arn
  validation_record_fqdns = [for record in aws_route53_record.certificate : record.fqdn]
}

resource "aws_route53_record" "pages" {
  for_each = toset([local.shop_host, local.ams_host])
  zone_id  = data.aws_route53_zone.main.zone_id
  name     = each.key
  type     = "A"
  alias {
    name                   = aws_lb.main.dns_name
    zone_id                = aws_lb.main.zone_id
    evaluate_target_health = false
  }
}

resource "aws_lb" "main" {
  name                       = local.name
  load_balancer_type         = "application"
  subnets                    = [for subnet in aws_subnet.public : subnet.id]
  security_groups            = [aws_security_group.load_balancer.id]
  drop_invalid_header_fields = true
  enable_deletion_protection = var.production
}

resource "aws_lb_listener" "http" {
  load_balancer_arn = aws_lb.main.arn
  port              = 80
  protocol          = "HTTP"
  default_action {
    type = "redirect"
    redirect {
      protocol    = "HTTPS"
      port        = "443"
      status_code = "HTTP_301"
    }
  }
}

resource "aws_lb_listener" "https" {
  load_balancer_arn = aws_lb.main.arn
  port              = 443
  protocol          = "HTTPS"
  ssl_policy        = "ELBSecurityPolicy-TLS13-1-2-2021-06"
  certificate_arn   = aws_acm_certificate_validation.main.certificate_arn
  # Whatever has no rule below is refused.
  default_action {
    type = "fixed-response"
    fixed_response {
      content_type = "text/plain"
      message_body = "Not available"
      status_code  = "403"
    }
  }
}

locals {
  routes = {
    gateway = { priority = 10, host = local.shop_host, paths = ["/api/*"], from = null, health = "/actuator/health", port = 8080 }
    # Only the pages for customers. Nobody can reach the administration of Keycloak from the internet.
    keycloak = { priority = 15, host = local.shop_host, paths = ["/realms/shopsphere/*", "/resources/*"], from = null, health = "/realms/shopsphere", port = 8080 }
    web      = { priority = 20, host = local.shop_host, paths = ["/*"], from = null, health = "/", port = 80 }
    ams-api  = { priority = 40, host = local.ams_host, paths = ["/api/*"], from = var.ams_allowed_cidrs, health = "/api/v1/health", port = 8000 }
    ams-web  = { priority = 50, host = local.ams_host, paths = ["/*"], from = var.ams_allowed_cidrs, health = "/", port = 80 }
  }
}

resource "aws_lb_target_group" "main" {
  for_each             = local.routes
  name                 = "${local.name}-${each.key}"
  vpc_id               = aws_vpc.main.id
  target_type          = "ip"
  protocol             = "HTTP"
  port                 = each.value.port
  deregistration_delay = 30
  health_check {
    path = each.value.health
  }
}

resource "aws_lb_listener_rule" "main" {
  for_each     = local.routes
  listener_arn = aws_lb_listener.https.arn
  priority     = each.value.priority
  action {
    type             = "forward"
    target_group_arn = aws_lb_target_group.main[each.key].arn
  }
  condition {
    host_header {
      values = [each.value.host]
    }
  }
  condition {
    path_pattern {
      values = each.value.paths
    }
  }
  dynamic "condition" {
    for_each = each.value.from == null ? [] : [each.value.from]
    content {
      source_ip {
        values = condition.value
      }
    }
  }
}

# The alarms of AWS arrive here (monitoring.tf). The path is open for all addresses, but AMS asks for a key.
resource "aws_lb_listener_rule" "aws_alarms" {
  listener_arn = aws_lb_listener.https.arn
  priority     = 30
  action {
    type             = "forward"
    target_group_arn = aws_lb_target_group.main["ams-api"].arn
  }
  condition {
    host_header {
      values = [local.ams_host]
    }
  }
  condition {
    path_pattern {
      values = ["/api/v1/monitoring/events"]
    }
  }
}
