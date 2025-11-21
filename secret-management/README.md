# Secret Management Plugin Architecture

This document describes the refactored secret management system that supports pluggable sources and authentication methods.

## Overview

The secret management system has been refactored to support:

1. **Pluggable Secret Sources**: Easy addition of new secret sources like S3, Kubernetes, etc.
2. **Pluggable Authentication Methods**: Support for different Vault authentication methods (token, AppRole, etc.)
3. **Per-Secret Vault Configuration**: Ability to override Vault settings for specific secrets
4. **Plugin Registry**: Central registry for managing plugins

## Architecture

### Core Components

- **`core/plugins.py`**: Base plugin interfaces and registry
- **`core/sources.py`**: Built-in secret source plugins
- **`core/auth_methods.py`**: Built-in authentication method plugins
- **`core/secret_processor.py`**: Main processor using plugin architecture
- **`core/plugin_loader.py`**: Dynamic plugin loading utilities

### Plugin Interfaces

#### SecretSource Interface

```python
class SecretSource(ABC):
    @property
    @abstractmethod
    def name(self) -> str:
        """Return the name of this source plugin."""
        pass

    @abstractmethod
    def fetch(self, config: Dict[str, Any], context: Optional[Dict[str, Any]] = None) -> Optional[str]:
        """Fetch a secret value from this source."""
        pass

    @abstractmethod
    def can_provision(self) -> bool:
        """Return True if this source can be provisioned (written back to)."""
        pass
```

#### AuthMethod Interface

```python
class AuthMethod(ABC):
    @property
    @abstractmethod
    def name(self) -> str:
        """Return the name of this auth method plugin."""
        pass

    @abstractmethod
    def authenticate(self, config: Dict[str, Any], vault_config: Dict[str, Any], context: Optional[Dict[str, Any]] = None) -> Optional[str]:
        """Authenticate and return a token."""
        pass
```

## Built-in Plugins

### Secret Sources

1. **`kv-v2`**: Vault KV-v2 secret store
2. **`file`**: Local YAML files
3. **`env`**: Environment variables
4. **`generate`**: Random string generation
5. **`generate_htpasswd`**: Htpasswd file generation

### Authentication Methods

1. **`token`**: Token-based authentication (legacy support)
2. **`approle`**: AppRole-based authentication

## Creating Custom Plugins

### Creating a Custom Secret Source

1. Create a new file in `core/sources/` or an external plugin directory
2. Inherit from `SecretSource`
3. Implement required methods

Example:

```python
from ..plugins import SecretSource

class MyCustomSource(SecretSource):
    @property
    def name(self) -> str:
        return "my_custom"

    def fetch(self, config, context=None):
        # Implementation here
        return "secret_value"

    def can_provision(self) -> bool:
        return False
```

### Creating a Custom Authentication Method

1. Create a new file in `core/auth_methods/` or an external plugin directory
2. Inherit from `AuthMethod`
3. Implement required methods

Example:

```python
from ..plugins import AuthMethod

class MyCustomAuth(AuthMethod):
    @property
    def name(self) -> str:
        return "my_custom_auth"

    def authenticate(self, config, vault_config, context=None):
        # Implementation here
        return "auth_token"
```

## Configuration

### New Configuration Features

#### Multiple Authentication Methods

```yaml
vault:
  url: https://vault.example.com
  auth:
    token:
      sources:
        - source: env
          key: VAULT_TOKEN
    approle:
      role_id:
        - source: env
          key: VAULT_ROLE_ID
      secret_id:
        - source: env
          key: VAULT_SECRET_ID
```

#### Per-Secret Vault Override

```yaml
my_secret:
  - source: kv-v2
    path: standard/path
    key: my_key
  - source: kv-v2
    path: backup/path
    key: my_key
    vault_override:
      url: https://backup-vault.example.com
      auth:
        token:
          sources:
            - source: env
              key: BACKUP_VAULT_TOKEN
```

#### External Plugin Sources

