"""
Vault authentication management for secret-management module.

Handles authentication using various auth methods and token management.
"""

import os
from typing import Dict, Any, Optional
import hvac
from secret_management.core.exceptions import AuthenticationError


class Authenticator:
    """Manages Vault authentication using configured auth methods."""
    
    def __init__(self, plugin_manager, logger=None):
        """
        Initialize the Authenticator.
        
        Args:
            plugin_manager: PluginManager instance for accessing auth methods
            logger: Optional logger function for logging messages
        """
        self.plugin_manager = plugin_manager
        self.logger = logger or self._default_logger
        self.vault_addr = None
        self.vault_token = None
        self.vault_client = None
    
    @staticmethod
    def _default_logger(msg):
        """Default no-op logger."""
        pass
    
    def get_vault_token(self, vault_config: Dict[str, Any]) -> str:
        """
        Get Vault token using configured authentication methods.
        
        Args:
            vault_config: Vault configuration dictionary
            
        Returns:
            Authentication token
            
        Raises:
            AuthenticationError: If no authentication method succeeds
        """
        if not vault_config:
            raise AuthenticationError("Vault configuration not available")
        
        auth_config = vault_config.get('auth', {})
        
        # Try each configured authentication method
        for auth_method_name, method_config in auth_config.items():
            auth_method = self.plugin_manager.registry.get_auth_method(auth_method_name)
            if auth_method:
                self.logger(f"Attempting authentication using method: {auth_method_name}")
                
                context = {
                    'logger': self.logger
                }
                
                try:
                    token = auth_method.authenticate(method_config, vault_config, context)
                    if token:
                        return token
                except Exception as e:
                    self.logger(f"Authentication method {auth_method_name} failed: {e}")
                    continue
        
        # Fallback to direct VAULT_TOKEN env var
        fallback_token = os.environ.get('VAULT_TOKEN')
        if fallback_token:
            self.logger("Using fallback VAULT_TOKEN environment variable")
            return fallback_token
        
        raise AuthenticationError("No authentication method succeeded and VAULT_TOKEN not set")
    
    def get_override_token(self, vault_override: Dict[str, Any], main_token: Optional[str] = None) -> Optional[str]:
        """
        Get token for vault override configuration.
        
        Args:
            vault_override: Override configuration dictionary
            main_token: Main vault token for fallback
            
        Returns:
            Token if available, None otherwise
        """
        # Check if token is directly provided in override
        if 'token' in vault_override:
            return vault_override['token']
        
        # Check if override has its own auth configuration
        if 'auth' in vault_override:
            auth_config = vault_override['auth']
            for auth_method_name, method_config in auth_config.items():
                auth_method = self.plugin_manager.registry.get_auth_method(auth_method_name)
                if auth_method:
                    context = {'logger': self.logger}
                    try:
                        token = auth_method.authenticate(method_config, vault_override, context)
                        if token:
                            return token
                    except Exception:
                        continue
        
        # Fallback to main token
        return main_token
    
    def create_vault_client(self, vault_addr: str, token: str) -> Optional[hvac.Client]:
        """
        Create and authenticate a Vault client.
        
        Args:
            vault_addr: Vault server URL
            token: Authentication token
            
        Returns:
            Authenticated Vault client or None if authentication fails
        """
        try:
            client = hvac.Client(url=vault_addr, token=token)
            if not client.is_authenticated():
                self.logger(
                    f"Vault authentication failed.\n"
                    f"Vault URL: {vault_addr}\n"
                    f"Token source: Configured authentication methods or VAULT_TOKEN environment variable\n"
                    f"Please verify the Vault URL is accessible and the token is valid and has proper permissions."
                )
                return None
            return client
        except Exception as e:
            self.logger(
                f"Failed to initialize Vault client.\n"
                f"Vault URL: {vault_addr}\n"
                f"Error: {e}\n"
                f"Please verify the Vault server is accessible and the network connection is working."
            )
            return None
    
    def create_context_with_vault_override(self, vault_override: Dict[str, Any], 
                                         main_addr: str, main_token: str,
                                         templar=None) -> Optional[Dict[str, Any]]:
        """
        Create context with overridden vault configuration.
        
        Args:
            vault_override: Override configuration dictionary
            main_addr: Main vault address for fallback
            main_token: Main vault token for fallback
            templar: Optional templar object
            
        Returns:
            Context dictionary with override vault client, or None if failed
        """
        # Create a new vault client with overridden configuration
        override_addr = vault_override.get('url', main_addr)
        override_token = self.get_override_token(vault_override, main_token)
        
        if not override_token:
            self.logger(f"Vault override configured but no token available")
            return None
        
        override_client = self.create_vault_client(override_addr, override_token)
        if not override_client:
            return None
        
        return {
            'vault_client': override_client,
            'logger': self.logger,
            'templar': templar
        }
    
    def create_default_context(self, vault_client, templar=None) -> Dict[str, Any]:
        """
        Create default context for source plugins.
        
        Args:
            vault_client: Vault client instance
            templar: Optional templar object
            
        Returns:
            Context dictionary
        """
        return {
            'vault_client': vault_client,
            'logger': self.logger,
            'templar': templar
        }