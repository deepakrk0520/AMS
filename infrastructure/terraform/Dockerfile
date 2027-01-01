# Terraform with our code. Building it checks everything, without an AWS account (P14-T08).
#   docker build -f infrastructure/terraform/Dockerfile infrastructure
FROM hashicorp/terraform:1.17.3
WORKDIR /infrastructure/terraform
COPY docker /infrastructure/docker
COPY terraform .
RUN terraform fmt -check -recursive \
 && terraform -chdir=bootstrap init -backend=false -input=false \
 && terraform -chdir=bootstrap validate \
 && terraform -chdir=app init -backend=false -input=false \
 && terraform -chdir=app validate \
 && terraform -chdir=app test
