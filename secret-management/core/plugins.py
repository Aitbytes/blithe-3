from abc import ABC, abstractmethod
from typing import Any, Dict, Optional, List


class SecretSource(ABC):
    """Base class for secret source plugins."""
    
    @property
    @abstractmethod
    def name(self) -> str:
        """Return the name of this source plugin."""
        pass
    
    @abstractmethod
    def fetch(self, config: Dict[str, Any], context: Optional[Dict[str, Any]] = None) -> Optional[str]:
        """
        Fetch a secret value from this source.
        
        Args:
            config: Configuration dictionary for this source
            context: Optional context information (e.g., vault client, logger)
            
        Returns:
            The secret value if found, None otherwise
        """
        pass
    
    @abstractmethod
    def can_provision(self) -> bool:
        """Return True if this source can be provisioned (written back to)."""
        pass
    
    def provision(self, config: Dict[str, Any], value: str, context: Optional[Dict[str, Any]] = None) -> bool:
        """
        Provision a secret value back to this source.
        
        Args:
            config: Configuration dictionary for this source
            value: The secret value to provision
            context: Optional context information
            
        Returns:
            True if provisioning succeeded, False otherwise
        """
        if not self.can_provision():
            return False
        return self._do_provision(config, value, context)
    
    def _do_provision(self, config: Dict[str, Any], value: str, context: Optional[Dict[str, Any]] = None) -> bool:
        """Override this method to implement provisioning logic."""
        return False


class AuthMethod(ABC):
    """Base class for authentication method plugins."""
    
    @property
    @abstractmethod
    def name(self) -> str:
        """Return the name of this auth method plugin."""
        pass
    
    @abstractmethod
    def authenticate(self, config: Dict[str, Any], vault_config: Dict[str, Any], context: Optional[Dict[str, Any]] = None) -> Optional[str]:
        """
        Authenticate and return a token.
        
        Args:
            config: Configuration dictionary for this auth method
            vault_config: General vault configuration
            context: Optional context information (e.g., logger)
            
        Returns:
            Authentication token if successful, None otherwise
        """
        pass


class PluginRegistry:
    """Registry for managing plugins."""
    
    def __init__(self):
        self._sources: Dict[str, SecretSource] = {}
        self._auth_methods: Dict[str, AuthMethod] = {}
    
    def register_source(self, source: SecretSource):
        """Register a secret source plugin."""
        self._sources[source.name] = source
    
    def register_auth_method(self, auth_method: AuthMethod):
        """Register an authentication method plugin."""
        self._auth_methods[auth_method.name] = auth_method
    
    def get_source(self, name: str) -> Optional[SecretSource]:
        """Get a registered secret source plugin."""
        return self._sources.get(name)
    
    def get_auth_method(self, name: str) -> Optional[AuthMethod]:
        """Get a registered authentication method plugin."""
        return self._auth_methods.get(name)
    
    def list_sources(self) -> List[str]:
        """List all registered source plugin names."""
        return list(self._sources.keys())
    
    def list_auth_methods(self) -> List[str]:
        """List all registered auth method plugin names."""
        return list(self._auth_methods.keys())


# Global plugin registry instance
registry = PluginRegistry()