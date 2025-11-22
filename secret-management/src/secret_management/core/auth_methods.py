import os
import yaml
from typing import Any, Dict, Optional

from secret_management.core.plugins import AuthMethod


class TokenAuthMethod(AuthMethod):
    """Token-based authentication method."""
    
    @property
    def name(self) -> str:
        return "token"
    
    def authenticate(self, config: Dict[str, Any], vault_config: Dict[str, Any], context: Optional[Dict[str, Any]] = None) -> Optional[str]:
        logger = context.get('logger') if context else None
        
        token_sources = config.get('sources', [])
        checked_sources = []
        
        for source_config in token_sources:
            source_type = source_config['source']
            if logger:
                logger(f"Attempting to get Vault token from source: {source_type}")
            
            if source_type == 'env':
                env_key = source_config['key']
                token = os.environ.get(env_key)
                checked_sources.append(f"environment variable '{env_key}'")
                if token:
                    if logger:
                        logger("Found Vault token in environment variable.", 'vv')
                    return token
                elif logger:
                    logger(f"Environment variable '{env_key}' is not set", 'vvv')
            
            elif source_type == 'file':
                file_path = os.path.abspath(os.path.expanduser(source_config['path']))
                file_key = source_config['key']
                checked_sources.append(f"file '{file_path}' with key '{file_key}'")
                
                try:
                    with open(file_path, 'r') as f:
                        file_secrets = yaml.safe_load(f) or {}
                        token = file_secrets.get(file_key)
                        if token:
                            if logger:
                                logger(f"Found Vault token in file '{file_path}' with key '{file_key}'.", 'vv')
                            return token
                        elif logger:
                            logger(f"Key '{file_key}' not found in file '{file_path}'", 'vvv')
                except FileNotFoundError:
                    if logger:
                        logger(f"Token file not found at absolute path '{file_path}'", 'vvv')
                    continue
                except Exception as e:
                    raise RuntimeError(f"Error reading token file '{file_path}': {e}")
        
        if not token_sources:
            raise ValueError("No token sources configured in vault.auth.token section")
        
        sources_str = "\n  - ".join(checked_sources)
        raise ValueError(
            f"Vault token not found in any configured source. Checked the following sources:\n"
            f"  - {sources_str}\n"
            f"Please ensure one of these sources contains a valid Vault token."
        )


class AppRoleAuthMethod(AuthMethod):
    """AppRole-based authentication method."""
    
    @property
    def name(self) -> str:
        return "approle"
    
    def authenticate(self, config: Dict[str, Any], vault_config: Dict[str, Any], context: Optional[Dict[str, Any]] = None) -> Optional[str]:
        import hvac
        
        logger = context.get('logger') if context else None
        vault_addr = vault_config.get('url') or os.environ.get('VAULT_ADDR', 'http://127.0.0.1:8200')
        
        role_id = self._get_role_id(config, logger)
        secret_id = self._get_secret_id(config, logger)
        
        if not role_id or not secret_id:
            raise ValueError("Both role_id and secret_id must be provided for AppRole authentication")
        
        try:
            client = hvac.Client(url=vault_addr)
            auth_response = client.auth.approle.login(
                role_id=role_id,
                secret_id=secret_id
            )
            
            token = auth_response['auth']['client_token']
            if logger:
                logger("Successfully authenticated using AppRole", 'vv')
            
            return token
        except Exception as e:
            raise RuntimeError(f"AppRole authentication failed: {e}")
    
    def _get_role_id(self, config: Dict[str, Any], logger) -> Optional[str]:
        """Get role_id from configured sources."""
        role_id_sources = config.get('role_id', [])
        
        for source_config in role_id_sources:
            source_type = source_config['source']
            
            if source_type == 'env':
                role_id = os.environ.get(source_config['key'])
                if role_id:
                    return role_id
            elif source_type == 'file':
                try:
                    with open(os.path.expanduser(source_config['path']), 'r') as f:
                        data = yaml.safe_load(f) or {}
                        return data.get(source_config['key'])
                except FileNotFoundError:
                    continue
        
        return None
    
    def _get_secret_id(self, config: Dict[str, Any], logger) -> Optional[str]:
        """Get secret_id from configured sources."""
        secret_id_sources = config.get('secret_id', [])
        
        for source_config in secret_id_sources:
            source_type = source_config['source']
            
            if source_type == 'env':
                secret_id = os.environ.get(source_config['key'])
                if secret_id:
                    return secret_id
            elif source_type == 'file':
                try:
                    with open(os.path.expanduser(source_config['path']), 'r') as f:
                        data = yaml.safe_load(f) or {}
                        return data.get(source_config['key'])
                except FileNotFoundError:
                    continue
        
        return None