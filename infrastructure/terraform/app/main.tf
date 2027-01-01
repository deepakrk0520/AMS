# ShopSphere and AMS on AWS (Phase 14). Start with docs/tickets/P14-T01-aws-architecture.md.

terraform {
  required_version = "~> 1.17"
  required_providers {
    aws    = { source = "hashicorp/aws", version = "~> 6.75" }
    tls    = { source = "hashicorp/tls", version = "~> 4.1" }
    random = { source = "hashicorp/random", version = "~> 3.7" }
  }
  # The name of the bucket comes with "terraform init -backend-config=bucket=...", because it contains the account.
  backend "s3" {
    key          = "app.tfstate"
    region       = "ap-south-1"
    encrypt      = true
    use_lockfile = true
  }
}

provider "aws" {
  region = var.region
  default_tags {
    tags = { Project = "shopsphere", ManagedBy = "terraform" }
  }
}

data "aws_caller_identity" "current" {}

locals {
  name      = "shopsphere"
  shop_host = "shop.${var.domain}"
  ams_host  = "ams.${var.domain}"
  registry  = "${data.aws_caller_identity.current.account_id}.dkr.ecr.${var.region}.amazonaws.com/shopsphere"
}
