resource "azurerm_managed_disk" "data" {
  name                 = "disk-cc-data"
  resource_group_name  = var.resource_group_name
  location             = var.location
  storage_account_type = "StandardSSD_LRS"
  create_option        = "Empty"
  disk_size_gb         = 32
}
