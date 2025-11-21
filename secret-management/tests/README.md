# Test Suite for Secret Management Module

This directory contains comprehensive tests for the secret management system.

## Structure

```
tests/
├── unit/                   # Unit tests for core functionality
├── integration/            # Integration tests with Terraform/Ansible
├── dev_instance/          # Development instance provisioning tests
├── fixtures/              # Test data and configurations
├── conftest.py           # Pytest configuration
└── run_tests.sh          # Test runner script
```

## Test Categories

### Unit Tests

- Core secret processor functionality
- Configuration loading
- Secret source resolution
- Error handling

### Integration Tests

- Terraform external data source
- Ansible lookup plugin
- End-to-end secret retrieval

### Development Instance Tests

- Provision test infrastructure
- Validate secret injection
- Cleanup resources

## Running Tests

```bash
# Run all tests
./run_tests.sh

# Run specific test categories
./run_tests.sh unit
./run_tests.sh integration
./run_tests.sh dev_instance

# Run with pytest directly
pytest -v
```

## Environment Variables

- `TEST_VAULT_ADDR`: Vault test instance URL
- `TEST_VAULT_TOKEN`: Vault test token
- `TEST_HCLOUD_TOKEN`: Hetzner Cloud test token
- `SKIP_DEV_TESTS`: Skip development instance tests
- `SKIP_VAULT_TESTS`: Skip Vault integration tests
