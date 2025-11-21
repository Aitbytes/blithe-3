# /home/mohamedaittaleb/Infra/blithe-3/config-ansible/secret_logic/core.py

import os
import yaml
import random
import string
import hvac
from hvac.exceptions import InvalidPath

# Attempt to import passlib, but don't make it a hard requirement for the core module
try:
    from passlib.apache import HtpasswdFile
    PASSLIB_AVAILABLE = True
except ImportError:
    PASSLIB_AVAILABLE = False

class SecretProcessor:
    def __init__(self, playbook_dir=None, templar=None, display=None):
        self.playbook_dir = playbook_dir
        self.templar = templar
        self.display = display  # A simple logger/display object

        self.vault_config = None
        self.secrets_config = None
        self.vault_addr = None
        self.vault_token = None
        self.vault_client = None

        self._load_secrets_config()
        self._init_vault_client()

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
        if not self.playbook_dir:
            raise ValueError("playbook_dir must be provided to load secrets configuration.")
            
        config_path = os.path.join(self.playbook_dir, 'config-ansible', 'secrets.yml')
        try:
            with open(config_path, 'r') as f:
                content = f.read()
                # If a templar is available (from Ansible), use it.
                if self.templar:
                    content = self.templar.template(content)
                
                full_config = yaml.safe_load(content)
                self.vault_config = full_config.pop('vault', {})
                self.secrets_config = full_config

        except FileNotFoundError:
            raise FileNotFoundError(f"Secrets configuration file not found at {config_path}")
        except Exception as e:
            raise RuntimeError(f"Failed to load or parse secrets configuration file: {e}")

    def _get_vault_token(self):
        """Gets the Vault token by checking sources defined in secrets.yml."""
        token_sources = self.vault_config.get('auth', {}).get('token', [])
        for source_config in token_sources:
            source_type = source_config['source']
            self._log(f"Attempting to get Vault token from source: {source_type}")
            if source_type == 'env':
                token = os.environ.get(source_config['key'])
                if token:
                    self._log("Found Vault token in environment variable.", 'vv')
                    return token
            elif source_type == 'file':
                try:
                    with open(source_config['path'], 'r') as f:
                        file_secrets = yaml.safe_load(f) or {}
                        token = file_secrets.get(source_config['key'])
                        if token:
                            self._log("Found Vault token in file.", 'vv')
                            return token
                except FileNotFoundError:
                    self._log(f"Token file not found at {source_config['path']}", 'vvv')
                    continue
                except Exception as e:
                    raise RuntimeError(f"Error reading token file {source_config['path']}: {e}")
        return None

    def _init_vault_client(self):
        self.vault_addr = self.vault_config.get('url') or os.environ.get('VAULT_ADDR', 'http://127.0.0.1:8200')
        self.vault_token = self._get_vault_token() or os.environ.get('VAULT_TOKEN')

        if not self.vault_token:
            raise ValueError("VAULT_TOKEN is not set or provided, and could not be found via config. Cannot authenticate with Vault.")
        
        try:
            self.vault_client = hvac.Client(url=self.vault_addr, token=self.vault_token)
            if not self.vault_client.is_authenticated():
                raise ConnectionError("Vault authentication failed. Check Vault URL and token.")
        except Exception as e:
            raise ConnectionError(f"Failed to initialize Vault client: {e}")

    def get_secret(self, secret_key, provision=True):
        if secret_key not in self.secrets_config:
            raise KeyError(f"Secret '{secret_key}' not defined in secrets.yml")

        sources = self.secrets_config[secret_key]
        found_value = None
        provisioning_details = None

        for i, source_config in enumerate(sources):
            source_type = source_config['source']
            self._log(f"Checking source type: {source_type} for secret: {secret_key}")

            value = None
            if source_type == 'kv-v2':
                value = self._fetch_from_vault(source_config)
            elif source_type == 'file':
                value = self._fetch_from_file(source_config)
            elif source_type == 'env':
                value = self._fetch_from_env(source_config)
            elif source_type == 'generate_htpasswd':
                value = self._generate_htpasswd(source_config)
            elif source_type == 'generate':
                value = self._generate_value(source_config)
            else:
                raise ValueError(f"Unknown source type '{source_type}' for secret '{secret_key}'")

            if value is not None:
                found_value = value
                if source_type != 'kv-v2':
                    provisioning_details = {'value': value, 'found_at_index': i}
                break
        
        if found_value is None:
            raise ValueError(f"Could not find or generate a value for secret '{secret_key}' from any source.")

        if provision and provisioning_details:
            self._provision_to_vault(secret_key, provisioning_details['value'], sources, provisioning_details['found_at_index'])

        return found_value

    def _fetch_from_vault(self, config):
        try:
            response = self.vault_client.secrets.kv.v2.read_secret_version(path=config['path'], mount_point='kv-v2')
            value = response['data']['data'].get(config['key'])
            if value:
                self._log(f"Found secret '{config['key']}' in Vault at path '{config['path']}'", 'vv')
            return value
        except InvalidPath:
            self._log(f"Secret not found in Vault at path '{config['path']}'", 'vv')
            return None
        except Exception as e:
            raise RuntimeError(f"Error fetching from Vault: {e}")

    def _fetch_from_file(self, config):
        path = config['path']
        key = config['key']
        try:
            with open(path, 'r') as f:
                data = yaml.safe_load(f) or {}
                value = data.get(key)
                if value:
                    self._log(f"Found secret '{key}' in file '{path}'", 'vv')
                return value
        except FileNotFoundError:
            self._log(f"Secrets file not found at '{path}'", 'vv')
            return None
        except Exception as e:
            raise RuntimeError(f"Error reading secrets file '{path}': {e}")

    def _fetch_from_env(self, config):
        key = config['key']
        value = os.environ.get(key)
        if value:
            self._log(f"Found secret '{key}' in environment variable.", 'vv')
        return value

    def _generate_random_string(self, length=16):
        chars = string.ascii_letters + string.digits
        return ''.join(random.choice(chars) for _ in range(length))

    def _generate_value(self, config):
        length = config.get('length', 16)
        value = self._generate_random_string(length)
        self._log(f"Generated a random string of length {length}.", 'vv')
        return value

    def _generate_htpasswd(self, config):
        if not PASSLIB_AVAILABLE:
            raise ImportError("The 'generate_htpasswd' source requires the 'passlib' library.")
        
        username_template = config['username']
        # Use templar if available
        if self.templar:
            username = self.templar.template(username_template)
        else:
            # Basic replacement for non-Ansible contexts
            username = username_template.replace("{{ traefik_admin_user }}", "admin") # Fallback

        password_length = config.get('password_length', 16)
        password = self._generate_random_string(password_length)
        
        ht = HtpasswdFile()
        ht.set_password(username, password)
        value = ht.to_string().strip()
        self._log(f"Generated htpasswd entry for user '{username}'", 'vv')
        return value

    def _provision_to_vault(self, secret_key, value, sources, found_at_index):
        self._log(f"Provisioning secret '{secret_key}' back to Vault.")
        for i in range(found_at_index):
            source_config = sources[i]
            if source_config['source'] == 'kv-v2':
                path = source_config['path']
                key = source_config['key']
                try:
                    try:
                        existing_secret = self.vault_client.secrets.kv.v2.read_secret_version(path=path, mount_point='kv-v2')
                        existing_data = existing_secret['data']['data']
                    except InvalidPath:
                        existing_data = {}
                    
                    payload = existing_data
                    payload[key] = value

                    self.vault_client.secrets.kv.v2.create_or_update_secret(path=path, secret=payload, mount_point='kv-v2')
                    self._log(f"Successfully provisioned secret to Vault path '{path}' with key '{key}'", 'vv')
                except Exception as e:
                    raise RuntimeError(f"Failed to provision secret to Vault at path '{path}': {e}")