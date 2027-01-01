# Runs once, by a person with admin rights: the things that must exist before the pipeline can work (P14-T03, T08).

terraform {
  required_version = "~> 1.17"
  required_providers {
    aws = { source = "hashicorp/aws", version = "~> 6.75" }
  }
}

provider "aws" {
  region = var.region
  default_tags {
    tags = { Project = "shopsphere", ManagedBy = "terraform-bootstrap" }
  }
}

variable "region" {
  type    = string
  default = "ap-south-1"
}

variable "deployer_arn" {
  description = "The IAM user or role of Jenkins. It may take over the deploy role, and needs no other right."
  type        = string
}

data "aws_caller_identity" "current" {}

locals {
  account = data.aws_caller_identity.current.account_id
  # The limit for every role that the deploy role creates. It cannot make anything more powerful than itself.
  boundary = "arn:aws:iam::aws:policy/PowerUserAccess"
  images = [
    "config-service", "discovery-service", "gateway", "customer-service", "catalog-service", "inventory-service",
    "cart-service", "order-service", "payment-service", "keycloak", "shopsphere-web", "ams-api", "ams-web", "ams-ai", "prometheus",
    "alertmanager",
  ]
}

# --- The memory of Terraform. It contains two passwords, so nobody else should read it.

resource "aws_s3_bucket" "state" {
  bucket = "shopsphere-terraform-${local.account}"
  lifecycle {
    prevent_destroy = true
  }
}

resource "aws_s3_bucket_versioning" "state" {
  bucket = aws_s3_bucket.state.id
  versioning_configuration {
    status = "Enabled"
  }
}

resource "aws_s3_bucket_server_side_encryption_configuration" "state" {
  bucket = aws_s3_bucket.state.id
  rule {
    apply_server_side_encryption_by_default {
      sse_algorithm = "aws:kms"
    }
    bucket_key_enabled = true
  }
}

resource "aws_s3_bucket_public_access_block" "state" {
  bucket                  = aws_s3_bucket.state.id
  block_public_acls       = true
  block_public_policy     = true
  ignore_public_acls      = true
  restrict_public_buckets = true
}

# --- Images

resource "aws_ecr_repository" "image" {
  for_each = toset(local.images)
  name     = "shopsphere/${each.key}"
  # A tag always means the same image, so going back to an old tag really goes back.
  image_tag_mutability = "IMMUTABLE"
  image_scanning_configuration {
    scan_on_push = true
  }
}

resource "aws_ecr_lifecycle_policy" "image" {
  for_each   = aws_ecr_repository.image
  repository = each.value.name
  policy = jsonencode({
    rules = [{
      rulePriority = 1
      description  = "Keep the last 20 images"
      selection    = { tagStatus = "any", countType = "imageCountMoreThan", countNumber = 20 }
      action       = { type = "expire" }
    }]
  })
}

# --- The rights of the pipeline

resource "aws_iam_role" "deploy" {
  name                 = "shopsphere-deploy"
  max_session_duration = 7200
  assume_role_policy = jsonencode({
    Version   = "2012-10-17"
    Statement = [{ Effect = "Allow", Action = "sts:AssumeRole", Principal = { AWS = var.deployer_arn } }]
  })
}

resource "aws_iam_role_policy_attachment" "deploy" {
  role       = aws_iam_role.deploy.name
  policy_arn = local.boundary
}

# PowerUserAccess contains no rights for roles. These are only for the roles of the containers.
resource "aws_iam_role_policy" "deploy_roles" {
  name = "roles-of-the-containers"
  role = aws_iam_role.deploy.id
  policy = jsonencode({
    Version = "2012-10-17"
    Statement = [
      {
        Effect    = "Allow"
        Action    = ["iam:CreateRole", "iam:PutRolePolicy", "iam:AttachRolePolicy", "iam:PutRolePermissionsBoundary"]
        Resource  = "arn:aws:iam::${local.account}:role/shopsphere/*"
        Condition = { StringEquals = { "iam:PermissionsBoundary" = local.boundary } }
      },
      {
        Effect = "Allow"
        Action = [
          "iam:GetRole", "iam:ListRolePolicies", "iam:ListAttachedRolePolicies", "iam:GetRolePolicy",
          "iam:ListInstanceProfilesForRole", "iam:DeleteRole", "iam:DeleteRolePolicy", "iam:DetachRolePolicy",
          "iam:TagRole", "iam:UntagRole", "iam:UpdateAssumeRolePolicy", "iam:PassRole",
        ]
        Resource = "arn:aws:iam::${local.account}:role/shopsphere/*"
      },
    ]
  })
}

output "state_bucket" {
  value = aws_s3_bucket.state.bucket
}

output "deploy_role_arn" {
  value = aws_iam_role.deploy.arn
}

output "registry" {
  value = "${local.account}.dkr.ecr.${var.region}.amazonaws.com"
}
