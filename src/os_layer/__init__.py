"""
Cross-platform OS abstraction layer for Telegram Most.
Automatically dispatches to Windows, macOS, or Generic implementations based on sys.platform.
"""

import sys
from .base import SecretStorageProvider, AutostartProvider, SingleInstanceProvider


def get_secret_storage_provider() -> SecretStorageProvider:
    """Returns the platform-specific secret storage provider."""
    if sys.platform == "win32":
        from .windows import WindowsSecretStorageProvider
        return WindowsSecretStorageProvider()
    else:
        from .generic import GenericSecretStorageProvider
        return GenericSecretStorageProvider()


def get_autostart_provider(app_name: str = "TelegramMost") -> AutostartProvider:
    """Returns the platform-specific autostart provider."""
    if sys.platform == "win32":
        from .windows import WindowsAutostartProvider
        return WindowsAutostartProvider(app_name=app_name)
    else:
        from .generic import GenericAutostartProvider
        return GenericAutostartProvider(app_name=app_name)


def get_single_instance_provider(mutex_name: str = "Global\\TelegramMost_SingleInstance_Mutex") -> SingleInstanceProvider:
    """Returns the platform-specific single instance provider."""
    if sys.platform == "win32":
        from .windows import WindowsSingleInstanceProvider
        return WindowsSingleInstanceProvider(mutex_name=mutex_name)
    else:
        from .generic import GenericSingleInstanceProvider
        return GenericSingleInstanceProvider(lock_name="telegram_most.lock")


__all__ = [
    "SecretStorageProvider",
    "AutostartProvider",
    "SingleInstanceProvider",
    "get_secret_storage_provider",
    "get_autostart_provider",
    "get_single_instance_provider",
]
