from __future__ import (absolute_import, division, print_function)
__metaclass__ = type

import os
import sys

from ansible.errors import AnsibleError
from ansible.plugins.lookup import LookupBase
from ansible.utils.display import Display

# Add the path to the secret-management core module
# so that we can import the secret_processor module.
sys.path.append(os.path.join(os.path.dirname(__file__), '..', '..', 'core'))

try:
    from secret_processor import SecretProcessor
except ImportError as e:
    raise AnsibleError(f"Could not import the secret-management core logic. Make sure 'secret-management/core/secret_processor.py' exists. Error: {e}")

display = Display()

class LookupModule(LookupBase):

    def run(self, terms, variables=None, **kwargs):
        """Main entry point for the lookup plugin."""
        
        results = []
        try:
            # Determine the path to the secrets configuration file
            # Default to looking for it relative to the playbook directory
            playbook_dir = variables.get('playbook_dir')
            if playbook_dir:
                config_path = os.path.join(playbook_dir, '..', 'secret-management', 'config', 'secrets.yml')
            else:
                # Fallback to relative path from this script
                config_path = os.path.abspath(os.path.join(os.path.dirname(__file__), '..', '..', 'config', 'secrets.yml'))
            
            # Allow override via environment variable
            config_path = os.environ.get('SECRETS_CONFIG_PATH', config_path)
            
            # Initialize our core logic processor with Ansible's objects
            processor = SecretProcessor(
                config_path=config_path,
                templar=self._templar,
                display=display
            )

            for secret_key in terms:
                display.vvv(f"Custom secrets lookup started for: {secret_key}")
                # Call the core logic, allowing it to provision secrets back to Vault
                secret_value = processor.get_secret(secret_key, provision=True)
                results.append(secret_value)

        except (ValueError, KeyError, FileNotFoundError, ConnectionError, RuntimeError, ImportError) as e:
            raise AnsibleError(f"Error in custom_secrets lookup: {e}")
        
        return results