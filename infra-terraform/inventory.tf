resource "local_file" "ansible_inventory" {
  content = templatefile("${path.module}/inventory.tftpl",
    {
      nodes = {
        for key, server in hcloud_server.nodes : server.name => {
          external_ip    = server.ipv4_address
          admin_username = var.admin_username
          server_key     = key
          domain_name    = var.servers[key].domain_name
        }
      }
    }
  )
  filename = "../config-ansible/inventory.yml"
}
