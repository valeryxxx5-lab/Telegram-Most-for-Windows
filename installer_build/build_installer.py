"""
Inno Setup 6 Installer Build Automation for Telegram Most for Windows.
Compiles dist/TelegramMost into a single standalone Setup.exe with
user/admin privilege choice, destination directory picker, 6 languages,
built-in setup hints, autostart option, and Windows uninstaller.
"""

import hashlib
import os
import re
import shutil
import subprocess
import sys
from pathlib import Path
from typing import Optional


def _read_app_version(project_root: Path) -> str:
    updater_py = project_root / "src" / "services" / "updater.py"
    if updater_py.exists():
        text = updater_py.read_text(encoding="utf-8", errors="ignore")
        m = re.search(r'^__version__\s*=\s*"([^"]+)"', text, re.MULTILINE)
        if m:
            return m.group(1).strip()
    return "1.6.0"


def _find_iscc() -> Optional[Path]:
    which_iscc = shutil.which("ISCC") or shutil.which("iscc")
    if which_iscc:
        return Path(which_iscc)

    candidates = [
        Path.home() / "AppData" / "Local" / "Programs" / "Inno Setup 6" / "ISCC.exe",
        Path(os.environ.get("LOCALAPPDATA", "")) / "Programs" / "Inno Setup 6" / "ISCC.exe",
        Path(r"C:\Program Files (x86)\Inno Setup 6\ISCC.exe"),
        Path(r"C:\Program Files\Inno Setup 6\ISCC.exe"),
    ]
    for cand in candidates:
        if cand.exists() and cand.is_file():
            return cand
    return None


def _compute_sha256(path: Path) -> str:
    h = hashlib.sha256()
    with open(path, "rb") as f:
        while chunk := f.read(65536):
            h.update(chunk)
    return h.hexdigest()


def main() -> int:
    installer_root = Path(__file__).resolve().parent
    project_root = installer_root.parent
    dist_dir = project_root / "dist" / "TelegramMost"
    iss_file = installer_root / "TelegramMost.iss"

    app_version = _read_app_version(project_root)

    if not (dist_dir / "TelegramMost.exe").exists():
        print(f"[ERROR] Built application not found at: {dist_dir / 'TelegramMost.exe'}")
        print("        Run `python build_exe.py` first.")
        return 1

    if not iss_file.exists():
        print(f"[ERROR] Inno Setup script not found at: {iss_file}")
        return 1

    iscc = _find_iscc()
    if not iscc:
        print("[ERROR] Inno Setup 6 compiler (ISCC.exe) not found.")
        return 1

    out_dir = installer_root / "dist"
    out_dir.mkdir(parents=True, exist_ok=True)
    expected_exe = out_dir / f"Telegram_Most_v{app_version}_Setup.exe"

    print(f"=== Building Telegram Most for Windows v{app_version} Installer ===")
    print(f"ISCC compiler : {iscc}")
    print(f"Source bundle : {dist_dir}")
    print(f"Output target : {expected_exe}")

    cmd = [
        str(iscc),
        f"/DAppVersion={app_version}",
        f"/DSourceDir={dist_dir}",
        str(iss_file),
    ]
    res = subprocess.run(cmd, cwd=str(installer_root))
    if res.returncode != 0:
        print(f"[ERROR] ISCC compilation failed with exit code {res.returncode}")
        return res.returncode

    if not expected_exe.exists() or expected_exe.stat().st_size == 0:
        print(f"[ERROR] Expected Setup executable missing or empty: {expected_exe}")
        return 1

    sha = _compute_sha256(expected_exe)
    size_bytes = expected_exe.stat().st_size
    print(f"\n[SUCCESS] Installer built: {expected_exe}")
    print(f"Size   : {size_bytes:,} bytes ({size_bytes / (1024 * 1024):.2f} MB)")
    print(f"SHA256 : {sha}")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
