# =============================================================================
# SERVER CONFIGURATIONS
# =============================================================================
# Define all your servers here. Each server can have different specifications.
# The key (e.g., "main", "web", "api") will be used in the server name: blithe-{key}

servers = {
  # Main server - your primary application server
  main = {
    server_type      = "cax11"           # ARM-based, cheap, good for basic services
    domain_name      = "your-main-domain.com"
    zone_id          = "your-main-domain-zone-id"  # Cloudflare zone ID for this domain
    image            = "debian-12"
    location         = "nbg1"            # Nuremberg, Germany
    backups          = false
    delete_protection = false
  }

  # Web server - for web-facing applications (different domain)
  web = {
    server_type      = "cax21"           # More powerful ARM server
    domain_name      = "your-web-domain.com"
    zone_id          = "your-web-domain-zone-id"   # Different zone ID
    image            = "debian-12"
    location         = "fsn1"            # Falkenstein, Germany
    backups          = true              # Enable backups for web server
    delete_protection = true
  }

  # API server - subdomain of main domain (uses same zone)
  api = {
    server_type      = "cpx11"           # x86-based server
    domain_name      = "api.your-main-domain.com"
    zone_id          = null              # Uses default cloudflare_zone_id
    image            = "debian-12"
    location         = "nbg1"
    backups          = true
    delete_protection = false
  }

  # Database server - for database services (no public domain)
  database = {
    server_type      = "cax21"
    domain_name      = ""                # Empty = no DNS record created
    image            = "debian-12"
    location         = "nbg1"
    backups          = true
    delete_protection = true
  }
}

# =============================================================================
# COMMON CONFIGURATION
# =============================================================================

# Prefix for all server names
# Servers will be named: blithe-main, blithe-web, blithe-api, blithe-database
node_prefix = "blithe"

# Admin user created on all servers
admin_username = "adminuser"

# =============================================================================
# CLOUD PROVIDER CREDENTIALS
# =============================================================================
# Set these as environment variables for better security:
# export HCLOUD_TOKEN="your-hetzner-cloud-token"
# export CLOUDFLARE_API_TOKEN="your-cloudflare-api-token"

# =============================================================================
# CLOUDFLARE CONFIGURATION
# =============================================================================

# Default Cloudflare zone ID (used when server zone_id is null)
# Find this in your Cloudflare dashboard: Domain -> Overview -> Zone ID
cloudflare_zone_id = "your-default-zone-id"

# =============================================================================
# EXAMPLE USAGE SCENARIOS
# =============================================================================

# Scenario 1: Single server setup
# Uncomment and modify below for a simple setup:
# servers = {
#   main = {
#     server_type = "cax11"
#     domain_name = "your-domain.com"
#   }
# }

# Scenario 2: Development environment
# Use cheaper servers for development:
# servers = {
#   dev = {
#     server_type = "cax11"
#     domain_name = "dev.your-domain.com"
#     location    = "nbg1"
#   }
# }

# Scenario 3: Production environment
# Use more powerful servers with backups:
# servers = {
#   prod-web = {
#     server_type = "cax21"
#     domain_name = "your-domain.com"
#     backups     = true
#     delete_protection = true
#   },
#   prod-db = {
#     server_type = "cax21"
#     domain_name = ""  # No public DNS for database
#     backups     = true
#     delete_protection = true
#   }
# }

# =============================================================================
# HETZNER CLOUD SERVER TYPES
# =============================================================================
# ARM-based servers (cheaper, good for most workloads):
# - cax11: 2 vCPU, 4 GB RAM, 40 GB SSD (~€3.89/month)
# - cax21: 4 vCPU, 8 GB RAM, 80 GB SSD (~€7.77/month)
# - cax31: 8 vCPU, 16 GB RAM, 160 GB SSD (~€15.54/month)

# x86-based servers (more expensive, better compatibility):
# - cpx11: 2 vCPU, 4 GB RAM, 40 GB SSD (~€4.57/month)
# - cpx21: 4 vCPU, 8 GB RAM, 80 GB SSD (~€9.14/month)
# - cpx31: 8 vCPU, 16 GB RAM, 160 GB SSD (~€18.28/month)

# =============================================================================
# LOCATIONS
# =============================================================================
# - nbg1: Nuremberg, Germany (default)
# - fsn1: Falkenstein, Germany
# - hel1: Helsinki, Finland

# =============================================================================
# HOW TO USE THIS FILE
# =============================================================================
# 1. Copy this file to terraform.tfvars:
#    cp example.testing.tfvars terraform.tfvars
#
# 2. Update the values with your actual configuration
#
# 3. Set environment variables for sensitive data:
#    export HCLOUD_TOKEN="your-hetzner-token"
#    export CLOUDFLARE_API_TOKEN="your-cloudflare-token"
#
# 4. Run Terraform:
#    cd infra-terraform
#    terraform init
#    terraform plan
#    terraform apply
#
# 5. Check outputs:
#    terraform output server_info
#    terraform output dns_records
#
# =============================================================================
# DNS RECORDS CREATED AUTOMATICALLY
# =============================================================================
# For each server with a domain_name, this will create:
# - A record: domain_name -> server IP
# - A record: *.domain_name -> server IP (wildcard)
#
# Example for "main" server with domain_name = "example.com":
# - A: example.com -> 1.2.3.4
# - A: *.example.com -> 1.2.3.4
#
# Servers with empty domain_name get no DNS records (good for internal services)
