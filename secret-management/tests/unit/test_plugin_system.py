"""
Integration tests for the plugin system.

Tests plugin loading, registration, health checks, dependency validation,
and full secret retrieval workflows.
"""

import sys
import os
import tempfile
from pathlib import Path

# Add the project root to the path so we can import core
sys.path.insert(0, os.path.join(os.path.dirname(__file__), '../..'))

from secret_management.core.plugin_manager import PluginManager
from secret_management.core.plugins import SecretSource, AuthMethod, PluginRegistry
from secret_management.core.exceptions import PluginError, PluginLoadError


class MockSource(SecretSource):
    """Mock secret source for testing."""
    
    @property
    def name(self) -> str:
        return "mock_source"
    
    def fetch(self, config, context=None):
        return "mock_secret_value"
    
    def can_provision(self):
        return True
    
    def _do_provision(self, config, value, context=None):
        return True


class MockAuthMethod(AuthMethod):
    """Mock auth method for testing."""
    
    @property
    def name(self) -> str:
        return "mock_auth"
    
    def authenticate(self, config, vault_config, context=None):
        return "mock_token"


class FailingSource(SecretSource):
    """Source that always fails health check."""
    
    @property
    def name(self) -> str:
        return "failing_source"
    
    def fetch(self, config, context=None):
        return None
    
    def can_provision(self):
        return False
    
    def health_check(self):
        return False


class SourceWithDependency(SecretSource):
    """Source that depends on another source."""
    
    @property
    def name(self) -> str:
        return "dependent_source"
    
    @property
    def dependencies(self):
        return ["mock_source"]
    
    def fetch(self, config, context=None):
        return "dependent_value"
    
    def can_provision(self):
        return False


def test_plugin_manager_initialization():
    """Test PluginManager initialization."""
    manager = PluginManager()
    
    # Should have empty registry initially
    assert len(manager.registry.list_sources()) == 0
    assert len(manager.registry.list_auth_methods()) == 0
    
    # Should have empty loaded plugins tracking
    loaded = manager.get_loaded_plugins()
    assert loaded['sources'] == []
    assert loaded['auth_methods'] == []
    
    print("✓ PluginManager initialization works")


def test_register_builtin_plugins():
    """Test registering built-in plugins."""
    manager = PluginManager()
    manager.register_builtin_plugins()
    
    # Should have built-in sources
    sources = manager.registry.list_sources()
    assert "kv-v2" in sources
    assert "file" in sources
    assert "env" in sources
    assert "generate" in sources
    assert "generate_htpasswd" in sources
    
    # Should have built-in auth methods
    auth_methods = manager.registry.list_auth_methods()
    assert "token" in auth_methods
    assert "approle" in auth_methods
    
    # Should track loaded plugins
    loaded = manager.get_loaded_plugins()
    assert len(loaded['sources']) == 5
    assert len(loaded['auth_methods']) == 2
    
    print("✓ Built-in plugin registration works")


def test_register_custom_plugin():
    """Test registering custom plugins."""
    registry = PluginRegistry()
    manager = PluginManager(registry)
    
    # Register custom source
    mock_source = MockSource()
    registry.register_source(mock_source)
    
    # Register custom auth method
    mock_auth = MockAuthMethod()
    registry.register_auth_method(mock_auth)
    
    # Should be retrievable
    assert registry.get_source("mock_source") is mock_source
    assert registry.get_auth_method("mock_auth") is mock_auth
    
    print("✓ Custom plugin registration works")


def test_plugin_loading_from_directory():
    """Test loading plugins from external directories."""
    manager = PluginManager()
    
    # Create temporary directory with a test plugin
    with tempfile.TemporaryDirectory() as temp_dir:
        plugin_file = Path(temp_dir) / "test_plugin.py"
        plugin_file.write_text("""
from secret_management.core.plugins import SecretSource

class TestSource(SecretSource):
    @property
    def name(self):
        return "test_source"
    
    def fetch(self, config, context=None):
        return "test_value"
    
    def can_provision(self):
        return False
""")
        
        # Load plugins from directory
        manager.load_external_plugins(sources_dir=temp_dir)
        
        # Should have loaded the test plugin
        assert "test_source" in manager.registry.list_sources()
        
        # Should track loaded plugin
        loaded = manager.get_loaded_plugins()
        assert "TestSource" in loaded['sources']
    
    print("✓ Plugin loading from directory works")


