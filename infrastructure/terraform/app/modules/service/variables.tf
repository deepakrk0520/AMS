variable "name" { type = string }
variable "project" { type = string }
variable "region" { type = string }
variable "image" { type = string }
variable "cpu" { type = number }
variable "memory" { type = number }

variable "command" {
  description = "null: the command of the image"
  type        = list(string)
  default     = null
}

variable "port" {
  description = "null: nobody connects to this program"
  type        = number
  default     = null
}

variable "health" {
  type    = list(string)
  default = null
}

variable "environment" {
  type    = map(string)
  default = {}
}

variable "secrets" {
  description = "Variable -> where the value is in Secrets Manager. Never the value itself."
  type        = map(string)
  default     = {}
}

variable "permissions" {
  description = "IAM statements for the program itself"
  type        = any
  default     = []
}

variable "instances" {
  type    = number
  default = 0
}

variable "replace_first" {
  description = "Stop the old container before the new one starts"
  type        = bool
  default     = false
}

variable "run_once" {
  description = "Only a task that somebody starts, no service"
  type        = bool
  default     = false
}

variable "cluster_id" { type = string }
variable "subnet_ids" { type = list(string) }
variable "security_groups" { type = list(string) }

variable "namespace_id" {
  type    = string
  default = null
}

variable "target_group_arn" {
  type    = string
  default = null
}
