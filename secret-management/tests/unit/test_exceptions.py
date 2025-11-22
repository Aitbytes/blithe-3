"""
Unit tests for core.exceptions module.

Tests the custom exception hierarchy and error handling.
"""

import sys
import os

# Add the project root to the path so we can import core
sys.path.insert(0, os.path.join(os.path.dirname(__file__), '../..'))

from secret_management.core.exceptions import (
    SecretManagementError,
    ConfigurationError,
    PluginError,
    PluginLoadError,
    PluginRegistrationError,
    AuthenticationError,
    SecretNotFoundError,
    SecretSourceError,
    VaultError,
    ProvisionError
)


def test_exception_hierarchy():
    """Test that all exceptions inherit from SecretManagementError."""
    assert issubclass(ConfigurationError, SecretManagementError)
    assert issubclass(PluginError, SecretManagementError)
    assert issubclass(PluginLoadError, PluginError)
    assert issubclass(PluginRegistrationError, PluginError)
    assert issubclass(AuthenticationError, SecretManagementError)
    assert issubclass(SecretNotFoundError, SecretManagementError)
    assert issubclass(SecretSourceError, SecretManagementError)
    assert issubclass(VaultError, SecretManagementError)
    assert issubclass(ProvisionError, SecretManagementError)
    print("✓ All exceptions have correct hierarchy")


def test_exception_instantiation():
    """Test that all exceptions can be instantiated with messages."""
    exceptions = [
        (SecretManagementError, "base error"),
        (ConfigurationError, "config error"),
        (PluginError, "plugin error"),
        (PluginLoadError, "load error"),
        (PluginRegistrationError, "registration error"),
        (AuthenticationError, "auth error"),
        (SecretNotFoundError, "not found error"),
        (SecretSourceError, "source error"),
        (VaultError, "vault error"),
        (ProvisionError, "provision error"),
    ]
    
    for exc_class, message in exceptions:
        try:
            raise exc_class(message)
        except SecretManagementError as e:
            assert str(e) == message
            assert isinstance(e, SecretManagementError)
    
    print("✓ All exceptions can be instantiated and caught")


def test_exception_catching():
    """Test that specific exceptions can be caught separately."""
    
    # Test ConfigurationError can be caught separately
    try:
        raise ConfigurationError("config issue")
    except ConfigurationError as e:
        assert str(e) == "config issue"
    except SecretManagementError:
        assert False, "Should not catch as base exception"
    
    # Test AuthenticationError can be caught separately
    try:
        raise AuthenticationError("auth failed")
    except AuthenticationError as e:
        assert str(e) == "auth failed"
    except SecretManagementError:
        assert False, "Should not catch as base exception"
    
    # Test SecretNotFoundError can be caught separately
    try:
        raise SecretNotFoundError("secret not found")
    except SecretNotFoundError as e:
        assert str(e) == "secret not found"
    except SecretManagementError:
        assert False, "Should not catch as base exception"
    
    print("✓ Specific exceptions can be caught separately")


def test_plugin_error_subclasses():
    """Test PluginError subclass relationships."""
    
    # Test PluginLoadError
    try:
        raise PluginLoadError("failed to load")
    except PluginLoadError as e:
        assert isinstance(e, PluginError)
        assert isinstance(e, SecretManagementError)
        assert str(e) == "failed to load"
    
    # Test PluginRegistrationError
    try:
        raise PluginRegistrationError("failed to register")
    except PluginRegistrationError as e:
        assert isinstance(e, PluginError)
        assert isinstance(e, SecretManagementError)
        assert str(e) == "failed to register"
    
    # Can catch both as PluginError
    errors_caught = []
    for error_class in [PluginLoadError, PluginRegistrationError]:
        try:
            raise error_class("test")
        except PluginError:
            errors_caught.append(error_class.__name__)
    
    assert len(errors_caught) == 2
    assert "PluginLoadError" in errors_caught
    assert "PluginRegistrationError" in errors_caught
    
    print("✓ PluginError subclasses work correctly")


def test_error_messages():
    """Test that error messages are properly preserved."""
    
    test_cases = [
        (ConfigurationError, "Invalid YAML syntax"),
        (AuthenticationError, "Token expired"),
        (SecretNotFoundError, "Secret 'db_password' not found"),
        (VaultError, "Vault is sealed"),
        (ProvisionError, "Failed to write to Vault"),
    ]
    
    for exc_class, message in test_cases:
        try:
            raise exc_class(message)
        except SecretManagementError as e:
            assert str(e) == message
            assert message in str(e)
    
    print("✓ Error messages are properly preserved")


def test_exception_with_context():
    """Test exceptions can carry additional context."""
    
    try:
        raise ConfigurationError("Config file not found", {"path": "/etc/secrets.yml"})
    except ConfigurationError as e:
        assert "Config file not found" in str(e)
        # Exceptions should still be catchable
        assert isinstance(e, SecretManagementError)
    
    print("✓ Exceptions work with additional context")


if __name__ == "__main__":
    try:
        test_exception_hierarchy()
        test_exception_instantiation()
        test_exception_catching()
        test_plugin_error_subclasses()
        test_error_messages()
        test_exception_with_context()
        
        print("\n=== All exception tests passed! ===")
    except Exception as e:
        print(f"\n✗ Test failed: {e}")
        import traceback
        traceback.print_exc()
        sys.exit(1)
