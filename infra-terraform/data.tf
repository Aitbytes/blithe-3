# /home/a8taleb/Infra/blithe-3/infra-terraform/data.tf

# This data source executes the get_secrets.py script to fetch secrets
# based on the definitions in the shared secrets.yml file.
# This allows Terraform to reuse the same secret definitions as Ansible.
data "external" "secrets" {
  program = ["python3", "${path.module}/../secret-management/src/secret_management/integrations/terraform/get_secrets.py"]

  # The query passes the list of secret keys we need for our Terraform config.
  query = {
    keys = jsonencode([
      "cloudflare_api_token",
      "hcloud_token"
    ])
  }
}
