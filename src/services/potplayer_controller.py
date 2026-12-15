"""
Win32 PotPlayer Media Controller service for Telegram Most (v1.2.0).
Provides zero-latency media playback control using pure ctypes Windows API
(PostMessageW / WM_COMMAND) with fullscreen launch polling and media file validation.
"""

import os
import sys
import time
import ctypes
import logging
import subprocess
from pathlib import Path
from typing import Optional, Dict, Any, List, Tuple, Set

from src.i18n import t

logger = logging.getLogger("TelegramMost.PotPlayerController")

# Windows constants
WM_COMMAND = 0x0111
WM_CLOSE = 0x0010

# PotPlayer command codes
CMD_PLAY_PAUSE = 10014    # Toggle Play / Pause (Space)
CMD_STOP = 20002          # Stop playback
CMD_PREV = 10123          # Previous track / file (Page Up)
CMD_NEXT = 10124          # Next track / file (Page Down)
CMD_REWIND_5S = 10059     # Jump back 5 sec (Left Arrow)
CMD_FORWARD_5S = 10060    # Jump forward 5 sec (Right Arrow)
CMD_REWIND_30S = 10061    # Jump back 30 sec (Ctrl + Left Arrow)
CMD_FORWARD_30S = 10062   # Jump forward 30 sec (Ctrl + Right Arrow)
CMD_VOLUME_UP = 10035     # Volume up (Up Arrow)
CMD_VOLUME_DOWN = 10036   # Volume down (Down Arrow)
CMD_MUTE = 10037          # Mute on/off (M)
CMD_AUDIO_TRACK = 10173   # Audio stream selection / cycle
CMD_SUBTITLES = 10126     # Display subtitles on/off (Alt+H)
CMD_FULLSCREEN = 10013    # Full screen on/off (Enter)

COMMAND_MAP: Dict[str, Tuple[int, str]] = {
    "play_pause": (CMD_PLAY_PAUSE, "⏯️ Плей / Пауза"),
    "stop": (CMD_STOP, "⏹️ Стоп"),
    "prev": (CMD_PREV, "⏮️ Пред. серия"),
    "next": (CMD_NEXT, "⏭️ След. серия"),
    "rw5": (CMD_REWIND_5S, "⏪ Перемотка -5с"),
    "ff5": (CMD_FORWARD_5S, "⏩ Перемотка +5с"),
    "rw30": (CMD_REWIND_30S, "⏪ Перемотка -30с"),
    "ff30": (CMD_FORWARD_30S, "⏩ Перемотка +30с"),
    "volup": (CMD_VOLUME_UP, "🔊 Громче"),
    "voldn": (CMD_VOLUME_DOWN, "🔉 Тише"),
    "mute": (CMD_MUTE, "🔇 Звук вкл/выкл"),
    "audio": (CMD_AUDIO_TRACK, "🗣 Смена озвучки"),
    "subs": (CMD_SUBTITLES, "💬 Субтитры вкл/выкл"),
    "fullscreen": (CMD_FULLSCREEN, "⛶ Полный экран"),
}

DEFAULT_POTPLAYER_PATHS: List[str] = [
    r"C:\Program Files\DAUM\PotPlayer\PotPlayerMini64.exe",
    r"C:\Program Files\DAUM\PotPlayer\PotPlayerMini.exe",
    r"C:\Program Files (x86)\DAUM\PotPlayer\PotPlayerMini.exe",
]

ALLOWED_VIDEO_EXTENSIONS: Set[str] = {
    ".mkv", ".mp4", ".avi", ".ts", ".m4v", ".mov", ".webm", ".wmv", ".flv", ".mpg", ".mpeg", ".m2ts"
}

