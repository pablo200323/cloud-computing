output "resource_group_name" {
  description = "Resource group that holds the infrastructure"
  value       = azurerm_resource_group.main.name
}
