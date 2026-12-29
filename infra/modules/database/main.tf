resource "azurerm_private_dns_zone" "postgres" {
  name                = "cc.private.postgres.database.azure.com"
  resource_group_name = var.resource_group_name
}

resource "azurerm_private_dns_zone_virtual_network_link" "postgres" {
  name                = "vnet-cc"
  private_dns_zone_id = azurerm_private_dns_zone.postgres.id
  virtual_network_id  = var.virtual_network_id
}

resource "azurerm_postgresql_flexible_server" "main" {
  name                = "psql-cc-f5834284"
  resource_group_name = var.resource_group_name
  location            = var.location

  version    = "18"
  sku_name   = "B_Standard_B1ms"
  storage_mb = 32768

  backup_retention_days = 7

  delegated_subnet_id           = var.private_subnet_id
  private_dns_zone_id           = azurerm_private_dns_zone.postgres.id
  public_network_access_enabled = false

  administrator_login = "ccadmin"
  # Sent to Azure but never stored in the state; raise the version to change it
  administrator_password_wo         = var.admin_password
  administrator_password_wo_version = 1

  # Azure picks the zone, so it must not show up as a change
  lifecycle {
    ignore_changes = [zone]
  }

  # The server can't be created until its network can resolve the DNS zone
  depends_on = [azurerm_private_dns_zone_virtual_network_link.postgres]
}

resource "azurerm_postgresql_flexible_server_database" "service" {
  for_each = toset(["catalogo", "reservas", "notificaciones"])

  name      = each.key
  server_id = azurerm_postgresql_flexible_server.main.id
}
