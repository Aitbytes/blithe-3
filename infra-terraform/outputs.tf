# It is necessary to provide the account with a password
# to avoid it being lock, and ansible being becoming 
# unable to connect via ssh 
# https://unix.stackexchange.com/questions/193066/how-to-unlock-account-for-public-key-ssh-authorization-but-not-for-password-aut 

output "admin_password" {
  value       = random_password.admin_password.result
  sensitive   = true
  description = "Generated admin password (sensitive)"
}

output "server_info" {
  value = {
    for key, server in hcloud_server.nodes : key => {
      name        = server.name
      ipv4_address = server.ipv4_address
      ipv6_address = server.ipv6_address
      server_type = server.server_type
      location    = server.location
      image       = server.image
      domain_name = var.servers[key].domain_name
    }
  }
  description = "Detailed information about all created servers"
}

output "external_ips" {
  value = {
    for key, server in hcloud_server.nodes : key => server.ipv4_address
  }
  description = "External IP addresses of the created servers"
}

output "dns_records" {
  value = {
    for key, record in cloudflare_dns_record.server_dns : key => {
      domain_name = record.name
      ip_address  = record.content
      type        = record.type
      ttl         = record.ttl
    }
  }
  description = "DNS records created for servers"
}