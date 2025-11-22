from __future__ import (absolute_import, division, print_function)
__metaclass__ = type

import os
import sys

from ansible.errors import AnsibleError
from ansible.plugins.lookup import LookupBase
from ansible.utils.display import Display

# Add the src directory to Python path to import the secret_management package
try:
    # Get the directory of this file (custom_secrets.py)
    current_dir = os.path.dirname(os.path.abspath(__file__))
    # Navigate to src directory (4 levels up from custom_secrets.py location)
    # custom_secrets.py is at: src/secret_management/integrations/ansible/
    # We need to go up to: secret-management/src/
    src_dir = os.path.abspath(os.path.join(current_dir, '..', '..', '..', '..', 'src'))
    if src_dir not in sys.path:
        sys.path.insert(0, src_dir)
except Exception:
    pass

try:
    from secret_management.core.secret_processor import SecretProcessor
except ImportError as e:
    raise AnsibleError(f"Could not import secret-management: {e}")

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