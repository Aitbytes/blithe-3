resource "local_file" "ansible_inventory" {
  content  = templatefile("${path.module}/inventory.tftpl",
    {
      nodes = {
        for server in hcloud_server.nodes : server.name => {
          external_ip    = server.ipv4_address
          admin_username = var.admin_username
        }
      }
    }
  )
  filename = "../config-ansible/inventory.yml"
}
