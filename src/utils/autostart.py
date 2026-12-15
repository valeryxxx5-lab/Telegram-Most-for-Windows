"""
Windows Registry Autostart Manager for Telegram Most.
Manages HKCU\\Software\\Microsoft\\Windows\\CurrentVersion\\Run.
"""

import os
import sys
import logging
from typing import Optional

try:
    import winreg
except ImportError:
    winreg = None

logger = logging.getLogger("TelegramMost.Autostart")

APP_NAME = "TelegramMost"
REG_PATH = r"Software\Microsoft\Windows\CurrentVersion\Run"

class AutostartManager:
    """Controls auto-launch of Telegram Most with Windows."""

    @staticmethod
    def get_executable_command(custom_exe_path: Optional[str] = None) -> str:
        """Determines the launch command line with --minimized flag or delayed_autostart.vbs."""
        if custom_exe_path:
            exe = os.path.abspath(custom_exe_path)
        elif getattr(sys, "frozen", False):
            exe = os.path.abspath(sys.executable)
        else:
            # Script execution mode
            exe = f'"{sys.executable}" "{os.path.abspath(sys.argv[0])}"'
            return f"{exe} --minimized"

        exe_dir = os.path.dirname(exe)
        delayed_vbs = os.path.join(exe_dir, "delayed_autostart.vbs")
        if os.path.exists(delayed_vbs):
            return f'wscript.exe "{delayed_vbs}"'

        return f'"{exe}" --minimized'

    @staticmethod
    def set_autostart(enabled: bool, custom_exe_path: Optional[str] = None) -> bool:
        """
        Enables or disables auto-start with Windows via HKCU Run registry key.
        Returns True on success, False on failure.
        """
        if sys.platform != "win32" or winreg is None:
            logger.info(f"[Non-Windows] Autostart set to {enabled} (simulated)")
            return True

        try:
            key = winreg.OpenKey(
                winreg.HKEY_CURRENT_USER,
                REG_PATH,
                0,
                winreg.KEY_SET_VALUE | winreg.KEY_QUERY_VALUE
            )

            if enabled:
                cmd = AutostartManager.get_executable_command(custom_exe_path)
                winreg.SetValueEx(key, APP_NAME, 0, winreg.REG_SZ, cmd)
                logger.info(f"Autostart enabled in registry: {cmd}")
            else:
                try:
                    winreg.DeleteValue(key, APP_NAME)
                    logger.info("Autostart entry removed from registry.")
                except FileNotFoundError:
                    pass  # Already absent

            winreg.CloseKey(key)
            return True
        except Exception as e:
            logger.error(f"Failed to update Windows autostart registry: {e}")
            return False

    @staticmethod
    def is_autostart_enabled() -> bool:
        """Checks if Telegram Most is currently registered for autostart."""
        if sys.platform != "win32" or winreg is None:
            return False

        try:
            key = winreg.OpenKey(
                winreg.HKEY_CURRENT_USER,
                REG_PATH,
                0,
                winreg.KEY_READ
            )
            val, _ = winreg.QueryValueEx(key, APP_NAME)
            winreg.CloseKey(key)
            return bool(val)
        except (FileNotFoundError, OSError):
            return False
        except Exception as e:
            logger.warning(f"Could not read registry autostart value: {e}")
            return False