# Configure 64-bit safe signatures on Win32
if sys.platform == "win32" and hasattr(ctypes, "windll"):
    try:
        from ctypes import wintypes
        _user32 = ctypes.windll.user32
        _user32.PostMessageW.argtypes = [wintypes.HWND, wintypes.UINT, wintypes.WPARAM, wintypes.LPARAM]
        _user32.PostMessageW.restype = wintypes.BOOL
        _user32.SendMessageW.argtypes = [wintypes.HWND, wintypes.UINT, wintypes.WPARAM, wintypes.LPARAM]
        _user32.SendMessageW.restype = ctypes.c_longlong if ctypes.sizeof(ctypes.c_void_p) == 8 else ctypes.c_long
        _user32.IsWindowVisible.argtypes = [wintypes.HWND]
        _user32.IsWindowVisible.restype = wintypes.BOOL
        _user32.GetClassNameW.argtypes = [wintypes.HWND, wintypes.LPWSTR, ctypes.c_int]
        _user32.GetClassNameW.restype = ctypes.c_int
        _user32.GetWindowTextW.argtypes = [wintypes.HWND, wintypes.LPWSTR, ctypes.c_int]
        _user32.GetWindowTextW.restype = ctypes.c_int
        _user32.OpenDesktopW.argtypes = [wintypes.LPCWSTR, wintypes.DWORD, wintypes.BOOL, wintypes.DWORD]
        _user32.OpenDesktopW.restype = wintypes.HANDLE
        _user32.CloseDesktop.argtypes = [wintypes.HANDLE]
        _user32.CloseDesktop.restype = wintypes.BOOL
        _WNDENUMPROC = ctypes.WINFUNCTYPE(wintypes.BOOL, wintypes.HWND, wintypes.LPARAM)
        _user32.EnumWindows.argtypes = [_WNDENUMPROC, wintypes.LPARAM]
        _user32.EnumWindows.restype = wintypes.BOOL
        _user32.EnumDesktopWindows.argtypes = [wintypes.HANDLE, _WNDENUMPROC, wintypes.LPARAM]
        _user32.EnumDesktopWindows.restype = wintypes.BOOL
    except Exception as _e:
        logger.debug(f"Win32 ctypes initialization warning: {_e}")


