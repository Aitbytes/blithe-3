import os
import yaml
import random
import string
from typing import Any, Dict, Optional

from secret_management.core.plugins import SecretSource


class VaultKvV2Source(SecretSource):
    """Vault KV-v2 secret source."""
    
    @property
    def name(self) -> str:
        return "kv-v2"
    
    def fetch(self, config: Dict[str, Any], context: Optional[Dict[str, Any]] = None) -> Optional[str]:
        vault_client = context.get('vault_client') if context else None
        logger = context.get('logger') if context else None
        
        if not vault_client:
            raise ValueError("Vault client not provided in context")
        
        try:
            mount_point = config.get('mount_point', 'kv-v2')
            response = vault_client.secrets.kv.v2.read_secret_version(
                path=config['path'], 
                mount_point=mount_point
            )
            value = response['data']['data'].get(config['key'])
            if value and logger:
                logger(f"Found secret '{config['key']}' in Vault at path '{config['path']}'", 'vv')
            return value
        except Exception as e:
            if logger:
                logger(f"Secret not found in Vault at path '{config['path']}'", 'vv')
            return None
    
    def can_provision(self) -> bool:
        return True
    
    def _do_provision(self, config: Dict[str, Any], value: str, context: Optional[Dict[str, Any]] = None) -> bool:
        vault_client = context.get('vault_client') if context else None
        logger = context.get('logger') if context else None
        
        if not vault_client:
            return False
        
        try:
            mount_point = config.get('mount_point', 'kv-v2')
            path = config['path']
            key = config['key']
            
            try:
                existing_secret = vault_client.secrets.kv.v2.read_secret_version(path=path, mount_point=mount_point)
                existing_data = existing_secret['data']['data']
            except Exception:
                existing_data = {}
            
            payload = existing_data
            payload[key] = value
            
            vault_client.secrets.kv.v2.create_or_update_secret(path=path, secret=payload, mount_point=mount_point)
            if logger:
                logger(f"Successfully provisioned secret to Vault path '{path}' with key '{key}'", 'vv')
            return True
        except Exception as e:
            if logger:
                logger(f"Failed to provision secret to Vault: {e}")
            return False


class FileSource(SecretSource):
    """File-based secret source."""
    
    @property
    def name(self) -> str:
        return "file"
    
    def fetch(self, config: Dict[str, Any], context: Optional[Dict[str, Any]] = None) -> Optional[str]:
        logger = context.get('logger') if context else None
        
        path = os.path.abspath(os.path.expanduser(config['path']))
        key = config['key']
        
        try:
            with open(path, 'r') as f:
                data = yaml.safe_load(f) or {}
                value = data.get(key)
                if value and logger:
                    logger(f"Found secret '{key}' in file '{path}'", 'vv')
                elif logger:
                    logger(f"Key '{key}' not found in file '{path}'", 'vv')
                return value
        except FileNotFoundError:
            if logger:
                logger(f"Secrets file not found at absolute path '{path}'", 'vv')
            return None
        except Exception as e:
            raise RuntimeError(f"Error reading secrets file '{path}': {e}")
    
    def can_provision(self) -> bool:
        return False


class EnvironmentSource(SecretSource):
    """Environment variable secret source."""
    
    @property
    def name(self) -> str:
        return "env"
    
    def fetch(self, config: Dict[str, Any], context: Optional[Dict[str, Any]] = None) -> Optional[str]:
        logger = context.get('logger') if context else None
        
        key = config['key']
        value = os.environ.get(key)
        
        if value and logger:
            logger(f"Found secret '{key}' in environment variable '{key}'.", 'vv')
        elif logger:
            logger(f"Environment variable '{key}' is not set or empty.", 'vv')
        
        return value
    
    def can_provision(self) -> bool:
        return False


class GenerateSource(SecretSource):
    """Random string generation source."""
    
    @property
    def name(self) -> str:
        return "generate"
    
    def fetch(self, config: Dict[str, Any], context: Optional[Dict[str, Any]] = None) -> Optional[str]:
        logger = context.get('logger') if context else None
        
        length = config.get('length', 16)
        value = self._generate_random_string(length)
        
        if logger:
            logger(f"Generated a random string of length {length}.", 'vv')
        
        return value
    
    def _generate_random_string(self, length: int = 16) -> str:
        chars = string.ascii_letters + string.digits
        return ''.join(random.choice(chars) for _ in range(length))
    
    def can_provision(self) -> bool:
        return False


class GenerateHtpasswdSource(SecretSource):
    """Htpasswd generation source."""
    
    @property
    def name(self) -> str:
        return "generate_htpasswd"
    
    def fetch(self, config: Dict[str, Any], context: Optional[Dict[str, Any]] = None) -> Optional[str]:
        logger = context.get('logger') if context else None
        templar = context.get('templar') if context else None
        
        try:
            from passlib.apache import HtpasswdFile
        except ImportError:
            raise ImportError("The 'generate_htpasswd' source requires the 'passlib' library.")
        
        username_template = config['username']
        if templar:
            username = templar.template(username_template)
        else:
            username = username_template.replace("{{ traefik_admin_user }}", "admin")
        
        password_length = config.get('password_length', 16)
        password = self._generate_random_string(password_length)
        
        ht = HtpasswdFile()
        ht.set_password(username, password)
        value = ht.to_string().strip()
        
        if logger:
            logger(f"Generated htpasswd entry for user '{username}'", 'vv')
        
        return value
    
    def _generate_random_string(self, length: int = 16) -> str:
        chars = string.ascii_letters + string.digits
        return ''.join(random.choice(chars) for _ in range(length))
    
    def can_provision(self) -> bool:
        return False