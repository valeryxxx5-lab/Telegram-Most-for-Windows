"""
Filesystem security helpers for Telegram Most for Windows.
Standalone module to avoid circular imports between bridge_core, config_manager, and services.
"""

import logging
import os
import subprocess
import sys
from pathlib import Path
from typing import Any

logger = logging.getLogger("TelegramMost.FsSecurity")


def restrict_file_permissions(path: Any) -> None:
    """Restricts file permissions to current user only on Windows using absolute System32 icacls."""
    if sys.platform != "win32":
        return
    try:
        p = Path(path).resolve()
        if not p.exists():
            return
        username = os.environ.get("USERNAME")
        if not username:
            return
        flags = getattr(subprocess, "CREATE_NO_WINDOW", 0x08000000)
        system_root = os.environ.get("SystemRoot", r"C:\Windows")
        icacls_exe = os.path.join(system_root, "System32", "icacls.exe")
        if not os.path.isfile(icacls_exe):
            icacls_exe = "icacls"

        cmd = [
            icacls_exe,
            str(p),
            "/inheritance:r",
            "/grant:r",
            f"{username}:F",
        ]
        res = subprocess.run(
            cmd,
            stdout=subprocess.DEVNULL,
            stderr=subprocess.DEVNULL,
            creationflags=flags,
            timeout=2.0,
            check=False,
        )
        if res.returncode != 0:
            logger.debug(f"icacls returned non-zero code {res.returncode} for {p}")
    except Exception as ex:
        logger.debug(f"Failed to restrict file permissions on {path}: {ex}")


_restrict_file_permissions = restrict_file_permissions
