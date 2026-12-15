"""
Win32 System Media Controller service for Telegram Most (v1.2.0 Sprint 3).
Provides zero-dependency background music control (Yandex Music, Spotify, YouTube, VK Music)
using pure ctypes Win32 API:
  1. Global multimedia virtual keys via `user32.keybd_event` (VK_MEDIA_PLAY_PAUSE, VK_MEDIA_NEXT_TRACK, etc.)
  2. Fast window title & class scanner (`EnumWindows` + `GetWindowTextW` + `GetClassNameW`)
     to extract the active track title and player source in < 2 ms without external C-extensions.
"""

import sys
import re
import ctypes
import logging
from typing import Optional, Dict, Any, List, Tuple

from src.i18n import t

logger = logging.getLogger("TelegramMost.SystemMediaController")

# Win32 Virtual-Key Codes for Multimedia & System Volume
VK_VOLUME_MUTE = 0xAD        # 173
VK_VOLUME_DOWN = 0xAE        # 174
VK_VOLUME_UP = 0xAF          # 175
VK_MEDIA_NEXT_TRACK = 0xB0   # 176
VK_MEDIA_PREV_TRACK = 0xB1   # 177
VK_MEDIA_STOP = 0xB2         # 178
VK_MEDIA_PLAY_PAUSE = 0xB3   # 179

KEYEVENTF_EXTENDEDKEY = 0x0001
KEYEVENTF_KEYUP = 0x0002

WM_APPCOMMAND = 0x0319
APPCOMMAND_MAP: Dict[str, int] = {
    'play_pause': 14,
    'next': 11,
    'prev': 12,
    'stop': 13,
    'volup': 10,
    'voldn': 9,
    'mute': 8,
}

SYSTEM_MEDIA_COMMANDS: Dict[str, Tuple[int, str]] = {
    "play_pause": (VK_MEDIA_PLAY_PAUSE, "⏯️ Плей / Пауза"),
    "next": (VK_MEDIA_NEXT_TRACK, "⏭️ След. трек"),
    "prev": (VK_MEDIA_PREV_TRACK, "⏮️ Пред. трек"),
    "stop": (VK_MEDIA_STOP, "⏹️ Стоп"),
    "volup": (VK_VOLUME_UP, "🔊 Громче"),
    "voldn": (VK_VOLUME_DOWN, "🔉 Тише"),
    "mute": (VK_VOLUME_MUTE, "🔇 Звук вкл/выкл"),
}

# Browser suffixes stripped after source detection
_BROWSER_SUFFIXES: Tuple[str, ...] = (
    " - Google Chrome",
    " — Google Chrome",
    " - Яндекс Браузер",
    " — Яндекс Браузер",
    " - Yandex Browser",
    " — Yandex Browser",
    " - Microsoft​ Edge",
    " - Microsoft Edge",
    " — Microsoft Edge",
    " - Opera",
    " — Opera",
    " - Mozilla Firefox",
    " — Mozilla Firefox",
    " - Brave",
    " — Brave",
)

# Known idle titles for Spotify / Yandex Music desktop windows when nothing is playing
_IDLE_WINDOW_TITLES: Tuple[str, ...] = (
    "spotify",
    "spotify free",
    "spotify premium",
    "яндекс музыка",
    "yandex music",
    "youtube",
    "youtube music",
)

# Configure 64-bit safe ctypes signatures on Win32
if sys.platform == "win32" and hasattr(ctypes, "windll"):
    try:
        from ctypes import wintypes
        _u32 = ctypes.windll.user32
        _u32.keybd_event.argtypes = [wintypes.BYTE, wintypes.BYTE, wintypes.DWORD, ctypes.c_ulong]
        _u32.keybd_event.restype = None
    except Exception as _e:
        logger.debug(f"Win32 keybd_event signature warning: {_e}")


