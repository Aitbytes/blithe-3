servers = {
  # Main server - your primary application server
  main = {
    server_type      = "cax11"           # ARM-based, cheap, good for basic services
    domain_name      = "aitbytes.fyi"
    zone_id          = "85dbea32fbd1e9e53e72636900c39f8e"  # Cloudflare zone ID for this domain
    image            = "debian-12"
    location         = "nbg1"            # Nuremberg, Germany
    backups          = false
    delete_protection = false
  }

  # Web server - for web-facing applications
  apps = {
    server_type      = "cx23"           # More powerful ARM server
    domain_name      = "aitbytes.dev"
    zone_id          = "5475201f4fb1dc4797f8246737323f53"  # Cloudflare zone ID for this domain
    image            = "debian-12"
    location         = "fsn1"            # Falkenstein, Germany
    backups          = true              # Enable backups for web server
    delete_protection = false
  }
}