```yaml
# Example S3 source (requires custom plugin)
aws_secret:
  - source: s3
    bucket: my-secrets
    key: secrets.yaml
    secret_key: my_secret_key
```

## Loading External Plugins

### Environment Variables

- `SECRETS_SOURCES_PLUGIN_DIR`: Directory containing source plugin files
- `SECRETS_AUTH_PLUGIN_DIR`: Directory containing auth method plugin files

### Example Plugin Directory Structure

```
my_plugins/
├── sources/
│   ├── s3.py
│   └── kubernetes.py
└── auth_methods/
    ├── aws_iam.py
    └── gcp_iam.py
```

## Migration Guide

### From Legacy Configuration

The new architecture is backward compatible. Existing configurations will continue to work:

```yaml
# Old configuration (still supported)
vault:
  url: https://vault.example.com
  auth:
    token:
      - source: env
        key: VAULT_TOKEN

# New configuration (recommended)
vault:
  url: https://vault.example.com
  auth:
    token:
      sources:
        - source: env
          key: VAULT_TOKEN
```

### Plugin Registration

Built-in plugins are automatically registered. External plugins can be loaded by:

1. Setting environment variables pointing to plugin directories
2. Using the plugin loading functionality in `SecretProcessor`

## Benefits

1. **Extensibility**: Easy to add new secret sources and auth methods
2. **Modularity**: Each plugin is self-contained
3. **Flexibility**: Per-secret configuration overrides
4. **Backward Compatibility**: Existing configurations continue to work
5. **Testing**: Plugins can be tested independently
6. **Community Contributions**: Easy for others to contribute plugins

## Example Use Cases

### S3 Secret Source

Store secrets in AWS S3 for teams already using AWS infrastructure.

### Kubernetes Secret Source

Direct integration with Kubernetes secrets for containerized environments.

### Cloud-Specific Authentication

Support for cloud-specific authentication methods (AWS IAM, GCP IAM, etc.).

### Hybrid Environments

Mix different secret sources and authentication methods in a single configuration.

---

## Original Documentation

This is a standalone secret management module that provides unified secret handling for both Terraform and Ansible.

### Structure

```
secret-management/
├── core/
│   ├── __init__.py
│   ├── plugins.py              # Plugin interfaces and registry
│   ├── sources.py              # Built-in source plugins
│   ├── auth_methods.py         # Built-in auth method plugins
│   ├── secret_processor.py     # Core secret processing logic
│   └── plugin_loader.py        # Dynamic plugin loading
├── integrations/
│   ├── terraform/
│   │   └── get_secrets.py     # Terraform external data source
│   └── ansible/
│       └── custom_secrets.py  # Ansible lookup plugin
├── config/
│   └── secrets.yml            # Central secret configuration
└── README.md
```

### Usage

#### Terraform Integration

Update your `data.tf` to use the new integration script:

```hcl
data "external" "secrets" {
  program = ["python3", "../secret-management/integrations/terraform/get_secrets.py"]

  query = {
    keys = jsonencode([
      "cloudflare_api_token",
      "hcloud_token"
    ])
  }
}
```

#### Ansible Integration

Configure Ansible to use the new lookup plugin by setting the lookup path in `ansible.cfg`:

```ini
[defaults]
lookup_plugins = ../secret-management/integrations/ansible
```

Then use in your playbooks:

```yaml
- name: Use secret
  debug:
    msg: "{{ lookup('custom_secrets', 'cloudflare_api_token') }}"
```

### Environment Variables

- `SECRETS_CONFIG_PATH`: Override path to secrets.yml
- `VAULT_ADDR`: Vault server URL
- `VAULT_TOKEN`: Vault authentication token
- `SECRETS_SOURCES_PLUGIN_DIR`: Directory for source plugins
- `SECRETS_AUTH_PLUGIN_DIR`: Directory for auth method plugins

### Dependencies

- Python 3.7+
- `hvac` (Vault client)
- `PyYAML` (YAML parsing)
- `passlib` (for htpasswd generation, optional)

### Installation

Add to your Python environment:

```bash
pip install hvac PyYAML passlib
```
