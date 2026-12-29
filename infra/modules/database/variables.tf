variable "resource_group_name" {
  type = string
}

variable "location" {
  type = string
}

variable "virtual_network_id" {
  type = string
}

variable "private_subnet_id" {
  type = string
}

variable "admin_password" {
  type      = string
  sensitive = true
  ephemeral = true
}
