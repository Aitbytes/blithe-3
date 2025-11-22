"""
Custom exception hierarchy for secret-management module.

Provides structured error handling with clear exception types for different failure modes.
"""


class SecretManagementError(Exception):
    """Base exception for all secret management errors."""
    pass


class ConfigurationError(SecretManagementError):
    """Raised when configuration is invalid or cannot be loaded."""
    pass


class PluginError(SecretManagementError):
    """Base exception for plugin-related errors."""
    pass


class PluginLoadError(PluginError):
    """Raised when a plugin cannot be loaded."""
    pass


class PluginRegistrationError(PluginError):
    """Raised when a plugin cannot be registered."""
    pass


class AuthenticationError(SecretManagementError):
    """Raised when authentication fails."""
    pass


class SecretNotFoundError(SecretManagementError):
    """Raised when a secret cannot be found in any source."""
    pass


class SecretSourceError(SecretManagementError):
    """Raised when a secret source encounters an error."""
    pass


class VaultError(SecretManagementError):
    """Raised when Vault operations fail."""
    pass


class ProvisionError(SecretManagementError):
    """Raised when secret provisioning fails."""
    pass