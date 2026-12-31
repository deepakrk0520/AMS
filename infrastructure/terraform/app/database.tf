# One PostgreSQL server with three databases: shopsphere, ams and ams_ai (P14-T05).

resource "aws_db_subnet_group" "main" {
  name       = local.name
  subnet_ids = [for subnet in aws_subnet.data : subnet.id]
}

resource "aws_db_instance" "main" {
  identifier     = local.name
  engine         = "postgres"
  engine_version = "16" # the same as in docker-compose.yml. AWS installs the small updates.
  instance_class = var.production ? "db.t4g.small" : "db.t4g.micro"

  storage_type          = "gp3"
  allocated_storage     = 20
  max_allocated_storage = 100
  storage_encrypted     = true

  # RDS creates the password, keeps it in Secrets Manager and changes it every week. Only the setup task uses it.
  username                    = "postgres"
  manage_master_user_password = true

  db_subnet_group_name   = aws_db_subnet_group.main.name
  vpc_security_group_ids = [aws_security_group.data.id]
  multi_az               = var.production

  backup_retention_period      = 7
  copy_tags_to_snapshot        = true
  deletion_protection          = var.production
  skip_final_snapshot          = !var.production
  final_snapshot_identifier    = "${local.name}-final"
  performance_insights_enabled = var.production
}
