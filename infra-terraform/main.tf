
resource "hcloud_ssh_key" "main" {
  name       = "my-ssh-key"
  public_key = file("~/.ssh/id_rsa.pub")
}

# Generate random prefix
resource "random_id" "node_prefix" {
  byte_length = 4
  prefix      = "${var.node_prefix}-"
}

# Generate timestamp for unique naming
resource "time_static" "creation_time" {}

# Generate random password for admin user
resource "random_password" "admin_password" {
  length           = 16
  special          = true
  override_special = "!#$%&*()-_=+[]{}<>:?"
}

# Create Hetzner Cloud servers
resource "hcloud_server" "nodes" {
  count             = var.node_count
  name              = "${var.node_prefix}-main"
  server_type       = var.server_type
  image             = var.image
  backups           = false
  delete_protection = false
  location          = "nbg1"
  ssh_keys          = [hcloud_ssh_key.main.id]
  lifecycle {
    create_before_destroy = false
  }

  user_data = <<-EOF
    #cloud-config
    users:
      - name: ${var.admin_username}
        groups: sudo
        shell: /bin/bash
        sudo: ['ALL=(ALL) NOPASSWD:ALL']
        passwd: ${random_password.admin_password.result}
        ssh_authorized_keys:
          - ${file("~/.ssh/id_rsa.pub")}
    EOF
}

resource "cloudflare_dns_record" "main_dns_record" {
  zone_id = var.cloudflare_zone_id
  # comment = "Domain verification record"
  content = hcloud_server.nodes[0].ipv4_address # Assuming you want to use the first node's IP
  name    = var.cloudflare_record_name
  proxied = false
  ttl     = 3600
  type    = "A"
  lifecycle {
    create_before_destroy = true
  }
}

resource "cloudflare_dns_record" "wildcard_subdomain" {
  zone_id = var.cloudflare_zone_id
  content = hcloud_server.nodes[0].ipv4_address
  name    = "*"
  proxied = false
  ttl     = 1
  type    = "A"
  lifecycle {
    create_before_destroy = true
  }
}