class PotPlayerController:
    """Zero-dependency Win32 controller for PotPlayer media player."""

    def __init__(self, custom_path: Optional[str] = None):
        self.custom_path = custom_path

    def _get_user32(self) -> Optional[Any]:
        """Returns ctypes.windll.user32 when available (on Windows or when mocked in tests)."""
        windll = getattr(ctypes, "windll", None)
        if windll is not None:
            return getattr(windll, "user32", None)
        return None

    def find_potplayer_hwnd(self) -> Optional[int]:
        """Finds main PotPlayer window handle using ctypes Windows API without handle leaks."""
        user32 = self._get_user32()
        if sys.platform != "win32" or user32 is None:
            return None

        pot_hwnds: List[int] = []
        fallback_hwnds: List[int] = []

        try:
            from ctypes import wintypes
            WNDENUMPROC = ctypes.WINFUNCTYPE(wintypes.BOOL, wintypes.HWND, wintypes.LPARAM)
        except Exception:
            WNDENUMPROC = ctypes.WINFUNCTYPE(ctypes.c_bool, ctypes.c_void_p, ctypes.c_void_p)

        def enum_callback(hwnd: int, lparam: int) -> bool:
            try:
                if user32.IsWindowVisible(hwnd):
                    buf = ctypes.create_unicode_buffer(256)
                    user32.GetClassNameW(hwnd, buf, 256)
                    cls_name = buf.value
                    if cls_name in ("PotPlayer64", "PotPlayer"):
                        pot_hwnds.append(hwnd)
                    elif "PotPlayer" in cls_name:
                        fallback_hwnds.append(hwnd)
            except Exception:
                pass
            return True

        cb = WNDENUMPROC(enum_callback)

        # 1. Primary path: EnumWindows (zero handle allocations)
        try:
            user32.EnumWindows(cb, 0)
        except Exception:
            pass

        # 2. Fallback: OpenDesktopW with mandatory CloseDesktop in finally
        if not pot_hwnds and not fallback_hwnds:
            h_desk = None
            try:
                h_desk = user32.OpenDesktopW("default", 0, False, 0x01FF)
                if h_desk:
                    user32.EnumDesktopWindows(h_desk, cb, 0)
            except Exception:
                pass
            finally:
                if h_desk:
                    try:
                        user32.CloseDesktop(h_desk)
                    except Exception:
                        pass

        candidates = pot_hwnds if pot_hwnds else fallback_hwnds
        if not candidates:
            return None

        # Prefer window with active title (playback or standby window)
        for h in candidates:
            if self.get_window_title(h):
                return h
        return candidates[0]

    def get_window_title(self, hwnd: int) -> str:
        """Retrieves and cleans window title of the PotPlayer instance."""
        user32 = self._get_user32()
        if not hwnd or sys.platform != "win32" or user32 is None:
            return ""
        buf = ctypes.create_unicode_buffer(512)
        user32.GetWindowTextW(hwnd, buf, 512)
        title = buf.value.strip()

        # Clean trailing PotPlayer signatures
        suffixes = (" - PotPlayer Rus", " - PotPlayer 64 bit", " - PotPlayer 32 bit", " - PotPlayer")
        for suffix in suffixes:
            if title.endswith(suffix):
                title = title[:-len(suffix)].strip()
                break
        return title

    def get_status(self) -> Dict[str, Any]:
        """Returns current PotPlayer running status and active video title."""
        hwnd = self.find_potplayer_hwnd()
        if not hwnd:
            return {"running": False, "title": t("remote.pot_title_stopped"), "hwnd": None, "state": "stopped"}
        title = self.get_window_title(hwnd)
        state_str = "running"
        user32 = self._get_user32()
        if sys.platform == "win32" and user32 is not None:
            try:
                # POT_GET_PLAY_STATUS = 20486 via WM_USER = 1024
                st = user32.SendMessageW(hwnd, 1024, 20486, 0)
                if st == 1:
                    state_str = "paused"
                elif st == 2:
                    state_str = "playing"
                elif st in (-1, 0):
                    state_str = "stopped"
            except Exception:
                pass
        return {
            "running": True,
            "title": title or t("remote.pot_title_idle"),
            "hwnd": hwnd,
            "state": state_str
        }

    def execute_action(self, action: str) -> Dict[str, Any]:
        """Executes a command on PotPlayer via PostMessageW."""
        if action == "launch":
            return self.launch_potplayer()

        if action == "close_player":
            hwnd = self.find_potplayer_hwnd()
            if not hwnd:
                return {"success": False, "message": t("remote.err_not_running")}
            user32 = self._get_user32()
            if user32 is None:
                return {"success": False, "message": t("remote.err_win_only")}
            ok = user32.PostMessageW(hwnd, WM_CLOSE, 0, 0)
            if ok:
                return {"success": True, "message": t("remote.msg_closing")}
            return {"success": False, "message": t("remote.err_close_fail")}

        if action not in COMMAND_MAP:
            return {"success": False, "message": t("remote.err_unknown_cmd", action=action)}

        hwnd = self.find_potplayer_hwnd()
        if not hwnd:
            return {"success": False, "message": t("remote.err_not_running")}

        user32 = self._get_user32()
        if user32 is None:
            return {"success": False, "message": t("remote.err_win_only")}

        cmd_code, _ = COMMAND_MAP[action]
        toast_msg = t(f"remote.cmd_{action}")
        ok = user32.PostMessageW(hwnd, WM_COMMAND, cmd_code, 0)
        if ok:
            return {"success": True, "message": toast_msg}
        return {"success": False, "message": t("remote.err_send_cmd")}

    def launch_potplayer(
        self,
        file_path: Optional[str] = None,
        fullscreen: bool = False,
        poll_timeout: float = 3.0,
        poll_interval: float = 0.25,
    ) -> Dict[str, Any]:
        """
        Launches PotPlayer (optionally opening a specific media file and entering fullscreen).
        Validates file existence and extension when file_path is provided (D4 hardening).
        Polls up to poll_timeout seconds for HWND appearance when fullscreen=True.
        """
        validated_file: Optional[str] = None
        if file_path is not None:
            cand = Path(file_path)
            if not cand.exists() or not cand.is_file():
                return {"success": False, "message": t("remote.err_file_not_found", name=cand.name)}
            ext = cand.suffix.lower()
            if ext not in ALLOWED_VIDEO_EXTENSIONS:
                return {"success": False, "message": t("remote.err_bad_ext", ext=ext)}
            validated_file = str(cand.resolve())

        exe_path = self._resolve_potplayer_exe()
        if not exe_path:
            return {"success": False, "message": t("remote.err_exe_not_found")}

        try:
            was_running_hwnd = self.find_potplayer_hwnd()
            cmd = [exe_path]
            if validated_file:
                cmd.append(validated_file)
            flags = getattr(subprocess, "DETACHED_PROCESS", 0x00000008) | getattr(
                subprocess, "CREATE_NEW_PROCESS_GROUP", 0x00000200
            )
            subprocess.Popen(cmd, creationflags=flags)

            target_hwnd = was_running_hwnd
            if fullscreen and poll_timeout > 0:
                deadline = time.monotonic() + poll_timeout
                while time.monotonic() < deadline:
                    target_hwnd = self.find_potplayer_hwnd()
                    if target_hwnd:
                        break
                    time.sleep(min(poll_interval, max(0.01, deadline - time.monotonic())))

                if target_hwnd:
                    user32 = self._get_user32()
                    if user32 is not None and not was_running_hwnd:
                        try:
                            user32.PostMessageW(target_hwnd, WM_COMMAND, CMD_FULLSCREEN, 0)
                        except Exception as e:
                            logger.debug(f"Fullscreen PostMessageW warning: {e}")

            if validated_file:
                return {
                    "success": True,
                    "message": t("remote.msg_started_file", name=Path(validated_file).name),
                    "file_path": validated_file,
                    "hwnd": target_hwnd,
                }
            return {"success": True, "message": t("remote.msg_launching"), "hwnd": target_hwnd}
        except Exception as e:
            return {"success": False, "message": t("remote.err_launch", error=e)}

    def _resolve_potplayer_exe(self) -> Optional[str]:
        if self.custom_path and Path(self.custom_path).is_file():
            return str(self.custom_path)
        for p in DEFAULT_POTPLAYER_PATHS:
            if Path(p).is_file():
                return p
        if sys.platform == "win32":
            try:
                import winreg
                for root in [winreg.HKEY_LOCAL_MACHINE, winreg.HKEY_CURRENT_USER]:
                    # Check DAUM vendor keys
                    for sub in [r"SOFTWARE\DAUM\PotPlayer", r"SOFTWARE\DAUM\PotPlayer64"]:
                        for access in [winreg.KEY_READ, winreg.KEY_READ | getattr(winreg, "KEY_WOW64_32KEY", 0x0200)]:
                            try:
                                with winreg.OpenKey(root, sub, 0, access) as k:
                                    cand = winreg.QueryValueEx(k, "ProgramPath")[0]
                                    if cand and Path(cand).is_file():
                                        return str(cand)
                            except OSError:
                                pass
                    # Check Windows App Paths registered executables
                    for app_exe in ["PotPlayerMini64.exe", "PotPlayerMini.exe", "PotPlayer64.exe", "PotPlayer.exe"]:
                        sub = rf"SOFTWARE\Microsoft\Windows\CurrentVersion\App Paths\{app_exe}"
                        for access in [winreg.KEY_READ, winreg.KEY_READ | getattr(winreg, "KEY_WOW64_32KEY", 0x0200)]:
                            try:
                                with winreg.OpenKey(root, sub, 0, access) as k:
                                    cand, _ = winreg.QueryValueEx(k, "")
                                    if cand and Path(cand).is_file():
                                        return str(cand)
                            except OSError:
                                pass
            except Exception:
                pass
        return None