def test_plugin_loading_nonexistent_directory():
    """Test loading plugins from non-existent directory."""
    manager = PluginManager()
    
    # Should not raise error for non-existent directory
    manager.load_external_plugins(sources_dir="/nonexistent/path")
    
    # Should have no plugins loaded from that directory
    loaded = manager.get_loaded_plugins()
    assert len(loaded['sources']) == 0
    
    print("✓ Non-existent directory handling works")


def test_plugin_loading_invalid_plugin():
    """Test loading invalid plugin files."""
    manager = PluginManager()
    
    # Create temporary directory with invalid plugin
    with tempfile.TemporaryDirectory() as temp_dir:
        # Invalid Python syntax
        plugin_file = Path(temp_dir) / "invalid_plugin.py"
        plugin_file.write_text("invalid python syntax [")
        
        try:
            manager.load_external_plugins(sources_dir=temp_dir)
            assert False, "Should have raised PluginLoadError"
        except PluginLoadError:
            pass  # Expected
    
    print("✓ Invalid plugin file handling works")


def test_plugin_health_check():
    """Test plugin health check functionality."""
    manager = PluginManager()
    
    # Register plugins
    manager.register_builtin_plugins()
    
    # Add a failing plugin
    failing_source = FailingSource()
    manager.registry.register_source(failing_source)
    manager._loaded_plugins['sources'].append("FailingSource")
    
    # Run health check
    health_status = manager.health_check()
    
    # Should have overall degraded status
    assert health_status['overall_status'] == 'degraded'
    
    # Built-in plugins should be healthy (no health_check method = assumed healthy)
    for source_name in ['kv-v2', 'file', 'env', 'generate', 'generate_htpasswd']:
        assert health_status['sources'][source_name]['status'] == 'healthy'
    
    # Failing plugin should be unhealthy
    assert health_status['sources']['failing_source']['status'] == 'unhealthy'
    
    print("✓ Plugin health check works")


def test_plugin_dependency_validation_success():
    """Test successful plugin dependency validation."""
    manager = PluginManager()
    
    # Register plugins with dependency
    mock_source = MockSource()
    dependent_source = SourceWithDependency()
    
    manager.registry.register_source(mock_source)
    manager.registry.register_source(dependent_source)
    
    # Should validate successfully
    errors = manager.validate_plugin_dependencies()
    assert len(errors) == 0
    
    print("✓ Plugin dependency validation (success) works")


def test_plugin_dependency_validation_failure():
    """Test failed plugin dependency validation."""
    manager = PluginManager()
    
    # Register plugin with missing dependency
    dependent_source = SourceWithDependency()
    manager.registry.register_source(dependent_source)
    
    # Should detect missing dependency
    errors = manager.validate_plugin_dependencies()
    assert len(errors) == 1
    assert "depends on missing plugin" in errors[0]
    assert "mock_source" in errors[0]
    
    print("✓ Plugin dependency validation (failure) works")


def test_plugin_directory_tracking():
    """Test plugin directory configuration tracking."""
    manager = PluginManager()
    
    # Load plugins with directories
    with tempfile.TemporaryDirectory() as sources_dir, \
         tempfile.TemporaryDirectory() as auth_dir:
        
        manager.load_external_plugins(
            sources_dir=sources_dir,
            auth_dir=auth_dir
        )
        
        # Should track directories
        directories = manager.get_plugin_directories()
        assert directories['sources'] == sources_dir
        assert directories['auth_methods'] == auth_dir
    
    print("✓ Plugin directory tracking works")


