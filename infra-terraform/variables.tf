variable "node_count" {
  type        = number
  default     = 1
  description = "Number of nodes to create"
}

variable "node_prefix" {
  type        = string
  default     = "blithe"
  description = "Prefix for the node names"
}

variable "server_type" {
  type        = string
  default     = "cax11"
  description = "Hetzner Cloud server type"
}

variable "image" {
  type        = string
  default     = "debian-12"
  description = "Operating system image"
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

