"""
Unit tests for core.config module.

Tests configuration loading, validation, and path resolution.
"""

import sys
import os
import tempfile
import yaml
from pathlib import Path

# Add the project root to the path so we can import core
sys.path.insert(0, os.path.join(os.path.dirname(__file__), '../..'))

from secret_management.core.config import Config
from secret_management.core.exceptions import ConfigurationError


def test_config_initialization():
    """Test Config initialization."""
    config = Config()
    
    # Should auto-detect project root
    assert config.project_root.exists()
    assert config.project_root.name == "secret-management"
    
    # Should have no config loaded initially
    assert config._vault_config is None
    assert config._secrets_config is None
    
    print("✓ Config initialization works")


def test_resolve_absolute_path():
    """Test path resolution with absolute paths."""
    config = Config()
    
    # Absolute path should remain unchanged
    abs_path = "/tmp/test/config.yml"
    resolved = config.resolve_path(abs_path)
    
    assert str(resolved) == abs_path
    assert resolved.is_absolute()
    
    print("✓ Absolute path resolution works")


def test_resolve_relative_path():
    """Test path resolution with relative paths."""
    config = Config()
    
    # Relative path should be resolved relative to project root
    rel_path = "config/secrets.yml"
    resolved = config.resolve_path(rel_path)
    
    assert resolved.is_absolute()
    assert resolved.name == "secrets.yml"
    assert "secret-management" in str(resolved)
    
    print("✓ Relative path resolution works")


def test_load_secrets_config():
    """Test loading secrets configuration from file."""
    config = Config()
    
    # Create temporary config file
    with tempfile.NamedTemporaryFile(mode='w', suffix='.yml', delete=False) as f:
        test_config = {
            'vault': {
                'url': 'http://localhost:8200',
                'auth': {
                    'token': {
                        'sources': [{'source': 'env', 'key': 'VAULT_TOKEN'}]
                    }
                }
            },
            'test_secret': [
                {'source': 'env', 'key': 'TEST_SECRET'},
                {'source': 'generate', 'length': 32}
            ]
        }
        yaml.dump(test_config, f)
        temp_file = f.name
    
    try:
        # Load the config
        result = config.load_secrets_config(Path(temp_file))
        
        # Check vault config
        assert config.get_vault_config() == test_config['vault']
        assert config.get_vault_config()['url'] == 'http://localhost:8200'
        
        # Check secrets config
        assert config.get_secrets_config() == {
            'test_secret': test_config['test_secret']
        }
        
        # Check result structure
        assert result['vault'] == test_config['vault']
        assert result['secrets'] == {'test_secret': test_config['test_secret']}
        
    finally:
        # Clean up
        os.unlink(temp_file)
    
    print("✓ Secrets config loading works")


def test_load_secrets_config_file_not_found():
    """Test loading config from non-existent file."""
    config = Config()
    
    try:
        config.load_secrets_config(Path("/nonexistent/path/config.yml"))
        assert False, "Should have raised ConfigurationError"
    except ConfigurationError as e:
        assert "not found" in str(e).lower()
    
    print("✓ File not found error handling works")


def test_load_secrets_config_invalid_yaml():
    """Test loading config with invalid YAML."""
    config = Config()
    
    # Create temporary file with invalid YAML
    with tempfile.NamedTemporaryFile(mode='w', suffix='.yml', delete=False) as f:
        f.write("invalid: yaml: content: [")
        temp_file = f.name
    
    try:
        config.load_secrets_config(Path(temp_file))
        assert False, "Should have raised ConfigurationError"
    except ConfigurationError as e:
        assert "Invalid YAML" in str(e) or "Failed to load" in str(e)
    finally:
        os.unlink(temp_file)
    
    print("✓ Invalid YAML error handling works")


def test_load_secrets_config_not_dict():
    """Test loading config that is not a dictionary."""
    config = Config()
    
    # Create temporary file with non-dict YAML
    with tempfile.NamedTemporaryFile(mode='w', suffix='.yml', delete=False) as f:
        yaml.dump(["list", "not", "dict"], f)
        temp_file = f.name
    
    try:
        config.load_secrets_config(Path(temp_file))
        assert False, "Should have raised ConfigurationError"
    except ConfigurationError as e:
        assert "must be a YAML dictionary" in str(e)
    finally:
        os.unlink(temp_file)
    
    print("✓ Non-dict config error handling works")


