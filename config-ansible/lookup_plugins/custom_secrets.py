# /home/mohamedaittaleb/Infra/blithe-3/config-ansible/lookup_plugins/custom_secrets.py

from __future__ import (absolute_import, division, print_function)
__metaclass__ = type

import os
import yaml
import random
import string

from ansible.errors import AnsibleError
from ansible.plugins.lookup import LookupBase
from ansible.utils.display import Display

# Attempt to import required libraries
try:
    import hvac
    from hvac.exceptions import InvalidPath
except ImportError:
    raise AnsibleError("The custom_secrets lookup requires the 'hvac' Python library. Please install it with 'pip install hvac'.")

try:
    from passlib.apache import HtpasswdFile
except ImportError:
    raise AnsibleError("The 'generate_htpasswd' source requires the 'passlib' Python library. Please install it with 'pip install passlib'.")


display = Display()

class LookupModule(LookupBase):

    def __init__(self, loader=None, templar=None, **kwargs):
        super(LookupModule, self).__init__(loader, templar, **kwargs)
        self.vault_client = None
        self.secrets_config = None

    def _load_secrets_config(self, variables):
        """Loads and templates the secrets.yml configuration file."""
        if self.secrets_config:
            return

        # Corrected path for the secrets configuration file
        config_path = os.path.join(variables.get('playbook_dir'),  'secrets.yml')
        display.vvv(f"[custom_secrets] Loading configuration from: {config_path}")
        
        try:
            with open(config_path, 'r') as f:
                templated_content = self._templar.template(f.read())
                self.secrets_config = yaml.safe_load(templated_content)
        except FileNotFoundError:
            raise AnsibleError(f"[custom_secrets] Configuration file not found at {config_path}")
        except Exception as e:
            raise AnsibleError(f"[custom_secrets] Failed to load or parse configuration file: {e}")

    def _init_vault_client(self):
        """Initializes the HVAC client using configuration from secrets.yml."""
        if self.vault_client:
            return

        vault_config = self.secrets_config.get('vault')
        if not vault_config:
            raise AnsibleError("[custom_secrets] 'vault' configuration block not found in secrets.yml")

        vault_addr = vault_config.get('url')
        auth_sources = vault_config.get('auth', {}).get('token', [])
        
        display.vvv(f"[custom_secrets] Initializing Vault client for address: {vault_addr}")
        
        vault_token = None
        for source_config in auth_sources:
            source_type = source_config['source']
            display.vv(f"[custom_secrets] Checking for Vault token in source: {source_type}")
            if source_type == 'env':
                vault_token = self._fetch_from_env(source_config)
            elif source_type == 'file':
                vault_token = self._fetch_from_file(source_config)
            
            if vault_token:
                display.v(f"[custom_secrets] Found Vault token using source: {source_type}")
                break
        
        if not vault_token:
            raise AnsibleError("[custom_secrets] Could not find Vault token from any source defined in secrets.yml")

        try:
            self.vault_client = hvac.Client(url=vault_addr, token=vault_token)
            if not self.vault_client.is_authenticated():
                raise AnsibleError("[custom_secrets] Vault authentication failed. Check Vault URL and token sources.")
            display.v("[custom_secrets] Vault client authenticated successfully.")
        except Exception as e:
            raise AnsibleError(f"[custom_secrets] Failed to initialize Vault client: {e}")

    def run(self, terms, variables=None, **kwargs):
        """Main entry point for the lookup plugin."""
        self._load_secrets_config(variables)
        self._init_vault_client()
        
        results = []
        for secret_key in terms:
            display.v(f"[custom_secrets] Starting lookup for '{secret_key}'")
            secret_value = self._process_secret(secret_key, variables)
            results.append(secret_value)
        
        return results

    def _process_secret(self, secret_key, variables):
        """Processes a single secret, iterating through its sources."""
        if secret_key not in self.secrets_config:
            raise AnsibleError(f"[custom_secrets] Secret '{secret_key}' not defined in secrets.yml")

        sources = self.secrets_config[secret_key]
        found_value = None
        provisioning_details = None

        for i, source_config in enumerate(sources):
            source_type = source_config['source']
            display.vv(f"[custom_secrets] Checking source '{source_type}' for '{secret_key}'")

            value = None
            if source_type == 'env':
                value = self._fetch_from_env(source_config)
            elif source_type == 'kv-v2':
                value = self._fetch_from_vault(source_config)
            elif source_type == 'file':
                value = self._fetch_from_file(source_config)
            elif source_type == 'generate':
                value = self._generate_random_string(source_config)
            elif source_type == 'generate_htpasswd':
                value = self._generate_htpasswd(source_config, variables)
            else:
                raise AnsibleError(f"[custom_secrets] Unknown source type '{source_type}' for secret '{secret_key}'")

            if value is not None:
                display.v(f"[custom_secrets] Found '{secret_key}' in source: {source_type}")
                found_value = value
                if source_type != 'kv-v2':
                    provisioning_details = {'value': value, 'found_at_index': i}
                break
            else:
                display.vv(f"[custom_secrets] ... not found in source '{source_type}'.")
        
        if found_value is None:
            raise AnsibleError(f"[custom_secrets] Could not find or generate a value for secret '{secret_key}' from any source.")

        if provisioning_details:
            self._provision_to_vault(secret_key, provisioning_details['value'], sources, provisioning_details['found_at_index'])

        return found_value

    def _fetch_from_env(self, config):
        """Fetches a secret from an environment variable."""
        key = config['key']
        display.vvv(f"[custom_secrets] ... checking env var '{key}'")
        return os.environ.get(key)

    def _fetch_from_vault(self, config):
        """Fetches a secret from Vault's KV-v2 engine."""
        path = config['path']
        key = config['key']
        display.vvv(f"[custom_secrets] ... checking Vault path='{path}', key='{key}'")
        try:
            response = self.vault_client.secrets.kv.v2.read_secret_version(path=path, mount_point='kv-v2')
            return response['data']['data'].get(key)
        except InvalidPath:
            return None # This is an expected condition, not an error
        except Exception as e:
            raise AnsibleError(f"[custom_secrets] Error fetching from Vault: {e}")

    def _fetch_from_file(self, config):
        """Fetches a secret from a local YAML/secrets file."""
        path = config['path']
        key = config['key']
        display.vvv(f"[custom_secrets] ... checking file path='{path}', key='{key}'")
        try:
            with open(path, 'r') as f:
                data = yaml.safe_load(f) or {}
                return data.get(key)
        except FileNotFoundError:
            return None # Expected condition
        except Exception as e:
            raise AnsibleError(f"[custom_secrets] Error reading secrets file '{path}': {e}")

    def _generate_random_string(self, config):
        """Generates a random string."""
        length = config.get('length', 16)
        display.vvv(f"[custom_secrets] ... generating a random string of length {length}")
        chars = string.ascii_letters + string.digits
        return ''.join(random.choice(chars) for _ in range(length))

    def _generate_htpasswd(self, config, variables):
        """Generates an htpasswd entry."""
        username_template = config['username']
        username = self._templar.template(username_template, variables=variables)
        password = self._generate_random_string(config)
        display.vvv(f"[custom_secrets] ... generating htpasswd for user '{username}'")
        ht = HtpasswdFile()
        ht.set_password(username, password)
        return ht.to_string().strip()

    def _provision_to_vault(self, secret_key, value, sources, found_at_index):
        """Provisions a value back to higher-priority Vault sources."""
        for i in range(found_at_index):
            source_config = sources[i]
            if source_config['source'] == 'kv-v2':
                path = source_config['path']
                key = source_config['key']
                display.v(f"[custom_secrets] Provisioning '{secret_key}' to Vault source at path '{path}'")
                try:
                    try:
                        existing_data = self.vault_client.secrets.kv.v2.read_secret_version(path=path)['data']['data']
                    except InvalidPath:
                        existing_data = {}
                    
                    payload = existing_data
                    payload[key] = value

                    self.vault_client.secrets.kv.v2.create_or_update_secret(
                        path=path,
                        secret=payload,
                        mount_point='kv-v2'
                    )
                    display.v(f"[custom_secrets] ... successfully provisioned.")
                except Exception as e:
                    raise AnsibleError(f"[custom_secrets] Failed to provision secret to Vault at path '{path}': {e}")
