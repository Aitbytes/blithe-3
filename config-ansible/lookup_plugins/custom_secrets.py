# /home/mohamedaittaleb/Infra/blithe-3/config-ansible/lookup_plugins/custom_secrets.py

from __future__ import (absolute_import, division, print_function)
__metaclass__ = type

import os
import sys

from ansible.errors import AnsibleError
from ansible.plugins.lookup import LookupBase
from ansible.utils.display import Display

# Add the parent directory of 'lookup_plugins' to the Python path
# so that we can import the 'secret_logic' module.
sys.path.append(os.path.join(os.path.dirname(__file__), '..'))

try:
    from secret_logic.core import SecretProcessor
except ImportError as e:
    raise AnsibleError(f"Could not import the shared secret logic. Make sure 'config-ansible/secret_logic/core.py' exists. Error: {e}")

display = Display()

class LookupModule(LookupBase):

    def run(self, terms, variables=None, **kwargs):
        """Main entry point for the lookup plugin."""
        
        results = []
        try:
            # Initialize our core logic processor with Ansible's objects
            processor = SecretProcessor(
                playbook_dir=variables.get('playbook_dir'),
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
