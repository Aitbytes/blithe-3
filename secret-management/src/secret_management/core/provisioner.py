"""
Secret provisioning logic for secret-management module.

Handles provisioning secrets back to Vault storage.
"""

from typing import Dict, Any, List
from secret_management.core.exceptions import ProvisionError


class Provisioner:
    """Handles provisioning secrets back to Vault storage."""
    
    def __init__(self, plugin_manager, logger=None):
        """
        Initialize the Provisioner.
        
        Args:
            plugin_manager: PluginManager instance for accessing source plugins
            logger: Optional logger function for logging messages
        """
        self.plugin_manager = plugin_manager
        self.logger = logger or self._default_logger
    
    @staticmethod
    def _default_logger(msg):
        """Default no-op logger."""
        pass
    
    def provision_to_vault(self, secret_key: str, value: str, 
                          sources: List[Dict[str, Any]], 
                          found_at_index: int,
                          vault_client, templar=None) -> bool:
        """
        Provision a secret value back to Vault.
        
        Args:
            secret_key: Name of the secret
            value: Secret value to provision
            sources: List of source configurations
            found_at_index: Index where secret was found
            vault_client: Vault client for provisioning
            templar: Optional templar object
            
        Returns:
            True if provisioning succeeded
            
        Raises:
            ProvisionError: If provisioning fails
        """
        self.logger(f"Provisioning secret '{secret_key}' back to Vault.")
        
        for i in range(found_at_index):
            source_config = sources[i]
            if source_config['source'] == 'kv-v2':
                vault_source = self.plugin_manager.registry.get_source('kv-v2')
                if vault_source:
                    context = {
                        'vault_client': vault_client,
                        'logger': self.logger,
                        'templar': templar
                    }
                    success = vault_source.provision(source_config, value, context)
                    if not success:
                        raise ProvisionError(
                            f"Failed to provision secret to Vault at path '{source_config['path']}'"
                        )
                    return True
        
        return False