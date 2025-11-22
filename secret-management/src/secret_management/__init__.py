"""Secret Management Package - Multi-purpose secret management for Ansible and Terraform."""

__version__ = "1.0.0"
__author__ = "Your Name"
__email__ = "your.email@example.com"

from .core.secret_processor import SecretProcessor

__all__ = ["SecretProcessor"]
