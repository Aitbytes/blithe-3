provider "hcloud" {
  token = data.external.secrets.result.hcloud_token
}

provider "cloudflare" {
  api_token = data.external.secrets.result.cloudflare_api_token
}

provider "vault" {
  # This provider is required by the 'vault_generic_secret' data source,
  # which is used by our external script's underlying logic.
  # The script authenticates using environment variables (VAULT_ADDR, VAULT_TOKEN),
  # so this block can be left empty.
}
