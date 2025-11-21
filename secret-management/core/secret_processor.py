# Secret Management - Core Module

import os
import sys
import importlib.util
import hvac
from typing import Dict, Any, Optional

# Import the plugin system
from plugins import registry
from sources import VaultKvV2Source, FileSource, EnvironmentSource, GenerateSource, GenerateHtpasswdSource
from auth_methods import TokenAuthMethod, AppRoleAuthMethod


class SecretProcessor:
    def __init__(self, config_path=None, templar=None, display=None):
        """
        Initialize the SecretProcessor.
        
        Args:
            config_path: Path to the secrets.yml configuration file
            templar: Ansible templar object (optional)
            display: Ansible display object for logging (optional)
        """
        self.config_path = config_path
        self.templar = templar
        self.display = display

        self.vault_config = None
        self.secrets_config = None
        self.vault_addr = None
        self.vault_token = None
        self.vault_client = None

        # Register built-in plugins
        self._register_builtin_plugins()
        
        # Load external plugins if configured
        self._load_external_plugins()
        
        self._load_secrets_config()
        self._init_vault_client()

    def _register_builtin_plugins(self):
        """Register built-in source and auth method plugins."""
        # Register source plugins
        registry.register_source(VaultKvV2Source())
        registry.register_source(FileSource())
        registry.register_source(EnvironmentSource())
        registry.register_source(GenerateSource())
        registry.register_source(GenerateHtpasswdSource())
        
        # Register auth method plugins
        registry.register_auth_method(TokenAuthMethod())
        registry.register_auth_method(AppRoleAuthMethod())

    def _load_external_plugins(self):
        """Load external plugins from configured directories."""
        # Check for plugin directories in environment or config
        sources_dir = os.environ.get('SECRETS_SOURCES_PLUGIN_DIR')
        auth_dir = os.environ.get('SECRETS_AUTH_PLUGIN_DIR')
        
        if sources_dir and os.path.isdir(sources_dir):
            self._load_source_plugins_from_directory(sources_dir)
        
        if auth_dir and os.path.isdir(auth_dir):
            self._load_auth_method_plugins_from_directory(auth_dir)

    def _load_source_plugins_from_directory(self, directory: str):
        """Load all source plugins from a directory."""
        if not os.path.isdir(directory):
            return
        
        for filename in os.listdir(directory):
            if filename.endswith('.py') and not filename.startswith('_'):
                module_name = filename[:-3]
                try:
                    # Import the module
                    spec = importlib.util.spec_from_file_location(
                        module_name, 
                        os.path.join(directory, filename)
                    )
                    if spec is None or spec.loader is None:
                        continue
                    module = importlib.util.module_from_spec(spec)
                    spec.loader.exec_module(module)
                    
                    # Find all SecretSource subclasses in the module
                    for name, obj in vars(module).items():
                        if (isinstance(obj, type) and 
                            hasattr(obj, '__bases__') and
                            any(base.__name__ == 'SecretSource' for base in obj.__bases__) and 
                            obj.__name__ != 'SecretSource'):
                            try:
                                registry.register_source(obj())
                            except Exception as e:
                                self._log(f"Failed to register source plugin {obj.__name__}: {e}")
                            
                except Exception as e:
                    self._log(f"Failed to load plugin from {filename}: {e}")

    def _load_auth_method_plugins_from_directory(self, directory: str):
        """Load all auth method plugins from a directory."""
        if not os.path.isdir(directory):
            return
        
        for filename in os.listdir(directory):
            if filename.endswith('.py') and not filename.startswith('_'):
                module_name = filename[:-3]
                try:
                    # Import the module
                    spec = importlib.util.spec_from_file_location(
                        module_name, 
                        os.path.join(directory, filename)
                    )
                    if spec is None or spec.loader is None:
                        continue
                    module = importlib.util.module_from_spec(spec)
                    spec.loader.exec_module(module)
                    
                    # Find all AuthMethod subclasses in the module
                    for name, obj in vars(module).items():
                        if (isinstance(obj, type) and 
                            hasattr(obj, '__bases__') and
                            any(base.__name__ == 'AuthMethod' for base in obj.__bases__) and 
                            obj.__name__ != 'AuthMethod'):
                            try:
                                registry.register_auth_method(obj())
                            except Exception as e:
                                self._log(f"Failed to register auth method plugin {obj.__name__}: {e}")
                            
                except Exception as e:
                    self._log(f"Failed to load plugin from {filename}: {e}")

    def _log(self, msg, level='vvv'):
        """A simple logging wrapper."""
        if self.display:
            if level == 'vvv':
                self.display.vvv(msg)
            elif level == 'vv':
                self.display.vv(msg)
            else:
                self.display.display(msg)
        else:
            # Simple print for non-Ansible contexts
            # print(msg)
            pass

    def _load_secrets_config(self):
        if not self.config_path:
            raise ValueError("config_path must be provided to load secrets configuration.")
            
        try:
            with open(self.config_path, 'r') as f:
                content = f.read()
                # If a templar is available (from Ansible), use it.
                if self.templar:
                    content = self.templar.template(content)
                
                import yaml
                full_config = yaml.safe_load(content)
                self.vault_config = full_config.pop('vault', {})
                self.secrets_config = full_config

        except FileNotFoundError:
            raise FileNotFoundError(f"Secrets configuration file not found at {self.config_path}")
        except Exception as e:
            raise RuntimeError(f"Failed to load or parse secrets configuration file: {e}")

    def _get_vault_token(self):
        """Gets the Vault token using configured authentication methods."""
        auth_config = self.vault_config.get('auth', {})
        
        # Try each configured authentication method
        for auth_method_name, method_config in auth_config.items():
            auth_method = registry.get_auth_method(auth_method_name)
            if auth_method:
                self._log(f"Attempting authentication using method: {auth_method_name}")
                
                context = {
                    'logger': self._log
                }
                
                try:
                    token = auth_method.authenticate(method_config, self.vault_config, context)
                    if token:
                        return token
                except Exception as e:
                    self._log(f"Authentication method {auth_method_name} failed: {e}")
                    continue
        
        # Fallback to direct VAULT_TOKEN env var
        fallback_token = os.environ.get('VAULT_TOKEN')
        if fallback_token:
            self._log("Using fallback VAULT_TOKEN environment variable")
            return fallback_token
        
        raise ValueError("No authentication method succeeded and VAULT_TOKEN not set")

    def _init_vault_client(self):
        self.vault_addr = self.vault_config.get('url') or os.environ.get('VAULT_ADDR', 'http://127.0.0.1:8200')
        
        try:
            self.vault_token = self._get_vault_token()
        except ValueError as e:
            raise ValueError(f"Vault authentication failed: {e}")

        if not self.vault_token:
            raise ValueError("VAULT_TOKEN is not set or provided, and could not be found via config. Cannot authenticate with Vault.")
        
        try:
            self.vault_client = hvac.Client(url=self.vault_addr, token=self.vault_token)
            if not self.vault_client.is_authenticated():
                raise ConnectionError(
                    f"Vault authentication failed.\n"
                    f"Vault URL: {self.vault_addr}\n"
                    f"Token source: Configured authentication methods or VAULT_TOKEN environment variable\n"
                    f"Please verify the Vault URL is accessible and the token is valid and has proper permissions."
                )
        except Exception as e:
            raise ConnectionError(
                f"Failed to initialize Vault client.\n"
                f"Vault URL: {self.vault_addr}\n"
                f"Error: {e}\n"
                f"Please verify the Vault server is accessible and the network connection is working."
            )

    def get_secret(self, secret_key, provision=True):
        if secret_key not in self.secrets_config:
            raise KeyError(f"Secret '{secret_key}' not defined in secrets.yml")

        sources = self.secrets_config[secret_key]
        found_value = None
        provisioning_details = None
        checked_sources = []

        for i, source_config in enumerate(sources):
            source_type = source_config['source']
            self._log(f"Checking source type: {source_type} for secret: {secret_key}")

            source_plugin = registry.get_source(source_type)
            if not source_plugin:
                raise ValueError(f"Unknown source type '{source_type}' for secret '{secret_key}'")

            # Check if this source has vault override configuration
            vault_override = source_config.get('vault_override')
            if vault_override and source_type == 'kv-v2':
                context = self._create_context_with_vault_override(vault_override)
            else:
                context = self._create_default_context()

            value = source_plugin.fetch(source_config, context)
            source_desc = f"{source_type} source"
            
            if value is not None:
                found_value = value
                if source_type != 'kv-v2':
                    provisioning_details = {'value': value, 'found_at_index': i, 'config': source_config}
                break
            
            checked_sources.append(f"  {i+1}. {source_desc}")
        
        if found_value is None:
            sources_str = "\n".join(checked_sources)
            raise ValueError(
                f"Could not find or generate a value for secret '{secret_key}' from any source.\n"
                f"Checked the following sources in order:\n{sources_str}\n"
                f"Please ensure at least one source contains the required secret."
            )

        if provision and provisioning_details:
            self._provision_to_vault(secret_key, provisioning_details['value'], sources, provisioning_details['found_at_index'])

        return found_value

    def _create_default_context(self):
        """Create default context for source plugins."""
        return {
            'vault_client': self.vault_client,
            'logger': self._log,
            'templar': self.templar
        }

    def _create_context_with_vault_override(self, vault_override):
        """Create context with overridden vault configuration."""
        # Create a new vault client with overridden configuration
        override_addr = vault_override.get('url', self.vault_addr)
        override_token = self._get_override_token(vault_override)
        
        if not override_token:
            raise ValueError(f"Vault override configured but no token available")
        
        override_client = hvac.Client(url=override_addr, token=override_token)
        if not override_client.is_authenticated():
            raise ConnectionError(f"Vault authentication failed for override at {override_addr}")
        
        return {
            'vault_client': override_client,
            'logger': self._log,
            'templar': self.templar
        }

    def _get_override_token(self, vault_override):
        """Get token for vault override configuration."""
        # Check if token is directly provided in override
        if 'token' in vault_override:
            return vault_override['token']
        
        # Check if override has its own auth configuration
        if 'auth' in vault_override:
            auth_config = vault_override['auth']
            for auth_method_name, method_config in auth_config.items():
                auth_method = registry.get_auth_method(auth_method_name)
                if auth_method:
                    context = {'logger': self._log}
                    try:
                        token = auth_method.authenticate(method_config, vault_override, context)
                        if token:
                            return token
                    except Exception:
                        continue
        
        # Fallback to main token
        return self.vault_token

    def _provision_to_vault(self, secret_key, value, sources, found_at_index):
        self._log(f"Provisioning secret '{secret_key}' back to Vault.")
        for i in range(found_at_index):
            source_config = sources[i]
            if source_config['source'] == 'kv-v2':
                vault_source = registry.get_source('kv-v2')
                if vault_source:
                    context = self._create_default_context()
                    success = vault_source.provision(source_config, value, context)
                    if not success:
                        raise RuntimeError(f"Failed to provision secret to Vault at path '{source_config['path']}'")
                    break