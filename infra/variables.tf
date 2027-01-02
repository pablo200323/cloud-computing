variable "subscription_id" {
  description = "Azure subscription where everything is created"
  type        = string
}

variable "location" {
  description = "Azure region"
  type        = string
  default     = "spaincentral"

  # Personal data must stay in the European Union (GDPR)
  validation {
    condition = contains(
      ["austriaeast", "belgiumcentral", "germanywestcentral", "spaincentral"],
      var.location
    )
    error_message = "location must be a region in the European Union."
  }
}

variable "admin_ip" {
  description = "Public IPv4 address allowed to connect over SSH"
  type        = string

  validation {
    condition     = can(cidrhost("${var.admin_ip}/32", 0))
    error_message = "admin_ip must be a single IPv4 address, without a mask."
  }
}

variable "ssh_public_key" {
  description = "Public key allowed to log in to the virtual machine"
  type        = string
}

variable "deployer_principal_id" {
  description = "Identity that GitHub Actions uses to deploy"
  type        = string
}
