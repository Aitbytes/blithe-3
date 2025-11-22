import pytest
import tempfile
import os
import yaml
from unittest.mock import Mock, MagicMock
import sys
from pathlib import Path


@pytest.fixture
def temp_dir():
    """Create a temporary directory for test files."""
    with tempfile.TemporaryDirectory() as tmpdir:
        yield Path(tmpdir)


@pytest.fixture
def mock_vault_client():
    """Create a mock Vault client."""
    client = Mock()
    client.is_authenticated.return_value = True
    client.secrets.kv.v2.read_secret_version.return_value = {
        'data': {
            'data': {
                'test_key': 'test_value'
            }
        }
    }
    return client


@pytest.fixture
def sample_secrets_config():
    """Sample secrets configuration for testing."""
    return {
        'vault': {
            'url': 'http://localhost:8200',
            'auth': {
                'token': {
                    'sources': [
                        {'source': 'env', 'key': 'VAULT_TOKEN'}
                    ]
                }
            }
        },
        'test_secret': [
            {'source': 'env', 'key': 'TEST_SECRET'},
            {'source': 'file', 'path': 'test_file', 'key': 'test_key'},
            {'source': 'generate', 'length': 32}
        ]
    }


@pytest.fixture
def secrets_config_file(temp_dir, sample_secrets_config):
    """Create a temporary secrets.yml file."""
    config_file = temp_dir / 'secrets.yml'
    with open(config_file, 'w') as f:
        yaml.dump(sample_secrets_config, f)
    return config_file


@pytest.fixture
def mock_display():
    """Mock Ansible display object for logging."""
    display = Mock()
    display.vvv = Mock()
    display.vv = Mock()
    display.display = Mock()
    return display


@pytest.fixture
def mock_templar():
    """Mock Ansible templar object."""
    templar = Mock()
    templar.template = lambda x: x
    return templar


@pytest.fixture
def isolated_registry():
    """Create an isolated plugin registry for testing."""
    from core.plugins import PluginRegistry
    
    registry = PluginRegistry()
    
    original_registry = sys.modules.get('core.plugins').registry
    sys.modules['core.plugins'].registry = registry
    
    yield registry
    
    sys.modules['core.plugins'].registry = original_registry


@pytest.fixture
def env_vars():
    """Set up environment variables for testing."""
    test_env = {
        'VAULT_TOKEN': 'test-token',
        'TEST_SECRET': 'test-secret-value',
        'VAULT_ADDR': 'http://localhost:8200'
    }
    
    original_env = {}
    for key, value in test_env.items():
        original_env[key] = os.environ.get(key)
        os.environ[key] = value
    
    yield
    
    for key, value in original_env.items():
        if value is None:
            os.environ.pop(key, None)
        else:
            os.environ[key] = value


@pytest.fixture
def test_file_with_secrets(temp_dir):
    """Create a test file with secrets."""
    test_file = temp_dir / 'test_file'
    secrets = {
        'test_key': 'file_secret_value',
        'another_key': 'another_value'
    }
    with open(test_file, 'w') as f:
        yaml.dump(secrets, f)
    return test_file