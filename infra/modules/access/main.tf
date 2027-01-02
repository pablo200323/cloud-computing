# Lets GitHub compare the infrastructure with the code, but not change it
resource "azurerm_role_assignment" "read" {
  scope                = var.resource_group_id
  role_definition_name = "Reader"
  principal_id         = var.deployer_principal_id
  principal_type       = "ServicePrincipal"
}

# The closest built-in role could also delete the machine
resource "azurerm_role_definition" "run_command" {
  name  = "Run commands on rg-cc-inscripciones"
  scope = var.resource_group_id

  permissions {
    actions = ["Microsoft.Compute/virtualMachines/runCommand/action"]
  }

  assignable_scopes = [var.resource_group_id]
}

resource "azurerm_role_assignment" "run_command" {
  scope              = var.resource_group_id
  role_definition_id = azurerm_role_definition.run_command.role_definition_resource_id
  principal_id       = var.deployer_principal_id
  principal_type     = "ServicePrincipal"
}
