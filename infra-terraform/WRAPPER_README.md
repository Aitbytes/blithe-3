# Terraform Wrapper Script

## Overview

The `terraform-wrapper.sh` script automatically loads S3 backend credentials from the secret management system before running Terraform commands. It integrates with the refactored secret-management package.

## Usage

Instead of running `terraform` directly, use the wrapper script:

```bash
# Initialize Terraform (loads S3 credentials automatically)
./terraform-wrapper.sh init

# Plan with variables
./terraform-wrapper.sh plan -var-file=testing.tfvars

# Apply changes
./terraform-wrapper.sh apply -auto-approve

# Destroy infrastructure
./terraform-wrapper.sh destroy -auto-approve

# Check Terraform version
./terraform-wrapper.sh --version
```

## How It Works

1. **Sets up Python path**: Configures PYTHONPATH to include the secret-management package
2. **Loads Credentials**: Calls the secret management integration to get S3 backend credentials
3. **Exports Environment Variables**: Sets `AWS_ACCESS_KEY_ID` and `AWS_SECRET_ACCESS_KEY`
4. **Runs Terraform**: Executes the requested Terraform command with all arguments

## Configuration

The wrapper looks for these secrets in your secret management configuration:

- `aws_s3_access_key`: S3 access key for backend
- `aws_s3_secret_key`: S3 secret key for backend

These are already configured in `../secret-management/config/secrets.yml`.

## Package Integration

The wrapper integrates with the refactored secret-management package structure:

```
secret-management/
├── config/
│   └── secrets.yml              # S3 credentials configuration
├── src/secret_management/       # Main Python package
│   └── integrations/
│       └── terraform/
│           └── get_secrets.py   # Integration script
└── pyproject.toml              # Package configuration
```

## Environment Variables

### Optional Overrides

You can override the automatic loading by setting these environment variables:

```bash
export AWS_ACCESS_KEY_ID="your-access-key"
export AWS_SECRET_ACCESS_KEY="your-secret-key"

# Then use wrapper normally
./terraform-wrapper.sh plan
```

### Python Path

The wrapper automatically sets:

```bash
export PYTHONPATH="$SCRIPT_DIR/../secret-management/src:$PYTHONPATH"
```

This is required for the Terraform integration to import the secret-management package.

## Requirements

- Python 3.12+ with hvac, pyyaml, and passlib packages
- Terraform 1.0+
- Secret management configuration file at `../secret-management/config/secrets.yml`

## Troubleshooting

### Import Errors

If you see "No module named 'secret_management'":

- Ensure the wrapper script is setting PYTHONPATH correctly
- Verify the secret-management package is in the expected location
- Check that you're using the wrapper script instead of calling Terraform directly

### Credential Errors

If credentials fail to load:

- Verify `../secret-management/config/secrets.yml` exists and is valid
- Check that the secrets are properly configured in the file
- Ensure the secret management system can generate or fetch the credentials

### Testing the Integration

Test the secret management integration directly:

```bash
cd infra-terraform
export PYTHONPATH=../secret-management/src:$PYTHONPATH
echo '{"keys": ["aws_s3_access_key", "aws_s3_secret_key"]}' | python3 ../secret-management/src/secret_management/integrations/terraform/get_secrets.py
```

Expected output:

```json
{
  "aws_s3_access_key": "generated-access-key",
  "aws_s3_secret_key": "generated-secret-key"
}
```

## Benefits

- **Transparent**: Works exactly like normal Terraform commands
- **Secure**: Credentials never appear in shell history
- **Flexible**: Can be overridden with environment variables if needed
- **Automatic**: No need to manually manage backend credentials
- **Integrated**: Works with the refactored secret-management package

## Aliases (Optional)

For convenience, you can create an alias in your shell:

```bash
# Add to ~/.bashrc or ~/.zshrc
alias tf='./terraform-wrapper.sh'

# Then use simply:
tf init
tf plan
tf apply
```
