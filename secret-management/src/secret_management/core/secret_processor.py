# Secret Management - Core Module

import os
import hvac
from typing import Dict, Any, Optional

# Import the new modular components
from secret_management.core.plugin_manager import PluginManager
from secret_management.core.config import Config
from secret_management.core.authenticator import Authenticator
from secret_management.core.secret_fetcher import SecretFetcher
from secret_management.core.provisioner import Provisioner
from secret_management.core.exceptions import SecretNotFoundError, AuthenticationError


class SecretProcessor:
    """
    Orchestrates secret management operations using modular components.
    
    This class coordinates between configuration, authentication, secret fetching,
    and provisioning while maintaining backward compatibility with existing code.
    """
    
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
        
        # Initialize modular components
        self.plugin_manager = PluginManager()
        self.config = Config()
        self.authenticator = Authenticator(self.plugin_manager, self._log)
        self.secret_fetcher = None  # Initialized after config load
        self.provisioner = Provisioner(self.plugin_manager, self._log)
        
        # Configuration and state
        self.vault_config = None
        self.secrets_config = None
        self.vault_addr = None
        self.vault_token = None
        self.vault_client = None
        
        # Setup
        self._setup()
    
    def _setup(self):
        """Initialize all components and load configuration."""
        # Register built-in plugins
        self.plugin_manager.register_builtin_plugins()
        
        # Load external plugins if configured
        self._load_external_plugins()
        
        # Load configuration
        self._load_secrets_config()
        
        # Initialize vault client
        self._init_vault_client()
        
        # Initialize secret fetcher with vault client
        if self.vault_client:
            self.secret_fetcher = SecretFetcher(
                self.plugin_manager, 
                self.vault_client, 
                self.vault_addr, 
                self._log
            )
            self.secret_fetcher.set_authenticator(self.authenticator)
    
    def _load_external_plugins(self):
        """Load external plugins from configured directories."""
        sources_dir = os.environ.get('SECRETS_SOURCES_PLUGIN_DIR')
        auth_dir = os.environ.get('SECRETS_AUTH_PLUGIN_DIR')
        self.plugin_manager.load_external_plugins(sources_dir, auth_dir)
    
    def _load_secrets_config(self):
        """Load secrets configuration from file."""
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
    
    def _init_vault_client(self):
        """Initialize Vault client using authenticator."""
        self.vault_addr = (self.vault_config.get('url') if self.vault_config else None) or \
                         os.environ.get('VAULT_ADDR', 'http://127.0.0.1:8200')
        
        try:
            self.vault_token = self.authenticator.get_vault_token(self.vault_config)
        except AuthenticationError as e:
            self._log(f"Vault authentication failed: {e}")
            self.vault_client = None
            return
        
        if not self.vault_token:
            self._log("VAULT_TOKEN is not set or provided, and could not be found via config. Cannot authenticate with Vault.")
            self.vault_client = None
            return
        
        self.vault_client = self.authenticator.create_vault_client(self.vault_addr, self.vault_token)
    
    def get_secret(self, secret_key: str, provision: bool = True) -> str:
        """
        Get a secret value, trying all configured sources in order.
        
        Args:
            secret_key: Name of the secret to retrieve
            provision: Whether to provision found secrets back to Vault
            
        Returns:
            The secret value
            
        Raises:
            KeyError: If secret not defined in configuration
            SecretNotFoundError: If secret not found in any source
        """
        if not self.secrets_config or secret_key not in self.secrets_config:
            raise KeyError(f"Secret '{secret_key}' not defined in secrets.yml")
        
        if not self.secret_fetcher:
            raise RuntimeError("Secret fetcher not initialized. Vault client may not be available.")
        
        sources = self.secrets_config[secret_key]
        
        try:
            value, provisioning_details = self.secret_fetcher.fetch_secret(
                secret_key, sources, self.templar, provision
            )
            
            # Provision to Vault if enabled and applicable
            if provision and provisioning_details:
                self.provisioner.provision_to_vault(
                    secret_key,
                    provisioning_details['value'],
                    sources,
                    provisioning_details['found_at_index'],
                    self.vault_client,
                    self.templar
                )
            
            return value
            
        except SecretNotFoundError:
            raise
        except Exception as e:
            raise RuntimeError(f"Failed to get secret '{secret_key}': {e}")
    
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