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

module "storage" {
  source = "./modules/storage"

  resource_group_name = azurerm_resource_group.main.name
  location            = azurerm_resource_group.main.location
}

module "compute" {
  source = "./modules/compute"

  resource_group_name = azurerm_resource_group.main.name
  location            = azurerm_resource_group.main.location
  public_subnet_id    = module.network.public_subnet_id
  data_disk_id        = module.storage.data_disk_id
  ssh_public_key      = var.ssh_public_key
}

module "access" {
  source = "./modules/access"

  resource_group_id     = azurerm_resource_group.main.id
  deployer_principal_id = var.deployer_principal_id
}
