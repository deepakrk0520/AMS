# Terraform with our code. Building it checks everything, without an AWS account (P14-T08).
FROM hashicorp/terraform:1.17.3
WORKDIR /terraform
COPY . .
RUN terraform fmt -check -recursive \
 && terraform -chdir=bootstrap init -backend=false -input=false \
 && terraform -chdir=bootstrap validate \
 && terraform -chdir=app init -backend=false -input=false \
 && terraform -chdir=app validate \
 && terraform -chdir=app test
