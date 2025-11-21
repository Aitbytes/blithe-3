variable "servers" {
  type = map(object({
    server_type = string
    domain_name = string
    zone_id     = optional(string, null)
    image       = optional(string, "debian-12")
    location    = optional(string, "nbg1")
    backups     = optional(bool, false)
    delete_protection = optional(bool, false)
  }))
  default = {
    "main" = {
      server_type = "cax11"
      domain_name = ""
      image       = "debian-12"
    }
  }
  description = "Map of server configurations with their domain names and zone IDs"
}

variable "node_prefix" {
  type        = string
  default     = "blithe"
  description = "Prefix for the node names"
}

variable "admin_username" {
  type        = string
  default     = "adminuser"
  description = "Username for the admin user"
}


variable "hcloud_token" {
  type        = string
  default     = null
  description = "Hetzner Cloud token"
}

variable "cloudflare_api_token" {
  type        = string
  default     = null
  description = "Cloudflare API token"
}

variable "cloudflare_account_id" {
  type        = string
  default     = null
  description = "Cloudflare account ID"
}

variable "cloudflare_zone_id" {
  type        = string
  default     = null
  description = "Cloudflare zone ID"
}

variable "cloudflare_record_name" {
  type        = string
  default     = null
  description = "Cloudflare record name"
}

