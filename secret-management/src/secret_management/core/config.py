"""
Configuration management for secret-management module.

Handles loading, validation, and path resolution for secrets configuration.
"""

import os
import yaml
from pathlib import Path
from typing import Dict, Any, Optional
from secret_management.core.exceptions import ConfigurationError


class Config:
    """Centralized configuration management."""
    
    def __init__(self, project_root: Optional[Path] = None):
        """
        Initialize configuration manager.
        
        Args:
            project_root: Path to project root. If None, auto-detects from current file.
        """
        self.project_root = project_root or self._find_project_root()
        self._vault_config: Optional[Dict[str, Any]] = None
        self._secrets_config: Optional[Dict[str, Any]] = None
    
    @staticmethod
    def _find_project_root() -> Path:
        """Auto-detect project root from current file location."""
        current_file = Path(__file__).resolve()
        return current_file.parent.parent.parent.parent
    
    def load_secrets_config(self, config_path: Path) -> Dict[str, Any]:
        """
        Load secrets configuration from YAML file.
        
        Args:
            config_path: Path to secrets.yml file
            
        Returns:
            Parsed configuration dictionary
            
        Raises:
            ConfigurationError: If file not found or invalid YAML
        """
        if not config_path.exists():
            raise ConfigurationError(f"Configuration file not found: {config_path}")
        
        try:
            with open(config_path, 'r') as f:
                content = f.read()
                full_config = yaml.safe_load(content)
                
                if not isinstance(full_config, dict):
                    raise ConfigurationError("Configuration must be a YAML dictionary")
                
                self._vault_config = full_config.pop('vault', {})
                self._secrets_config = full_config
                
                return {
                    'vault': self._vault_config,
                    'secrets': self._secrets_config
                }
        except yaml.YAMLError as e:
            raise ConfigurationError(f"Invalid YAML in configuration file: {e}")
        except Exception as e:
            raise ConfigurationError(f"Failed to load configuration: {e}")
    
    def resolve_path(self, path: str) -> Path:
        """
        Resolve a path that may be absolute or relative.
        
        Args:
            path: Path string that may be absolute or relative
            
        Returns:
            Resolved absolute Path object
        """
        path_obj = Path(path)
        
        if path_obj.is_absolute():
            return path_obj
        
        return self.project_root / path_obj
    
    def get_vault_config(self) -> Dict[str, Any]:
        """Get Vault configuration section."""
        if self._vault_config is None:
            raise ConfigurationError("Vault configuration not loaded")
        return self._vault_config
    
    def get_secrets_config(self) -> Dict[str, Any]:
        """Get secrets configuration section."""
        if self._secrets_config is None:
            raise ConfigurationError("Secrets configuration not loaded")
        return self._secrets_config
    
    def get_secret_definition(self, secret_key: str) -> Optional[Dict[str, Any]]:
        """
        Get configuration for a specific secret.
        
        Args:
            secret_key: Name of the secret
            
        Returns:
            Secret configuration or None if not defined
        """
        if self._secrets_config is None:
            return None
        return self._secrets_config.get(secret_key)
    
    def validate_config(self) -> None:
        """
        Validate loaded configuration.
        
        Raises:
            ConfigurationError: If configuration is invalid
        """
        if self._vault_config is None or self._secrets_config is None:
            raise ConfigurationError("Configuration not loaded")
        
        vault_url = self._vault_config.get('url')
        if vault_url and not isinstance(vault_url, str):
            raise ConfigurationError("Vault URL must be a string")
        
        if not isinstance(self._secrets_config, dict):
            raise ConfigurationError("Secrets configuration must be a dictionary")


_config_instance: Optional[Config] = None


def get_config() -> Config:
    """Get global configuration instance."""
    global _config_instance
    if _config_instance is None:
        _config_instance = Config()
    return _config_instance


def load_config(config_path: Path) -> Dict[str, Any]:
    """
    Convenience function to load configuration.
    
    Args:
        config_path: Path to secrets.yml file
        
    Returns:
        Parsed configuration dictionary
    """
    config = get_config()
    return config.load_secrets_config(config_path)