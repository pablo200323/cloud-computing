output "resource_group_name" {
  description = "Resource group that holds the infrastructure"
  value       = azurerm_resource_group.main.name
}

output "database_host" {
  description = "Private address of the PostgreSQL server"
  value       = module.database.host
}

output "public_ip" {
  description = "Public address of the virtual machine"
  value       = module.compute.public_ip
}
