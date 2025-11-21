#!/usr/bin/env bash
# Simple Terraform wrapper to load S3 credentials from secret management

SCRIPT_DIR="$(cd "$(dirname "${BASH_SOURCE[0]}")" && pwd)"
GET_SECRETS_SCRIPT="$SCRIPT_DIR/../secret-management/integrations/terraform/get_secrets.py"

# Set up Python path to include the secret-management core directory
export PYTHONPATH="$SCRIPT_DIR/../secret-management/core:$SCRIPT_DIR/../secret-management:$PYTHONPATH"

# Load S3 credentials
echo '{"keys": ["aws_s3_access_key", "aws_s3_secret_key"]}' | python3 "$GET_SECRETS_SCRIPT" > /tmp/terraform_secrets.json

export AWS_ACCESS_KEY_ID=$(python3 -c "import json; print(json.load(open('/tmp/terraform_secrets.json')).get('aws_s3_access_key', ''))")
export AWS_SECRET_ACCESS_KEY=$(python3 -c "import json; print(json.load(open('/tmp/terraform_secrets.json')).get('aws_s3_secret_key', ''))")

rm -f /tmp/terraform_secrets.json

# Run terraform with all arguments
exec terraform "$@"
