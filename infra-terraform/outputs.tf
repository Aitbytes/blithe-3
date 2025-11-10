# It is necessary to provide the account with a password
# to avoid it being lock, and ansible being becoming 
# unable to connect via ssh 
# https://unix.stackexchange.com/questions/193066/how-to-unlock-account-for-public-key-ssh-authorization-but-not-for-password-aut 

output "admin_password" {
  value       = random_password.admin_password.result
  sensitive   = true
  description = "Generated admin password (sensitive)"
}

output "external_ips" {
  value = {
    for i in range(var.node_count) :
    "${random_id.node_prefix.hex}-${formatdate("MMDDHHmm", time_static.creation_time.rfc3339)}-${i + 1}" => hcloud_server.nodes[i].ipv4_address
  }
  description = "External IP addresses of the created servers"
}