def test_full_secret_retrieval_workflow():
    """Test complete secret retrieval workflow with multiple sources."""
    from secret_management.core.secret_fetcher import SecretFetcher
    from secret_management.core.config import Config
    import tempfile
    import yaml
    
    # Create test config
    with tempfile.NamedTemporaryFile(mode='w', suffix='.yml', delete=False) as f:
        test_config = {
            'vault': {'url': 'http://localhost:8200'},
            'test_secret': [
                {'source': 'env', 'key': 'TEST_SECRET'},
                {'source': 'generate', 'length': 16}
            ]
        }
        yaml.dump(test_config, f)
        config_file = f.name
    
    try:
        # Setup
        config = Config()
        config.load_secrets_config(Path(config_file))
        
        manager = PluginManager()
        manager.register_builtin_plugins()
        
        # Initialize fetcher with required parameters
        fetcher = SecretFetcher(
            plugin_manager=manager,
            vault_client=None,
            vault_addr='http://localhost:8200'
        )
        
        # Test retrieval with env source (should fail and fall back to generate)
        os.environ.pop('TEST_SECRET', None)  # Ensure env var is not set
        
        # Get secret definition
        secret_def = config.get_secret_definition('test_secret')
        assert secret_def is not None, "Secret definition should exist"
        assert isinstance(secret_def, list), "Secret definition should be a list"
        
        result, provisioning_details = fetcher.fetch_secret('test_secret', secret_def, templar=None)
        
        # Should get a generated value (16 chars from alphanumeric set)
        assert result is not None
        assert len(result) == 16
        assert result.isalnum()  # Should be alphanumeric
        
        # Should have provisioning details for non-kv-v2 source
        assert provisioning_details is not None
        assert provisioning_details['source_type'] == 'generate'
        assert provisioning_details['found_at_index'] == 1
        
    finally:
        os.unlink(config_file)
    
    print("✓ Full secret retrieval workflow works")


def test_plugin_registry_isolation():
    """Test that plugin registries are properly isolated."""
    registry1 = PluginRegistry()
    registry2 = PluginRegistry()
    
    # Create custom sources with different names
    class MockSource1(SecretSource):
        @property
        def name(self):
            return "mock1"
        
        def fetch(self, config, context=None):
            return "value1"
        
        def can_provision(self):
            return False
    
    class MockSource2(SecretSource):
        @property
        def name(self):
            return "mock2"
        
        def fetch(self, config, context=None):
            return "value2"
        
        def can_provision(self):
            return False
    
    # Register different plugins in each registry
    registry1.register_source(MockSource1())
    registry2.register_source(MockSource2())
    
    # Should be isolated
    assert "mock1" in registry1.list_sources()
    assert "mock1" not in registry2.list_sources()
    assert "mock2" in registry2.list_sources()
    assert "mock2" not in registry1.list_sources()
    
    print("✓ Plugin registry isolation works")


def test_plugin_duplicate_registration():
    """Test handling of duplicate plugin registration."""
    registry = PluginRegistry()
    
    # Register plugin
    mock1 = MockSource()
    registry.register_source(mock1)
    
    # Register plugin with same name (should overwrite)
    mock2 = MockSource()
    registry.register_source(mock2)
    
    # Should only have one plugin with that name
    assert len(registry.list_sources()) == 1
    assert registry.get_source("mock_source") is mock2
    
    print("✓ Duplicate plugin registration works")


if __name__ == "__main__":
    try:
        test_plugin_manager_initialization()
        test_register_builtin_plugins()
        test_register_custom_plugin()
        test_plugin_loading_from_directory()
        test_plugin_loading_nonexistent_directory()
        test_plugin_loading_invalid_plugin()
        test_plugin_health_check()
        test_plugin_dependency_validation_success()
        test_plugin_dependency_validation_failure()
        test_plugin_directory_tracking()
        test_full_secret_retrieval_workflow()
        test_plugin_registry_isolation()
        test_plugin_duplicate_registration()
        
        print("\n=== All plugin system tests passed! ===")
    except Exception as e:
        print(f"\n✗ Test failed: {e}")
        import traceback
        traceback.print_exc()
        sys.exit(1)
