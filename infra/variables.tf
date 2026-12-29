variable "subscription_id" {
  description = "Azure subscription where everything is created"
  type        = string
}

variable "location" {
  description = "Azure region"
  type        = string
  default     = "spaincentral"
}

variable "admin_ip" {
  description = "Public IPv4 address allowed to connect over SSH"
  type        = string

  validation {
    condition     = can(cidrhost("${var.admin_ip}/32", 0))
    error_message = "admin_ip must be a single IPv4 address, without a mask."
  }
}

variable "db_admin_password" {
  description = "Password of the PostgreSQL administrator"
  type        = string
  sensitive   = true
  ephemeral   = true

  validation {
    condition     = length(var.db_admin_password) >= 16
    error_message = "db_admin_password must have at least 16 characters."
  }
}

variable "ssh_public_key" {
  description = "Public key allowed to log in to the virtual machine"
  type        = string
}
