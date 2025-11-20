# Ansible Secrets Management

This document outlines the automated and declarative secrets management system used in this Ansible project.

## Overview

The secrets management strategy is built on a simple philosophy:
1.  **Single Source of Truth:** [HashiCorp Vault](https://www.vaultproject.io/) is the central, authoritative repository for all secrets.
2.  **Declarative Configuration:** A single YAML file, `config-ansible/secrets.yml`, defines all secrets, their storage paths in Vault, and their fallback sources.
3.  **Automated Provisioning:** A custom Ansible lookup plugin, `custom_secrets`, handles the logic of fetching, and more importantly, automatically provisioning secrets to Vault.

This system removes the need for complex secret-handling logic within Ansible roles and ensures a consistent, secure, and easy-to-manage process.

## Key Components

- **HashiCorp Vault:** Deployed as a Docker container, it serves as the secure backend for storing all secrets.
- **`config-ansible/secrets.yml`:** This is the "control panel" for secrets. It's where you define what secrets the project needs and where to find them.
- **`custom_secrets` Lookup Plugin:** The engine of the system. This plugin (`config-ansible/lookup_plugins/custom_secrets.py`) contains all the logic for the "check, provision, fetch" workflow.
- **Bootstrap/Temporary Files:**
    - `.secrets`: A **git-ignored** file that is auto-generated when Vault is first initialized. It contains the root token needed to authenticate the system.
    - `.traefik-secrets` (or similar): Temporary, **git-ignored** files used to introduce a new secret into the system for the first time.

## How it Works: The "Check, Provision, Fetch" Workflow

When you request a secret in a playbook using `{{ lookup('custom_secrets', 'my_secret') }}`, the following happens:

1.  **Initialization:** The plugin reads `config-ansible/secrets.yml` to find the configuration for the Vault client and the requested secret.
2.  **Authentication:** It authenticates with Vault using the token sources defined in the `vault.auth` block (checking for an environment variable first, then the `.secrets` file).
3.  **Source Iteration:** It iterates through the list of `sources` for `my_secret` in the order they are defined.
4.  **Fetch:** It attempts to fetch the secret from each source. The first source that returns a value "wins".
5.  **Provisioning (The Magic):** If the secret was found in a source that is not Vault (e.g., from an `env` variable or a `file`), the plugin automatically writes that secret's value back into the higher-priority `kv-v2` Vault source(s) defined in the chain. This ensures that after the first run, the secret is permanently stored in Vault.

## How to Use

### Prerequisites

1.  **Install Python Libraries:** The lookup plugin requires `hvac` and `passlib`.
    ```bash
    pip install hvac passlib
    ```
2.  **Vault Bootstrap:** Ensure Vault is running and the `.secrets` file (containing `vault_root_token`) exists. If not, running the `vault` role will initialize it and create this file.

### Adding a New Secret

Let's say you need to add a new secret, `my_api_key`.

**Step 1: Define the Secret in `secrets.yml`**

Open `config-ansible/secrets.yml` and add a definition for your secret. The best practice is to define the Vault (`kv-v2`) source first, followed by a fallback like `file` or `env`.

```yaml
# config-ansible/secrets.yml

my_api_key:
  - source: kv-v2
    path: my-app/config
    key: api_key
  - source: file
    path: "{{ playbook_dir }}/.my-app-secrets"
    key: my_api_key
```

**Step 2: Create the Temporary Secret File**

Since the secret doesn't exist in Vault yet, you need to provide it via the fallback source. Create the file `.my-app-secrets` (and add it to `.gitignore`!).

```yaml
# .my-app-secrets
my_api_key: "some_super_secret_value"
```

**Step 3: Use the Secret in Your Role**

In your Ansible task, simply look up the secret by its key.

```yaml
- name: Configure my app
  ansible.builtin.template:
    src: my_app_config.j2
    dest: /etc/my_app/config.conf
  vars:
    # The lookup plugin handles everything
    api_key_from_vault: "{{ lookup('custom_secrets', 'my_api_key') }}"
```

**Step 4: Run the Playbook**

The first time you run the playbook:
- The plugin will fail to find `my_api_key` in Vault.
- It will check the next source (`file`) and find the value in `.my-app-secrets`.
- It will then automatically **provision** this value to Vault at the path `my-app/config` with the key `api_key`.
- The value is returned to your task.

On all subsequent runs, the plugin will find the secret directly in Vault on the first try. You can now safely delete the `.my-app-secrets` file.

### Debugging

The plugin has built-in logging. To see what it's doing, use Ansible's verbosity flags:
- `-v`: Shows key events, like which source a secret was found in and when provisioning occurs.
- `-vv`: Shows the full decision process, including which sources are checked and skipped.
- `-vvv`: Shows detailed debug info, like the exact paths and keys being used.

## Configuration File Reference (`secrets.yml`)

```yaml
# --- Vault Client Configuration ---
# This block is used by the plugin to configure its own Vault client.
vault:
  url: http://127.0.0.1:8200
  auth:
    token:
      # The plugin tries these sources in order to find the Vault token.
      - source: env
        key: VAULT_TOKEN
      - source: file
        path: "{{ playbook_dir }}/.secrets"
        key: vault_root_token

# --- Secret Definitions ---
# Each top-level key is a secret you can look up.
# The sources are tried in order from top to bottom.

# Example 1: Standard pattern (Vault -> File)
tailscale_authkey:
  - source: kv-v2
    path: blithe/config-ansible/roles/traefik/defaults
    key: tailscale_authkey
  - source: file
    path: "{{ playbook_dir }}/.traefik-secrets"
    key: tailscale_authkey

# Example 2: Highest priority from an Environment Variable
cloudflare_api_token:
  - source: env
    key: CLOUDFLARE_API_TOKEN
  - source: kv-v2
    path: cloudflare/aitbytes.fyi
    key: api_token_old
  - source: file
    path: "{{ playbook_dir }}/.traefik-secrets"
    key: cloudflare_api_token

# Example 3: Auto-generation of a password
traefik_dashboard_users:
  - source: kv-v2
    path: blithe/docker/traefik
    key: traefik_dashboard_users
  - source: file
    path: "{{ playbook_dir }}/.traefik-secrets"
    key: traefik_dashboard_users
  - source: generate_htpasswd # Special generator for htpasswd format
    username: "{{ traefik_admin_user }}" # Can template in Ansible vars
    password_length: 16

# Example 4: Simple random string generation
my_database_password:
  - source: kv-v2
    path: my-app/database
    key: password
  - source: generate
    length: 24 # Optional, defaults to 16
```
