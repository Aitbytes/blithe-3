#!/usr/bin/env python3
"""
Terraform external data source script for secret management.
Integrates Terraform with the independent secret-management module.
"""

import sys
import os
import json

# Add the path to the secret-management core module
sys.path.append(os.path.abspath(os.path.join(os.path.dirname(__file__), '..', '..', 'core')))

try:
    from secret_processor import SecretProcessor
except ImportError as e:
    print(json.dumps({"error": f"Failed to import secret-management core logic: {e}"}), file=sys.stderr)
    sys.exit(1)

def main():
    """
    Terraform external data source script.
    Reads a list of secret keys from stdin, fetches them using the
    SecretProcessor, and prints the results to stdout as a JSON object.
    """
    try:
        # Terraform passes query data to the script's stdin.
        input_data = json.load(sys.stdin)
        secret_keys_to_fetch = input_data.get("keys", [])
        
        # If keys is a string (JSON-encoded), parse it again
        if isinstance(secret_keys_to_fetch, str):
            secret_keys_to_fetch = json.loads(secret_keys_to_fetch)

        if not isinstance(secret_keys_to_fetch, list):
            raise TypeError("'keys' must be a JSON-encoded list of strings.")

        # Determine the path to the secrets configuration file
        # Default to looking for it in ../config/secrets.yml relative to this script
        script_dir = os.path.dirname(__file__)
        config_path = os.path.abspath(os.path.join(script_dir, '..', '..', 'config', 'secrets.yml'))
        
        # Allow override via environment variable
        config_path = os.environ.get('SECRETS_CONFIG_PATH', config_path)

        # Initialize the core processor.
        # We don't pass a templar or display, as they are Ansible-specific.
        processor = SecretProcessor(config_path=config_path)

        results = {}
        for key in secret_keys_to_fetch:
            # Call the core logic in read-only mode (provision=False).
            # This will fetch or generate secrets but will not write them back to Vault.
            try:
                results[key] = processor.get_secret(key, provision=False)
            except (ValueError, KeyError) as e:
                # If a secret can't be found, we'll return it as null with error details
                # This allows using coalesce() in Terraform for fallbacks.
                results[key] = None
                # Log the detailed error to stderr for debugging
                print(f"Warning: Failed to retrieve secret '{key}': {e}", file=sys.stderr)

        # Terraform expects a JSON object on stdout.
        print(json.dumps(results, indent=2))

    except Exception as e:
        print(json.dumps({"error": str(e)}), file=sys.stderr)
        sys.exit(1)

if __name__ == "__main__":
    main()