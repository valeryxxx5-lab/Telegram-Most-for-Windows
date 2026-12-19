"""
PyInstaller Build Automation Script for Telegram Most for Windows.
Configures onedir build, hidden imports, icon, resource bundling and bloatware exclusion.
"""

import os
import re
import sys
import shutil
import datetime
import subprocess
from pathlib import Path


def _read_app_version(root: Path) -> str:
    updater_py = root / "src" / "services" / "updater.py"
    if updater_py.exists():
        m = re.search(r'^__version__\s*=\s*"([^"]+)"', updater_py.read_text(encoding="utf-8", errors="ignore"), re.MULTILINE)
        if m:
            return m.group(1).strip()
    return "1.6.0"


def _write_version_info_file(root: Path, version_str: str) -> Path:
    parts = [int(x) for x in re.findall(r"\d+", version_str)[:3]]
    while len(parts) < 3:
        parts.append(0)
    ver_tuple = (parts[0], parts[1], parts[2], 0)
    ver_4 = f"{ver_tuple[0]}.{ver_tuple[1]}.{ver_tuple[2]}.{ver_tuple[3]}"
    build_dir = root / "build"
    build_dir.mkdir(parents=True, exist_ok=True)
    version_file = build_dir / "version_info.txt"
    content = f"""# UTF-8
VSVersionInfo(
  ffi=FixedFileInfo(
    filevers={ver_tuple},
    prodvers={ver_tuple},
    mask=0x3f,
    flags=0x0,
    OS=0x40004,
    fileType=0x1,
    subtype=0x0,
    date=(0, 0)
  ),
  kids=[
    StringFileInfo(
      [
        StringTable(
          '040904B0',
          [
            StringStruct('CompanyName', 'Telegram Most Project'),
            StringStruct('FileDescription', 'Telegram Most for Windows'),
            StringStruct('FileVersion', '{ver_4}'),
            StringStruct('InternalName', 'TelegramMost'),
            StringStruct('LegalCopyright', 'MIT License'),
            StringStruct('OriginalFilename', 'TelegramMost.exe'),
            StringStruct('ProductName', 'Telegram Most for Windows'),
            StringStruct('ProductVersion', '{version_str}')
          ]
        )
      ]
    ),
    VarFileInfo([VarStruct('Translation', [1033, 1200])])
  ]
)
"""
    version_file.write_text(content, encoding="utf-8")
    return version_file

def clean_bytecode(root: Path):
    """Purges all compiled .pyc and .pyo bytecode files and __pycache__ directories prior to building.
    NEVER deletes .pyd files (compiled C-extensions).
    """
    count_dirs = 0
    count_files = 0
    for p in root.rglob("__pycache__"):
        if "dist" in p.parts or "build" in p.parts:
            continue
        if p.is_dir():
            shutil.rmtree(p, ignore_errors=True)
            count_dirs += 1
    for p in root.rglob("*.py[co]"):
        if "dist" in p.parts or "build" in p.parts:
            continue
        try:
            p.unlink()
            count_files += 1
        except OSError:
            pass
    print(f"[CLEANUP] Purged {count_dirs} __pycache__ dirs and {count_files} .pyc/.pyo files.")

