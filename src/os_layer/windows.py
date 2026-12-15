"""
Windows OS Layer implementation.
Provides Windows Data Protection API (DPAPI), HKCU Run Registry, and Win32 Mutex.
"""

import sys
import logging
from typing import Optional

from .base import SecretStorageProvider, AutostartProvider, SingleInstanceProvider

logger = logging.getLogger("TelegramMost.OSLayer.Windows")


class WindowsSecretStorageProvider(SecretStorageProvider):
    """Windows DPAPI (CryptProtectData / CryptUnprotectData) provider."""

    def protect_secret(self, secret: str) -> str:
        from src.utils.dpapi_helper import protect_secret
        return protect_secret(secret)

    def unprotect_secret(self, encrypted_secret: str) -> str:
        from src.utils.dpapi_helper import unprotect_secret
        return unprotect_secret(encrypted_secret)


class WindowsAutostartProvider(AutostartProvider):
    """Windows HKCU Registry Run key provider (H-03)."""

    def __init__(self, app_name: str = "TelegramMost"):
        self.app_name = app_name

    def is_enabled(self) -> bool:
        from src.utils.autostart import AutostartManager
        return bool(AutostartManager.is_autostart_enabled())

    def enable(self) -> bool:
        from src.utils.autostart import AutostartManager
        return bool(AutostartManager.set_autostart(True))

    def disable(self) -> bool:
        from src.utils.autostart import AutostartManager
        return bool(AutostartManager.set_autostart(False))


class WindowsSingleInstanceProvider(SingleInstanceProvider):
    """Win32 Named Mutex (CreateMutexW) + lockfile provider (H-03)."""

    def __init__(self, mutex_name: str = "Global\\TelegramMost_SingleInstance_Mutex", lock_dir: Optional[str] = None):
        self.mutex_name = mutex_name
        self.lock_dir = lock_dir
        self._mutex = None

    def acquire(self) -> bool:
        from src.utils.single_instance import SingleInstance
        self._mutex = SingleInstance(lock_dir=self.lock_dir, mutex_name=self.mutex_name)
        return bool(self._mutex.acquire())

    def release(self) -> None:
        if self._mutex:
            self._mutex.release()
            self._mutex = None
