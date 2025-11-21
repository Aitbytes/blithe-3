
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

# Create Hetzner Cloud servers using map
resource "hcloud_server" "nodes" {
  for_each = var.servers
  name     = "${var.node_prefix}-${each.key}"
  server_type = each.value.server_type
  image       = each.value.image
  backups     = each.value.backups
  delete_protection = each.value.delete_protection
  rebuild_protection = each.value.delete_protection
  location    = each.value.location
  ssh_keys    = [hcloud_ssh_key.main.id]
  lifecycle {
    create_before_destroy = false
    ignore_changes = [
      user_data,
      ssh_keys,
    ]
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

# Create DNS records for servers with domain names
resource "cloudflare_dns_record" "server_dns" {
  for_each = {
    for key, server in var.servers : key => server
    if server.domain_name != ""
  }
  zone_id = each.value.zone_id != null ? each.value.zone_id : var.cloudflare_zone_id
  content = hcloud_server.nodes[each.key].ipv4_address
  name    = each.value.domain_name
  proxied = false
  ttl     = 3600
  type    = "A"
  lifecycle {
    create_before_destroy = true
  }
}

# Create wildcard DNS records for servers with domain names
resource "cloudflare_dns_record" "server_wildcard_dns" {
  for_each = {
    for key, server in var.servers : key => server
    if server.domain_name != ""
  }
  zone_id = each.value.zone_id != null ? each.value.zone_id : var.cloudflare_zone_id
  content = hcloud_server.nodes[each.key].ipv4_address
  name    = "*.${each.value.domain_name}"
  proxied = false
  ttl     = 1
  type    = "A"
  lifecycle {
    create_before_destroy = true
  }
}
