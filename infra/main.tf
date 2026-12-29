resource "azurerm_resource_group" "main" {
  name     = "rg-cc-inscripciones"
  location = var.location
}

module "network" {
  source = "./modules/network"

  resource_group_name = azurerm_resource_group.main.name
  location            = azurerm_resource_group.main.location
  admin_ip            = var.admin_ip
}

module "database" {
  source = "./modules/database"

  resource_group_name = azurerm_resource_group.main.name
  location            = azurerm_resource_group.main.location
  virtual_network_id  = module.network.virtual_network_id
  private_subnet_id   = module.network.private_subnet_id
  admin_password      = var.db_admin_password
}

module "compute" {
  source = "./modules/compute"

  resource_group_name = azurerm_resource_group.main.name
  location            = azurerm_resource_group.main.location
  public_subnet_id    = module.network.public_subnet_id
  ssh_public_key      = var.ssh_public_key
}
