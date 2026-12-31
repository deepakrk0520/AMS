variable "region" {
  type    = string
  default = "ap-south-1" # Mumbai
}

variable "domain" {
  description = "A domain with a public hosted zone in Route 53. The shop gets shop.<domain>, AMS gets ams.<domain>."
  type        = string
}

variable "image_tag" {
  description = "The short commit hash that the pipeline has given to all images."
  type        = string
  validation {
    condition     = can(regex("^[0-9a-f]{7,40}$", var.image_tag))
    error_message = "Use a commit hash, never \"latest\": otherwise nobody knows what is running."
  }
}

variable "running" {
  description = "false: no containers. Before the databases are prepared, and to save money."
  type        = bool
  default     = false
}

variable "ai_enabled" {
  description = "Starts the agents. Every investigation costs money at OpenAI. Needs the secret shopsphere/openai."
  type        = bool
  default     = false
}

variable "ams_allowed_cidrs" {
  description = "The addresses from which people may open AMS, for example [\"203.0.113.7/32\"]."
  type        = list(string)
  validation {
    condition     = length(var.ams_allowed_cidrs) > 0 && !contains(var.ams_allowed_cidrs, "0.0.0.0/0")
    error_message = "AMS shows logs and incidents. Do not open it to the whole internet."
  }
}

variable "alarm_email" {
  description = "Receives alarms and warnings about the costs. AWS first sends a mail to confirm it."
  type        = string
}

variable "monthly_budget_usd" {
  type    = number
  default = 200
}

variable "secrets_version" {
  description = "Increase it to replace all passwords and keys. Then prepare the database again (P14-T07)."
  type        = number
  default     = 1
}

variable "production" {
  description = "true: a standby database, a NAT gateway per zone, and protection against deletion. Costs more."
  type        = bool
  default     = false
}
