"""
Base abstraction layer for cross-platform OS services.
Defines contracts for secret storage, autostart management, and single-instance locks.
"""

from abc import ABC, abstractmethod


class SecretStorageProvider(ABC):
    """Abstract contract for hardware/OS-backed encrypted secret storage."""

    @abstractmethod
    def protect_secret(self, secret: str) -> str:
        """Encrypts plaintext secret into secure base64 string."""
        pass

    @abstractmethod
    def unprotect_secret(self, encrypted_secret: str) -> str:
        """Decrypts base64 ciphertext back to plaintext secret."""
        pass


class AutostartProvider(ABC):
    """Abstract contract for operating system startup persistence."""

    @abstractmethod
    def is_enabled(self) -> bool:
        """Returns True if the application is set to launch on OS boot."""
        pass

    @abstractmethod
    def enable(self) -> bool:
        """Enables launching the application on OS startup."""
        pass

    @abstractmethod
    def disable(self) -> bool:
        """Disables launching the application on OS startup."""
        pass


class SingleInstanceProvider(ABC):
    """Abstract contract for system-wide single instance mutex/lock."""

    @abstractmethod
    def acquire(self) -> bool:
        """Attempts to acquire the single-instance lock. Returns True if successful."""
        pass

    @abstractmethod
    def release(self) -> None:
        """Releases the single-instance lock."""
        pass
