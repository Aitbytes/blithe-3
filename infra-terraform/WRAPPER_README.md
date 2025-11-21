# Terraform Wrapper Script

This directory contains a wrapper script that automatically loads S3 backend credentials from the secret management system before running Terraform commands.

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
```

## How It Works

1. **Checks Environment**: If `AWS_ACCESS_KEY_ID` and `AWS_SECRET_ACCESS_KEY` are already set, it uses those
2. **Loads Credentials**: Otherwise, it calls the secret management system to get S3 backend credentials
3. **Sets Environment**: Exports credentials as environment variables
4. **Runs Terraform**: Executes the requested Terraform command with all arguments

## Configuration

The wrapper looks for these secrets in your secret management configuration:

- `aws_s3_access_key`: S3 access key for backend
- `aws_s3_secret_key`: S3 secret key for backend

These are already configured in `../secret-management/config/secrets.yml`.

## Environment Variables (Optional)

You can override the automatic loading by setting these environment variables:

```bash
export AWS_ACCESS_KEY_ID="your-access-key"
export AWS_SECRET_ACCESS_KEY="your-secret-key"

# Then use wrapper normally
./terraform-wrapper.sh plan
```

## Benefits

- **Transparent**: Works exactly like normal Terraform commands
- **Secure**: Credentials never appear in shell history
- **Flexible**: Can be overridden with environment variables if needed
- **Automatic**: No need to manually manage backend credentials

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