def build():
    root = Path(__file__).resolve().parent
    clean_bytecode(root)
    app_version = _read_app_version(root)
    version_info_file = _write_version_info_file(root, app_version)
    entry_point = os.path.join("src", "app_main.py")
    icon_file = os.path.join("assets", "icons", "app.ico")
    assets_data = f"assets{os.pathsep}assets"
    bin_data = f"bin{os.pathsep}bin"

    cmd = [
        sys.executable, "-m", "PyInstaller",
        "--name=TelegramMost",
        "--noconsole",
        "--onedir",
        f"--icon={icon_file}",
        f"--version-file={version_info_file}",
        f"--add-data={assets_data}",
    ]
    # Exclude external GPL binaries (ffmpeg.exe) from baseline MIT package.
    # Users can install via `winget install Gyan.FFmpeg` or on-demand `tools/download_ffmpeg.py`.
    bin_readme = os.path.join("bin", "README_FFMPEG.txt")
    if os.path.exists(bin_readme):
        cmd.append(f"--add-data={bin_readme}{os.pathsep}bin")

    cmd.extend([
        "--hidden-import=src",
        "--hidden-import=src.i18n",
        "--hidden-import=src.i18n.ru",
        "--hidden-import=src.i18n.en",
        "--hidden-import=src.i18n.de",
        "--hidden-import=src.i18n.uk",
        "--hidden-import=src.config_manager",
        "--hidden-import=src.bridge_core",
        "--hidden-import=src.services.userbot_watcher",
        "--hidden-import=src.services.pairing_manager",
        "--hidden-import=src.services.stt_provider",
        "--hidden-import=src.services.potplayer_controller",
        "--hidden-import=src.services.media_library",
        "--hidden-import=src.services.system_media_controller",
        "--hidden-import=src.services.updater",
        "--hidden-import=src.services.hermes_backend",
        "--hidden-import=yaml",
        "--hidden-import=src.gateway.server",
        "--hidden-import=src.gateway.security",
        "--hidden-import=src.streaming.telegram_stream",
        "--hidden-import=src.mcp.stdio_server",
        "--hidden-import=src.os_layer",
        "--hidden-import=src.os_layer.windows",
        "--hidden-import=src.os_layer.generic",
        "--hidden-import=aiohttp",
        "--hidden-import=pyrogram",
        "--hidden-import=tgcrypto",
        "--hidden-import=src.watchdog_service",
        "--hidden-import=src.ui.tray_controller",
        "--hidden-import=src.ui.settings_window",
        "--hidden-import=src.ui.log_viewer",
        "--hidden-import=src.utils.single_instance",
        "--hidden-import=src.utils.autostart",
        "--hidden-import=src.utils.ffmpeg_resolver",
        "--hidden-import=src.utils.message_splitter",
        "--hidden-import=src.utils.dpapi_helper",
        "--hidden-import=src.utils.fs_security",
        "--hidden-import=src.i18n",
        "--hidden-import=src.i18n.ru",
        "--hidden-import=src.i18n.en",
        "--hidden-import=src.i18n.de",
        "--hidden-import=src.i18n.uk",
        "--hidden-import=src.i18n.zh",
        "--hidden-import=src.i18n.es",
        "--hidden-import=_socket",
        "--hidden-import=_ssl",
        "--hidden-import=_hashlib",
        "--hidden-import=_asyncio",
        "--hidden-import=_multiprocessing",
        "--hidden-import=_overlapped",
        "--hidden-import=_queue",
        "--hidden-import=select",
        "--hidden-import=sqlite3",
        "--hidden-import=httpx",
        "--hidden-import=edge_tts",
        "--hidden-import=speech_recognition",
        "--hidden-import=psutil",
        "--hidden-import=pystray",
        "--hidden-import=pystray._win32",
        "--hidden-import=pystray._util",
        "--hidden-import=pystray._base",
        "--hidden-import=PIL",
        "--hidden-import=PIL.IcoImagePlugin",
        "--hidden-import=PIL.PngImagePlugin",
        "--hidden-import=winrt.runtime",
        "--hidden-import=winrt.windows.foundation",
        "--hidden-import=winrt.windows.foundation.collections",
        "--hidden-import=winrt.windows.storage.streams",
        "--hidden-import=winrt.windows.media.control",
        "--collect-submodules=winrt",
        "--collect-binaries=winrt",
        # Exclude unnecessary heavy packages
        "--exclude-module=setuptools",
        "--exclude-module=distutils",
        "--exclude-module=pip",
        "--exclude-module=mypy",
        "--exclude-module=mypyc",
        "--exclude-module=matplotlib",
        "--exclude-module=scipy",
        "--exclude-module=pandas",
        "--exclude-module=numpy",
        "--exclude-module=IPython",
        "--exclude-module=jupyter",
        "--exclude-module=test",
        "--exclude-module=unittest",
        "--clean",
        "-y",
        str(entry_point)
    ])

    print("Running PyInstaller build:")
    print(" ".join(cmd))
    res = subprocess.run(cmd, cwd=str(root))
    if res.returncode == 0:
        dist_target = root / "dist" / "TelegramMost"
        internal_target = dist_target / "_internal"
        
        # Ensure uv / standalone CPython DLLs (*.pyd, *.dll) are bundled
        base_prefix = Path(sys.base_prefix)
        py_dlls = base_prefix / "DLLs"
        if py_dlls.exists() and internal_target.exists():
            for item in py_dlls.glob("*.pyd"):
                shutil.copy2(item, internal_target / item.name)
            for item in py_dlls.glob("*.dll"):
                shutil.copy2(item, internal_target / item.name)
            print(f"[BUNDLE] Copied Python C-extensions from {py_dlls} -> {internal_target}")

        for vbs in ["delayed_autostart.vbs", "start_now.vbs"]:
            vbs_src = root / vbs
            if vbs_src.exists():
                shutil.copy2(vbs_src, dist_target / vbs)
                print(f"[BUNDLE] Copied {vbs} -> {dist_target}")
        tools_dist = dist_target / "tools"
        tools_dist.mkdir(parents=True, exist_ok=True)
        apply_vbs = root / "tools" / "apply_update.vbs"
        if apply_vbs.exists():
            shutil.copy2(apply_vbs, tools_dist / "apply_update.vbs")
            print(f"[BUNDLE] Copied tools/apply_update.vbs -> {tools_dist}")
        build_ts = datetime.datetime.now().strftime("%Y-%m-%d %H:%M:%S")
        (dist_target / "VERSION.txt").write_text(
            f"Telegram Most for Windows v{app_version}\nBuild Date: {build_ts}\n",
            encoding="utf-8",
        )
        print(f"[BUNDLE] Wrote VERSION.txt (v{app_version}) -> {dist_target}")
        print("\n[SUCCESS] PyInstaller build completed successfully. Output in dist/TelegramMost/")
    else:
        print(f"\n[ERROR] PyInstaller build failed with exit code: {res.returncode}")
        sys.exit(res.returncode)

if __name__ == "__main__":
    build()