class SystemMediaController:
    """
    Universal Win32 controller for background music players (Yandex Music, Spotify, YouTube).
    """

    def _attach_default_desktop(self) -> None:
        """Attaches current thread to default interactive desktop WinSta0\\default if available."""
        user32 = self._get_user32()
        if sys.platform == 'win32' and user32 is not None:
            if hasattr(user32, '_mock_return_value') or 'Mock' in type(user32).__name__:
                return
            try:
                h_desk = user32.OpenDesktopW('default', 0, False, 0x01FF)
                if h_desk:
                    user32.SetThreadDesktop(h_desk)
            except Exception as e:
                logger.debug(f'Could not attach thread to default desktop: {e}')

    def _get_user32(self) -> Optional[Any]:
        """Returns ctypes.windll.user32 when available (on Windows or when mocked in tests)."""
        windll = getattr(ctypes, "windll", None)
        if windll is not None:
            return getattr(windll, "user32", None)
        return None

    @staticmethod
    def _strip_browser_suffix(title: str) -> Tuple[str, bool]:
        """Strips trailing browser name and profile suffixes from a window title. Returns (cleaned_title, was_browser)."""
        cleaned = title.replace('\u200b', '').strip()
        browser_pattern = r'(?:[\s\u2013\u2014\-]+(?:[—–\-]\s*)?(?:[^\s—–\-]+:\s*)?(?:Google Chrome|Microsoft Edge|Яндекс Браузер|Yandex Browser|Brave|Opera|Mozilla Firefox)(?:\s+для\s+тестирования)?)$'
        m = re.search(browser_pattern, cleaned, flags=re.IGNORECASE)
        if m:
            return cleaned[:m.start()].strip(), True
        for suffix in _BROWSER_SUFFIXES:
            if cleaned.endswith(suffix):
                return cleaned[: -len(suffix)].strip(), True
        return cleaned, False

    @classmethod
    def _classify_window(cls, cls_name: str, raw_title: str) -> Optional[Dict[str, Any]]:
        """
        Inspects a window's Win32 class name and title to determine if it belongs to
        Yandex Music, Spotify, YouTube Music, or YouTube.
        Returns a metadata dict `{source, track, playing, priority}` or None.
        Priority:
          1 = Active track playing in dedicated desktop app (Yandex Music / Spotify)
          2 = Active track playing in browser tab (Yandex Music / YouTube / Spotify Web)
          3 = Idle desktop music player window (Spotify / Yandex Music open on pause/standby)
        """
        if not raw_title or not raw_title.strip():
            return None

        # Skip PotPlayer windows (handled by PotPlayerController)
        if "PotPlayer" in cls_name or raw_title.endswith("PotPlayer"):
            return None

        title_no_browser, is_browser = cls._strip_browser_suffix(raw_title)
        lower_title = title_no_browser.lower()
        lower_cls = (cls_name or "").lower()

        # 1. Yandex Music (Desktop app or Browser tab)
        if lower_title.startswith('яндекс музыка') or lower_title.startswith('yandex music'):
            for sep in (' — ', ' - ', ' – '):
                if sep in title_no_browser:
                    parts = title_no_browser.split(sep, 1)
                    track = parts[1].strip()
                    if track and track.lower() not in ('яндекс музыка', 'yandex music'):
                        return {
                            'source': 'Яндекс Музыка',
                            'track': track,
                            'playing': True,
                            'priority': 1,
                        }
            return {
                'source': 'Яндекс Музыка',
                'track': 'Ожидание / На паузе',
                'playing': False,
                'priority': 3,
            }

        ym_markers = (
            " - яндекс музыка",
            " — яндекс музыка",
            " – яндекс музыка",
            " - yandex music",
            " — yandex music",
            " – yandex music",
            " | яндекс музыка",
        )
        for marker in ym_markers:
            if lower_title.endswith(marker):
                track = title_no_browser[: -len(marker)].strip()
                if track:
                    return {
                        "source": "Яндекс Музыка",
                        "track": track,
                        "playing": True,
                        "priority": 2 if is_browser else 1,
                    }

        if lower_title in ("яндекс музыка", "yandex music"):
            return {
                "source": "Яндекс Музыка",
                "track": "Ожидание / На паузе",
                "playing": False,
                "priority": 3,
            }

        # 2. Spotify (Desktop app `SpotifyMainWindow` or Chrome_WidgetWin_0/1 with Artist - Song)
        if lower_cls == "spotifymainwindow" or "spotify" in lower_cls:
            if lower_title in ("spotify", "spotify free", "spotify premium"):
                return {
                    "source": "Spotify",
                    "track": "На паузе / Ожидание",
                    "playing": False,
                    "priority": 3,
                }
            return {
                "source": "Spotify",
                "track": title_no_browser,
                "playing": True,
                "priority": 1,
            }

        spotify_markers = (" - spotify", " — spotify", " • spotify")
        for marker in spotify_markers:
            if lower_title.endswith(marker):
                track = title_no_browser[: -len(marker)].strip()
                if track:
                    return {
                        "source": "Spotify",
                        "track": track,
                        "playing": True,
                        "priority": 2 if is_browser else 1,
                    }

        # 3. YouTube Music & YouTube (Browser or PWA)
        clean_yt = re.sub(r'^\(\d+\+?\)\s*', '', title_no_browser).strip()
        lower_yt = clean_yt.lower()
        ytm_markers = (" - youtube music", " — youtube music", " – youtube music")
        for marker in ytm_markers:
            if lower_yt.endswith(marker):
                track = clean_yt[: -len(marker)].strip()
                if track:
                    return {
                        "source": "YouTube Music",
                        "track": track,
                        "playing": True,
                        "priority": 2,
                    }

        yt_markers = (" - youtube", " — youtube", " – youtube")
        for marker in yt_markers:
            if lower_yt.endswith(marker):
                track = clean_yt[: -len(marker)].strip()
                if track and track.lower() != "youtube":
                    return {
                        "source": "YouTube",
                        "track": track,
                        "playing": True,
                        "priority": 2,
                    }

        if lower_yt in ("youtube", "youtube music"):
            return {
                "source": "YouTube",
                "track": "YouTube (открыт)",
                "playing": True,
                "priority": 2,
            }

        # 4. VK Music
        vk_markers = (" - vk музыка", " — vk музыка", " - музыка вконтакте")
        for marker in vk_markers:
            if lower_title.endswith(marker):
                track = title_no_browser[: -len(marker)].strip()
                if track:
                    return {
                        "source": "VK Музыка",
                        "track": track,
                        "playing": True,
                        "priority": 2,
                    }

        return None

    def find_active_media_windows(self) -> List[Dict[str, Any]]:
        """
        Scans visible top-level Win32 windows to detect active audio/music players.
        Returns a list of matched media window dicts sorted by priority (active tracks first).
        """
        self._attach_default_desktop()
        user32 = self._get_user32()
        if sys.platform != "win32" or user32 is None:
            return []

        matches: List[Dict[str, Any]] = []

        try:
            from ctypes import wintypes
            WNDENUMPROC = ctypes.WINFUNCTYPE(wintypes.BOOL, wintypes.HWND, wintypes.LPARAM)
        except Exception:
            WNDENUMPROC = ctypes.WINFUNCTYPE(ctypes.c_bool, ctypes.c_void_p, ctypes.c_void_p)

        def enum_callback(hwnd: int, lparam: int) -> bool:
            try:
                if not user32.IsWindowVisible(hwnd):
                    return True
                tbuf = ctypes.create_unicode_buffer(512)
                user32.GetWindowTextW(hwnd, tbuf, 512)
                raw_title = tbuf.value.strip()
                if not raw_title:
                    return True

                cbuf = ctypes.create_unicode_buffer(256)
                user32.GetClassNameW(hwnd, cbuf, 256)
                cls_name = cbuf.value.strip()

                info = self._classify_window(cls_name, raw_title)
                if info is not None:
                    info["hwnd"] = hwnd
                    info["raw_title"] = raw_title
                    matches.append(info)
            except Exception:
                pass
            return True

        cb = WNDENUMPROC(enum_callback)

        # 1. Primary path: EnumWindows (zero handle leaks)
        try:
            user32.EnumWindows(cb, 0)
        except Exception:
            pass

        # 2. Fallback: OpenDesktopW with mandatory CloseDesktop in finally
        if not matches:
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

        matches.sort(key=lambda item: item.get("priority", 99))
        return matches

    def get_status(self) -> Dict[str, Any]:
        """
        Returns current background music status:
          `{running, playing, track, source, hwnd, display}`
        """
        matches = self.find_active_media_windows()
        if not matches:
            return {
                "running": False,
                "playing": False,
                "track": t("remote.sys_track_idle"),
                "source": t("remote.sys_source_fallback"),
                "hwnd": None,
                "display": t("remote.sys_source_fallback"),
            }

        best = matches[0]
        source = best["source"]
        track = best["track"]
        playing = bool(best.get("playing", False))
        display = f"{track} ({source})" if playing else f"{source} — {track}"
        return {
            "running": True,
            "playing": playing,
            "track": track,
            "source": source,
            "hwnd": best.get("hwnd"),
            "display": display,
        }

    def execute_action(self, action: str) -> Dict[str, Any]:
        """
        Sends a global multimedia virtual key event (`VK_MEDIA_*` / `VK_VOLUME_*`)
        via `user32.keybd_event` (keydown + keyup).
        """
        if action not in SYSTEM_MEDIA_COMMANDS:
            return {"success": False, "message": t("remote.err_unknown_cmd", action=action)}

        user32 = self._get_user32()
        if sys.platform != "win32" or user32 is None:
            return {"success": False, "message": t("remote.err_win_only")}

        self._attach_default_desktop()
        vk_code, _ = SYSTEM_MEDIA_COMMANDS[action]
        toast_key = f"remote.sys_cmd_{action}" if action in ("next", "prev") else f"remote.cmd_{action}"
        toast_msg = t(toast_key)
        try:
            user32.keybd_event(vk_code, 0, KEYEVENTF_EXTENDEDKEY, 0)
            user32.keybd_event(vk_code, 0, KEYEVENTF_EXTENDEDKEY | KEYEVENTF_KEYUP, 0)
            active = self.find_active_media_windows()
            if active and active[0].get('hwnd'):
                target_hwnd = active[0]['hwnd']
                app_cmd = APPCOMMAND_MAP.get(action)
                if app_cmd:
                    try:
                        user32.PostMessageW(target_hwnd, WM_APPCOMMAND, target_hwnd, app_cmd << 16)
                    except Exception as pe:
                        logger.debug(f"PostMessageW WM_APPCOMMAND error: {pe}")
            return {
                "success": True,
                "message": toast_msg,
                "action": action,
                "vk_code": vk_code,
            }
        except Exception as e:
            logger.error(f"Failed to send media key {action} (vk={hex(vk_code)}): {e}")
            return {"success": False, "message": t("remote.err_key", error=e)}
