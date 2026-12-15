"""
FFmpeg Automated On-Demand Downloader for Telegram Most v1.0.
Downloads, strictly verifies SHA-256 integrity, and extracts static FFmpeg release (n7.1)
into bin/ffmpeg.exe without bloating distribution package.
Recommended system installation alternative: winget install Gyan.FFmpeg
"""

import sys
import os
import shutil
import zipfile
import hashlib
import logging
import threading
import urllib.request
import urllib.error
from pathlib import Path
from typing import Optional, Dict

logger = logging.getLogger("TelegramMost.FFmpegDownloader")

# Fixed release tag and immutable URL
FFMPEG_RELEASE_TAG = "n7.1"
FFMPEG_RELEASE_URL = "https://github.com/GyanD/codexffmpeg/releases/download/7.1/ffmpeg-7.1-essentials_build.zip"

# Known valid SHA-256 hashes for static releases (hex) - mandatory check
KNOWN_RELEASE_HASHES: Dict[str, str] = {
    "n7.1-win64": "fa7d4d7e795db0e2503f49f105f46ed5852386f0cfdd819899be3b65ebde24fc",
}

_DOWNLOAD_LOCK = threading.Lock()


def calculate_sha256(file_path: Path) -> str:
    """Calculates SHA-256 checksum of a file."""
    hasher = hashlib.sha256()
    with open(file_path, "rb") as f:
        while True:
            chunk = f.read(65536)
            if not chunk:
                break
            hasher.update(chunk)
    return hasher.hexdigest().lower()


def download_file(url: str, dest_path: Path, timeout: float = 120.0) -> bool:
    """Downloads a file with custom headers and timeout."""
    req = urllib.request.Request(
        url,
        headers={"User-Agent": f"TelegramMost-FFmpegDownloader/1.0 ({sys.platform})"},
    )
    try:
        with urllib.request.urlopen(req, timeout=timeout) as response, open(dest_path, "wb") as out_file:
            shutil.copyfileobj(response, out_file)
        return True
    except Exception as e:
        logger.warning(f"Download failed from {url}: {e}")
        if dest_path.exists():
            try:
                dest_path.unlink()
            except Exception:
                pass
        return False


def ensure_ffmpeg_available(target_dir: Optional[Path] = None) -> Optional[Path]:
    """
    Ensures a valid ffmpeg binary exists in target directory.
    Downloads and extracts if missing. Thread-safe with concurrency lock.
    """
    with _DOWNLOAD_LOCK:
        if target_dir is None:
            root = Path(__file__).resolve().parent.parent
            bin_dir = root / "bin"
        else:
            bin_dir = Path(target_dir)

        bin_dir.mkdir(parents=True, exist_ok=True)
        exe_name = "ffmpeg.exe" if sys.platform == "win32" else "ffmpeg"
        target_exe = bin_dir / exe_name

        if target_exe.exists() and target_exe.stat().st_size > 1000000:
            logger.info(f"FFmpeg already present and valid at: {target_exe}")
            return target_exe

        logger.info(f"Downloading static FFmpeg ({FFMPEG_RELEASE_TAG}) on-demand to {bin_dir}...")
        zip_tmp = bin_dir / "ffmpeg_temp.zip"

        try:
            # 1. Download fixed release
            success = download_file(FFMPEG_RELEASE_URL, zip_tmp)
            if not success or not zip_tmp.exists():
                raise RuntimeError(
                    f"Failed to download FFmpeg {FFMPEG_RELEASE_TAG} archive from release URL. "
                    f"Please install via: winget install Gyan.FFmpeg"
                )

            # 2. Strict SHA-256 verification against known immutable release hash (mandatory)
            file_hash = calculate_sha256(zip_tmp)
            logger.info(f"Downloaded FFmpeg archive SHA-256: {file_hash}")
            release_key = f"{FFMPEG_RELEASE_TAG}-win64"
            expected_hash = KNOWN_RELEASE_HASHES.get(release_key)
            if not expected_hash:
                raise PermissionError(
                    f"No trusted SHA-256 hash defined for release '{release_key}'. Aborting extraction for safety."
                )
            if file_hash.lower() != expected_hash.lower():
                raise PermissionError(
                    f"FFmpeg archive SHA-256 mismatch! Expected {expected_hash}, got {file_hash}. Aborting extraction for safety."
                )

            with zipfile.ZipFile(zip_tmp, "r") as zf:
                corrupt = zf.testzip()
                if corrupt:
                    raise ValueError(f"Corrupt zip archive detected at member: {corrupt}")

                # 3. Extract executable
                found = False
                for member in zf.namelist():
                    if member.endswith("bin/ffmpeg.exe") or member.endswith("ffmpeg.exe") or member.endswith("bin/ffmpeg"):
                        with zf.open(member) as src, open(target_exe, "wb") as dst:
                            shutil.copyfileobj(src, dst)
                        found = True
                        break

            if found and target_exe.exists() and target_exe.stat().st_size > 1000000:
                logger.info(f"Successfully installed FFmpeg: {target_exe} ({round(target_exe.stat().st_size / (1024*1024), 2)} MB)")
                return target_exe
            else:
                if target_exe.exists():
                    target_exe.unlink()
                raise RuntimeError("Failed to extract valid ffmpeg binary from archive.")

        except Exception as e:
            logger.error(f"Error during FFmpeg download/extraction: {e}")
            if target_exe.exists() and target_exe.stat().st_size < 1000000:
                try:
                    target_exe.unlink()
                except Exception:
                    pass
            return None
        finally:
            if zip_tmp.exists():
                try:
                    zip_tmp.unlink()
                except Exception:
                    pass


def download_ffmpeg() -> None:
    """CLI runner function."""
    res = ensure_ffmpeg_available()
    if res:
        print(f"FFmpeg is ready at: {res}")
    else:
        print("FFmpeg installation failed. Please check network connection or run 'winget install Gyan.FFmpeg'.")


if __name__ == "__main__":
    download_ffmpeg()
