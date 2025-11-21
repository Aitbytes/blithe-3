#!/usr/bin/env python3
# /home/mohamedaittaleb/Infra/blithe-3/infra-terraform/scripts/get_secrets.py

import sys
import os
import json

# Add the path to the shared 'secret_logic' module so it can be imported.
# The script is in 'infra-terraform/scripts', and the logic is in 'config-ansible/secret_logic'.
# So, we go up two directories, then into 'config-ansible'.
sys.path.append(os.path.abspath(os.path.join(os.path.dirname(__file__), '..', '..', 'config-ansible')))

try:
    from secret_logic.core import SecretProcessor
except ImportError as e:
    print(json.dumps({"error": f"Failed to import shared secret logic: {e}"}), file=sys.stderr)
    sys.exit(1)

def main():
    """
    Terraform external data source script.
    Reads a list of secret keys from stdin, fetches them using the shared
    SecretProcessor, and prints the results to stdout as a JSON object.
    """
    try:
        # Terraform passes query data to the script's stdin.
        input_data = json.load(sys.stdin)
        secret_keys_to_fetch = json.loads(input_data.get("keys", "[]"))

        if not isinstance(secret_keys_to_fetch, list):
            raise TypeError("'keys' must be a JSON-encoded list of strings.")

        # The playbook_dir is needed by the core logic to find secrets.yml
        # We assume this script is run from the 'infra-terraform' directory.
        playbook_dir = os.path.abspath(os.path.join(os.path.dirname(__file__), '..', '..'))

        # Initialize the core processor.
        # We don't pass a templar or display, as they are Ansible-specific.
        processor = SecretProcessor(playbook_dir=playbook_dir)

        results = {}
        for key in secret_keys_to_fetch:
            # Call the core logic in read-only mode (provision=False).
            # This will fetch or generate secrets but will not write them back to Vault.
            try:
                results[key] = processor.get_secret(key, provision=False)
            except (ValueError, KeyError) as e:
                # If a secret can't be found, we'll return it as null
                # This allows using coalesce() in Terraform for fallbacks.
                results[key] = None


        # Terraform expects a JSON object on stdout.
        print(json.dumps(results, indent=2))

    except Exception as e:
        print(json.dumps({"error": str(e)}), file=sys.stderr)
        sys.exit(1)

if __name__ == "__main__":
    main()
