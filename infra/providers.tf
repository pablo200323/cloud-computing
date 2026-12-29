terraform {
  required_version = "~> 1.17"

  required_providers {
    azurerm = {
      source  = "hashicorp/azurerm"
      version = "~> 5.16"
    }
  }

  backend "azurerm" {
    storage_account_name = "cctfstatef5834284"
    container_name       = "tfstate"
    key                  = "hito3.tfstate"
    use_azuread_auth     = true
    use_cli              = true
  }
}

provider "azurerm" {
  features {}
  subscription_id = var.subscription_id
}