def test_get_secret_definition():
    """Test getting specific secret definition."""
    config = Config()
    
    # Create temporary config file
    with tempfile.NamedTemporaryFile(mode='w', suffix='.yml', delete=False) as f:
        test_config = {
            'vault': {'url': 'http://localhost:8200'},
            'db_password': [
                {'source': 'kv-v2', 'path': 'secret/db', 'key': 'password'},
                {'source': 'generate', 'length': 32}
            ],
            'api_key': [
                {'source': 'env', 'key': 'API_KEY'}
            ]
        }
        yaml.dump(test_config, f)
        temp_file = f.name
    
    try:
        config.load_secrets_config(Path(temp_file))
        
        # Get specific secret definitions
        db_password = config.get_secret_definition('db_password')
        assert db_password == test_config['db_password']
        assert len(db_password) == 2
        
        api_key = config.get_secret_definition('api_key')
        assert api_key == test_config['api_key']
        assert len(api_key) == 1
        
        # Get non-existent secret
        non_existent = config.get_secret_definition('non_existent')
        assert non_existent is None
        
    finally:
        os.unlink(temp_file)
    
    print("✓ Secret definition retrieval works")


def test_validate_config():
    """Test configuration validation."""
    config = Config()
    
    # Create valid config
    with tempfile.NamedTemporaryFile(mode='w', suffix='.yml', delete=False) as f:
        test_config = {
            'vault': {
                'url': 'http://localhost:8200',
                'auth': {'token': {'sources': []}}
            },
            'test_secret': [{'source': 'env', 'key': 'TEST'}]
        }
        yaml.dump(test_config, f)
        temp_file = f.name
    
    try:
        config.load_secrets_config(Path(temp_file))
        config.validate_config()  # Should not raise
        
    finally:
        os.unlink(temp_file)
    
    print("✓ Valid config passes validation")


def test_validate_config_not_loaded():
    """Test validation when config not loaded."""
    config = Config()
    
    try:
        config.validate_config()
        assert False, "Should have raised ConfigurationError"
    except ConfigurationError as e:
        assert "not loaded" in str(e).lower()
    
    print("✓ Validation error when config not loaded")


def test_validate_config_invalid_vault_url():
    """Test validation with invalid vault URL."""
    config = Config()
    
    # Create config with non-string URL
    with tempfile.NamedTemporaryFile(mode='w', suffix='.yml', delete=False) as f:
        test_config = {
            'vault': {
                'url': 12345,  # Invalid: should be string
            },
            'test_secret': []
        }
        yaml.dump(test_config, f)
        temp_file = f.name
    
    try:
        config.load_secrets_config(Path(temp_file))
        config.validate_config()
        assert False, "Should have raised ConfigurationError"
    except ConfigurationError as e:
        assert "must be a string" in str(e)
    finally:
        os.unlink(temp_file)
    
    print("✓ Invalid vault URL detected")


def test_validate_config_invalid_secrets():
    """Test validation with invalid secrets config."""
    config = Config()
    
    # Manually set invalid config (simulating edge case)
    config._vault_config = {}
    config._secrets_config = "not a dict"  # Invalid
    
    try:
        config.validate_config()
        assert False, "Should have raised ConfigurationError"
    except ConfigurationError as e:
        assert "must be a dictionary" in str(e)
    
    print("✓ Invalid secrets config detected")


def test_config_singleton():
    """Test global config instance."""
    from secret_management.core.config import get_config, load_config
    
    # Get config instance
    config1 = get_config()
    config2 = get_config()
    
    # Should be same instance
    assert config1 is config2
    
    # Create temporary config file
    with tempfile.NamedTemporaryFile(mode='w', suffix='.yml', delete=False) as f:
        test_config = {
            'vault': {'url': 'http://localhost:8200'},
            'test': []
        }
        yaml.dump(test_config, f)
        temp_file = f.name
    
    try:
        # Test load_config convenience function
        result = load_config(Path(temp_file))
        assert 'vault' in result
        assert 'secrets' in result
        
    finally:
        os.unlink(temp_file)
    
    print("✓ Config singleton works")


if __name__ == "__main__":
    try:
        test_config_initialization()
        test_resolve_absolute_path()
        test_resolve_relative_path()
        test_load_secrets_config()
        test_load_secrets_config_file_not_found()
        test_load_secrets_config_invalid_yaml()
        test_load_secrets_config_not_dict()
        test_get_secret_definition()
        test_validate_config()
        test_validate_config_not_loaded()
        test_validate_config_invalid_vault_url()
        test_validate_config_invalid_secrets()
        test_config_singleton()
        
        print("\n=== All config tests passed! ===")
    except Exception as e:
        print(f"\n✗ Test failed: {e}")
        import traceback
        traceback.print_exc()
        sys.exit(1)
