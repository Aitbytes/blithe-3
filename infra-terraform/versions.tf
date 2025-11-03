terraform {
  backend "s3" {
    endpoints                    = {
      s3 = "https://6425c683d09d18751c0c38046bafce21.r2.cloudflarestorage.com/terraform-backends"
    }
    bucket                      = "terraform-backends"
    key                         = "blithe-3/terraform.tfstate"
    region                      = "us-east-1"
    skip_credentials_validation = true
    skip_region_validation      = true
    skip_requesting_account_id  = true
    skip_metadata_api_check     = true
    skip_s3_checksum            = true
  }
  required_version = ">= 1.0"

  required_providers {
    cloudflare = {
      source  = "cloudflare/cloudflare"
      version = "~> 5"
    }
    hcloud = {
      source  = "hetznercloud/hcloud"
      version = "~> 1.50.0"
    }
    time = {
      source  = "hashicorp/time"
      version = "~> 0.10.0"
    }
    vault = {
      source  = "hashicorp/vault"
      version = ">= 3.12.0"
    }
  }
}
