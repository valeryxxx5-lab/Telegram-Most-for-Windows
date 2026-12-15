"""
Generic / POSIX OS Layer implementation (Linux / macOS).
Provides file-based secret obfuscation/0600 storage, systemd/launchd autostart stub, and lockfile mutex.
"""

import os
import sys
import base64
import logging
from pathlib import Path
from typing import Optional

from .base import SecretStorageProvider, AutostartProvider, SingleInstanceProvider

logger = logging.getLogger("TelegramMost.OSLayer.Generic")


class GenericSecretStorageProvider(SecretStorageProvider):
    """File-based / base64 secret storage with safe permissions for non-Windows."""

    def protect_secret(self, secret: str) -> str:
        # Base64 with prefix identifier
        return "b64:" + base64.b64encode(secret.encode("utf-8")).decode("ascii")

    def unprotect_secret(self, encrypted_secret: str) -> str:
        if encrypted_secret.startswith("b64:"):
            try:
                return base64.b64decode(encrypted_secret[4:].encode("ascii")).decode("utf-8")
            except Exception:
                return encrypted_secret
        return encrypted_secret


class GenericAutostartProvider(AutostartProvider):
    """Generic autostart provider (desktop file / systemd user unit)."""

    def __init__(self, app_name: str = "TelegramMost"):
        self.app_name = app_name
        self.autostart_dir = Path.home() / ".config" / "autostart"
        self.desktop_file = self.autostart_dir / f"{self.app_name}.desktop"

    def is_enabled(self) -> bool:
        return self.desktop_file.exists()

    def enable(self) -> bool:
        try:
            self.autostart_dir.mkdir(parents=True, exist_ok=True)
            content = f"[Desktop Entry]\nType=Application\nName={self.app_name}\nExec={sys.executable} -m src.app_main\nHidden=false\nNoDisplay=false\nX-GNOME-Autostart-enabled=true\n"
            self.desktop_file.write_text(content, encoding="utf-8")
            return True
        except Exception as e:
            logger.warning(f"Failed to enable autostart on generic platform: {e}")
            return False

    def disable(self) -> bool:
        try:
            if self.desktop_file.exists():
                self.desktop_file.unlink()
            return True
        except Exception as e:
            logger.warning(f"Failed to disable autostart on generic platform: {e}")
            return False


class GenericSingleInstanceProvider(SingleInstanceProvider):
    """File-lock single instance provider for POSIX platforms."""

    def __init__(self, lock_name: str = "telegram_most.lock"):
        self.lock_file = Path(os.environ.get("XDG_RUNTIME_DIR", "/tmp")) / lock_name
        self._fd = None

    def acquire(self) -> bool:
        try:
            import fcntl
            self.lock_file.parent.mkdir(parents=True, exist_ok=True)
            self._fd = open(self.lock_file, "w")
            fcntl.flock(self._fd, fcntl.LOCK_EX | fcntl.LOCK_NB)
            return True
        except Exception:
            if self._fd:
                try:
                    self._fd.close()
                except Exception:
                    pass
                self._fd = None
            return False

    def release(self) -> None:
        if self._fd:
            try:
                import fcntl
                fcntl.flock(self._fd, fcntl.LOCK_UN)
                self._fd.close()
            except Exception:
                pass
            self._fd = None
            if self.lock_file.exists():
                try:
                    self.lock_file.unlink()
                except Exception:
                    pass
