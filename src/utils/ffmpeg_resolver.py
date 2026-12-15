"""
FFmpeg Resolver for Telegram Most.
Locates portable ffmpeg.exe, validates functionality, and injects into os.environ["PATH"].
"""

import os
import sys
import shutil
import logging
import subprocess
from pathlib import Path
from typing import Optional, List

logger = logging.getLogger("TelegramMost.FFmpegResolver")

class FFmpegResolver:
    """Discovers, validates, and injects bundled or system FFmpeg into PATH."""

    @staticmethod
    def get_candidate_paths() -> List[Path]:
        """Returns list of paths where ffmpeg.exe might be located."""
        candidates: List[Path] = []
        exe_name = "ffmpeg.exe" if sys.platform == "win32" else "ffmpeg"

        # 1. Next to bundled exe (PyInstaller _MEIPASS)
        if hasattr(sys, "_MEIPASS"):
            candidates.append(Path(sys._MEIPASS) / "bin" / exe_name)
            candidates.append(Path(sys._MEIPASS) / exe_name)

        # 2. Next to executable or project root
        app_dir = Path(sys.executable).parent if getattr(sys, "frozen", False) else Path(__file__).resolve().parent.parent.parent
        candidates.append(app_dir / "bin" / exe_name)
        candidates.append(app_dir / exe_name)

        # 3. %LOCALAPPDATA%\TelegramMost\bin\ffmpeg.exe
        if sys.platform == "win32":
            localappdata = os.environ.get("LOCALAPPDATA", "")
            if localappdata:
                candidates.append(Path(localappdata) / "TelegramMost" / "bin" / exe_name)

        # 4. System PATH
        system_ffmpeg = shutil.which(exe_name)
        if system_ffmpeg:
            candidates.append(Path(system_ffmpeg))

        return candidates

    @classmethod
    def validate_binary(cls, binary_path: Path) -> bool:
        """Executes ffmpeg -version to verify binary integrity."""
        if not binary_path.exists() or not binary_path.is_file():
            return False

        try:
            creationflags = 0
            if sys.platform == "win32":
                creationflags = subprocess.CREATE_NO_WINDOW if hasattr(subprocess, "CREATE_NO_WINDOW") else 0x08000000

            res = subprocess.run(
                [str(binary_path), "-version"],
                capture_output=True,
                text=True,
                timeout=5,
                creationflags=creationflags
            )
            return res.returncode == 0 and "ffmpeg version" in res.stdout.lower()
        except Exception as e:
            logger.warning(f"Validation failed for {binary_path}: {e}")
            return False

    @classmethod
    def resolve_and_inject(cls, allow_download: bool = False) -> Optional[Path]:
        """
        Finds the first valid ffmpeg, prepends its directory to PATH,
        and returns its Path object. If allow_download is True, downloads on-demand.
        """
        for candidate in cls.get_candidate_paths():
            if candidate.exists() and candidate.is_file():
                if cls.validate_binary(candidate):
                    bin_dir = str(candidate.parent)
                    current_path = os.environ.get("PATH", "")
                    if bin_dir not in current_path:
                        os.environ["PATH"] = bin_dir + os.pathsep + current_path
                        logger.info(f"Injected FFmpeg directory into PATH: {bin_dir}")
                    return candidate

        if allow_download:
            try:
                from tools.download_ffmpeg import ensure_ffmpeg_available
                downloaded = ensure_ffmpeg_available()
                if downloaded and downloaded.is_file() and cls.validate_binary(downloaded):
                    bin_dir = str(downloaded.parent)
                    current_path = os.environ.get("PATH", "")
                    if bin_dir not in current_path:
                        os.environ["PATH"] = bin_dir + os.pathsep + current_path
                        logger.info(f"Injected downloaded FFmpeg directory into PATH: {bin_dir}")
                    return downloaded
            except Exception as de:
                logger.warning(f"On-demand FFmpeg download failed: {de}")

        logger.warning("No functional FFmpeg binary was discovered.")
        return None

    @classmethod
    def is_available(cls) -> bool:
        """Checks if ffmpeg is currently runnable from PATH."""
        exe_name = "ffmpeg.exe" if sys.platform == "win32" else "ffmpeg"
        return shutil.which(exe_name) is not None