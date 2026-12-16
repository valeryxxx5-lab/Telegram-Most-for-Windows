"""
Win32 System Media Controller service for Telegram Most (v1.2.0 Sprint 3).
Provides zero-dependency background music control (Yandex Music, Spotify, YouTube, VK Music)
using pure ctypes Win32 API:
  1. Global multimedia virtual keys via `user32.keybd_event` (VK_MEDIA_PLAY_PAUSE, VK_MEDIA_NEXT_TRACK, etc.)
  2. Fast window title & class scanner (`EnumWindows` + `GetWindowTextW` + `GetClassNameW`)
     to extract the active track title and player source in < 2 ms without external C-extensions.
"""

import os
import sys
import re
import time
import asyncio
import concurrent.futures
import ctypes
import logging
import subprocess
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
VK_ESCAPE = 0x1B             # 27
VK_F = 0x46                  # 70
SCAN_ESCAPE = 0x01
SCAN_F = 0x21
SW_RESTORE = 9

KEYEVENTF_EXTENDEDKEY = 0x0001
KEYEVENTF_KEYUP = 0x0002

_BROWSER_SOURCES = frozenset({
    "edge", "chrome", "vivaldi", "brave", "opera", "firefox", "youtube", "youtube music"
})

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
    Universal Win32 + Windows SMTC controller for background music players
    (Yandex Music, Spotify, YouTube, Edge, Chrome, etc.).
    """

    def __init__(self):
        self._selected_app_id: Optional[str] = None

    def _is_win32_mocked(self) -> bool:
        """Returns True if ctypes.windll.user32 is mocked (preserves legacy unit test behavior)."""
        user32 = self._get_user32()
        if user32 is None:
            return True
        return hasattr(user32, "_mock_return_value") or "Mock" in type(user32).__name__

    @staticmethod
    def _run_coro_sync(coro_fn, timeout: float = 2.0):
        """Runs a short async WinRT helper safely whether or not an event loop is already running."""
        try:
            asyncio.get_running_loop()
            has_loop = True
        except RuntimeError:
            has_loop = False

        if not has_loop:
            return asyncio.run(coro_fn())

        with concurrent.futures.ThreadPoolExecutor(max_workers=1) as pool:
            fut = pool.submit(asyncio.run, coro_fn())
            return fut.result(timeout=timeout)

    @staticmethod
    def _format_smtc_source_name(app_id: str) -> Optional[str]:
        """Maps a Windows SMTC SourceAppUserModelId to a clean human label; returns None if excluded."""
        raw = str(app_id or "").strip()
        low = raw.lower()
        if not low or "potplayer" in low:
            return None
        if "yandex" in low and ("music" in low or "музыка" in low):
            return "Яндекс Музыка"
        if "spotify" in low:
            return "Spotify"
        if "msedge" in low or "edge" in low:
            return "Edge"
        if "chrome" in low:
            return "Chrome"
        if "vivaldi" in low:
            return "Vivaldi"
        if "brave" in low:
            return "Brave"
        if "opera" in low:
            return "Opera"
        if "firefox" in low:
            return "Firefox"
        clean = raw.split("!")[0].rsplit("\\", 1)[-1]
        if clean.lower().endswith(".exe"):
            clean = clean[:-4]
        return clean or raw

    @staticmethod
    def _smtc_sort_key(item: Dict[str, Any]) -> Tuple[int, str]:
        low = item.get("app_id", "").lower()
        if "yandex" in low or "spotify" in low:
            rank = 0
        else:
            rank = 1
        return (rank, low)

    @staticmethod
    async def _get_smtc_manager():
        import winrt.windows.media.control as wmc
        return await wmc.GlobalSystemMediaTransportControlsSessionManager.request_async()

    def _list_smtc_sessions_sync(self) -> List[Dict[str, Any]]:
        if sys.platform != "win32":
            return []

        async def _query():
            mgr = await self._get_smtc_manager()
            if mgr is None:
                return []
            raw_sessions = list(mgr.get_sessions() or [])
            items: List[Dict[str, Any]] = []
            for s in raw_sessions:
                app_id = str(getattr(s, "source_app_user_model_id", "") or "").strip()
                source_name = self._format_smtc_source_name(app_id)
                if not source_name:
                    continue
                playing = False
                try:
                    pb = s.get_playback_info()
                    # PlaybackStatus: 4 == PLAYING
                    playing = int(getattr(pb, "playback_status", 0) or 0) == 4
                except Exception:
                    pass
                title = ""
                artist = ""
                try:
                    props = await s.try_get_media_properties_async()
                    if props is not None:
                        title = str(getattr(props, "title", "") or "").strip()
                        artist = str(getattr(props, "artist", "") or "").strip()
                except Exception:
                    pass
                if artist and title:
                    track = f"{artist} — {title}"
                else:
                    track = title or artist or source_name
                items.append({
                    "app_id": app_id,
                    "source": source_name,
                    "track": track,
                    "artist": artist,
                    "playing": playing,
                    "is_selected": False,
                })
            return items

        try:
            items = self._run_coro_sync(_query, timeout=2.5)
        except Exception as e:
            logger.debug(f"WinRT SMTC query skipped: {e}")
            return []

        if not items:
            return []

        items.sort(key=self._smtc_sort_key)

        # Resolve active selection: explicit user choice if still present, else first playing, else first
        selected_idx: Optional[int] = None
        if self._selected_app_id:
            for idx, it in enumerate(items):
                if it["app_id"] == self._selected_app_id:
                    selected_idx = idx
                    break
        if selected_idx is None:
            for idx, it in enumerate(items):
                if it["playing"]:
                    selected_idx = idx
                    break
        if selected_idx is None:
            selected_idx = 0

        items[selected_idx]["is_selected"] = True
        return items

    def list_media_sessions(self) -> List[Dict[str, Any]]:
        """Returns active Windows SMTC media sessions with selected flag."""
        if self._is_win32_mocked():
            return []
        return self._list_smtc_sessions_sync()

    def select_session(self, app_id: str) -> Optional[Dict[str, Any]]:
        """Targets future playback actions (play/pause/next/prev/stop) at a specific SMTC app_id."""
        self._selected_app_id = app_id
        for item in self.list_media_sessions():
            if item["app_id"] == app_id:
                return item
        source = self._format_smtc_source_name(app_id)
        if source:
            return {
                "app_id": app_id,
                "source": source,
                "track": source,
                "artist": "",
                "playing": False,
                "is_selected": True,
            }
        return None

    def _execute_smtc_action_sync(self, action: str, preferred_app_id: Optional[str]) -> Optional[Dict[str, Any]]:
        """Dispatches play_pause/next/prev/stop directly to the chosen Windows SMTC session."""
        if sys.platform != "win32" or action not in ("play_pause", "next", "prev", "stop"):
            return None

        async def _dispatch():
            mgr = await self._get_smtc_manager()
            if mgr is None:
                return None
            raw_sessions = list(mgr.get_sessions() or [])
            candidates = []
            for s in raw_sessions:
                app_id = str(getattr(s, "source_app_user_model_id", "") or "").strip()
                source = self._format_smtc_source_name(app_id)
                if not source:
                    continue
                playing = False
                try:
                    pb = s.get_playback_info()
                    playing = int(getattr(pb, "playback_status", 0) or 0) == 4
                except Exception:
                    pass
                candidates.append((app_id, source, playing, s))

            if not candidates:
                return None

            candidates.sort(key=lambda c: (0 if ("yandex" in c[0].lower() or "spotify" in c[0].lower()) else 1, c[0].lower()))
            chosen = None
            if preferred_app_id:
                for c in candidates:
                    if c[0] == preferred_app_id:
                        chosen = c
                        break
            if chosen is None:
                for c in candidates:
                    if c[2]:
                        chosen = c
                        break
            if chosen is None:
                chosen = candidates[0]

            target_app_id, target_source, _, sess = chosen
            if action == "play_pause":
                ok = await sess.try_toggle_play_pause_async()
            elif action == "next":
                ok = await sess.try_skip_next_async()
            elif action == "prev":
                ok = await sess.try_skip_previous_async()
            elif action == "stop":
                ok = await sess.try_stop_async()
            else:
                ok = False

            if ok:
                return {"ok": True, "app_id": target_app_id, "source": target_source}
            return None

        try:
            return self._run_coro_sync(_dispatch, timeout=2.5)
        except Exception as e:
            logger.debug(f"WinRT SMTC dispatch failed for {action}: {e}")
            return None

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
        sessions = self.list_media_sessions()
        if sessions:
            selected = next((s for s in sessions if s.get("is_selected")), sessions[0])
            source = selected["source"]
            track = selected["track"]
            playing = bool(selected.get("playing", False))
            display = f"{track} ({source})"
            return {
                "running": True,
                "playing": playing,
                "track": track,
                "source": source,
                "app_id": selected.get("app_id"),
                "sessions": sessions,
                "hwnd": None,
                "display": display,
            }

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

    def is_video_browser_active(self) -> bool:
        """Returns True if the active selected player is a browser/YouTube source supporting fullscreen."""
        sessions = self.list_media_sessions()
        if sessions:
            selected = next((s for s in sessions if s.get("is_selected")), sessions[0])
            return str(selected.get("source") or "").lower() in _BROWSER_SOURCES
        try:
            st = self.get_status()
            return bool(st.get("running")) and str(st.get("source") or "").lower() in _BROWSER_SOURCES
        except Exception:
            return False

    def _find_browser_window_hwnd(self, preferred_source: Optional[str] = None) -> Optional[int]:
        """Finds a visible browser window HWND (preferring YouTube + active browser source)."""
        user32 = self._get_user32()
        if sys.platform != "win32" or user32 is None:
            return None

        try:
            from ctypes import wintypes
            WNDENUMPROC = ctypes.WINFUNCTYPE(wintypes.BOOL, wintypes.HWND, wintypes.LPARAM)
        except Exception:
            WNDENUMPROC = ctypes.WINFUNCTYPE(ctypes.c_bool, ctypes.c_void_p, ctypes.c_void_p)

        pref_low = str(preferred_source or "").strip().lower()
        pref_map = {
            "edge": ("microsoft edge", "edge"),
            "chrome": ("google chrome", "chrome"),
            "vivaldi": ("vivaldi",),
            "brave": ("brave",),
            "opera": ("opera",),
            "firefox": ("mozilla firefox", "firefox"),
        }
        pref_tokens = pref_map.get(pref_low, (pref_low,) if pref_low else ())
        all_browser_tokens = (
            "microsoft edge", "google chrome", "яндекс браузер",
            "yandex browser", "vivaldi", "brave", "opera", "mozilla firefox",
        )
        candidates: List[Tuple[int, int]] = []

        def _enum_cb(hwnd: int, lparam: int) -> bool:
            try:
                if not user32.IsWindowVisible(hwnd):
                    return True
                tbuf = ctypes.create_unicode_buffer(512)
                user32.GetWindowTextW(hwnd, tbuf, 512)
                raw_title = tbuf.value.strip()
                if not raw_title:
                    return True
                low_title = raw_title.lower()
                if "potplayer" in low_title or "telegram" in low_title:
                    return True

                has_yt = "youtube" in low_title
                matches_pref = any(tok and tok in low_title for tok in pref_tokens)
                matches_any_browser = any(tok in low_title for tok in all_browser_tokens)

                if has_yt and matches_pref:
                    candidates.append((1, hwnd))
                elif has_yt:
                    candidates.append((2, hwnd))
                elif matches_pref:
                    candidates.append((3, hwnd))
                elif not pref_tokens and matches_any_browser:
                    candidates.append((4, hwnd))
            except Exception:
                pass
            return True

        cb = WNDENUMPROC(_enum_cb)
        try:
            user32.EnumWindows(cb, 0)
        except Exception:
            pass

        if not candidates:
            return None
        candidates.sort(key=lambda item: item[0])
        return candidates[0][1]

    def _focus_window(self, hwnd: int) -> None:
        """Restores (if minimized) and brings target browser window to foreground."""
        user32 = self._get_user32()
        if sys.platform != "win32" or user32 is None or not hwnd:
            return
        attached = False
        fg_tid = 0
        cur_tid = 0
        try:
            if user32.IsIconic(hwnd):
                user32.ShowWindow(hwnd, SW_RESTORE)
        except Exception:
            pass
        try:
            fg_hwnd = user32.GetForegroundWindow()
            kernel32 = getattr(getattr(ctypes, "windll", None), "kernel32", None)
            if fg_hwnd and kernel32 is not None:
                fg_tid = user32.GetWindowThreadProcessId(fg_hwnd, None)
                cur_tid = kernel32.GetCurrentThreadId()
                if isinstance(fg_tid, int) and isinstance(cur_tid, int) and fg_tid and cur_tid and fg_tid != cur_tid:
                    user32.AttachThreadInput(cur_tid, fg_tid, True)
                    attached = True
        except Exception:
            pass
        try:
            user32.BringWindowToTop(hwnd)
            user32.SetForegroundWindow(hwnd)
        except Exception as e:
            logger.debug(f"SetForegroundWindow warning for browser hwnd={hwnd}: {e}")
        finally:
            if attached:
                try:
                    user32.AttachThreadInput(cur_tid, fg_tid, False)
                except Exception:
                    pass

    def _get_window_title(self, hwnd: int) -> str:
        """Returns current Win32 window title for hwnd."""
        user32 = self._get_user32()
        if sys.platform != "win32" or user32 is None or not hwnd:
            return ""
        try:
            tbuf = ctypes.create_unicode_buffer(512)
            user32.GetWindowTextW(hwnd, tbuf, 512)
            return tbuf.value.strip()
        except Exception:
            return ""

    def _get_active_smtc_track_hint(self) -> Tuple[Optional[str], str]:
        """Returns (preferred_browser_source, pure_video_title_hint) from selected SMTC session."""
        pref_source = self._format_smtc_source_name(self._selected_app_id) if self._selected_app_id else None
        title_hint = ""
        try:
            sessions = self.list_media_sessions()
        except Exception:
            sessions = []
        if sessions:
            selected = next((s for s in sessions if s.get("is_selected")), sessions[0])
            if not pref_source:
                pref_source = selected.get("source")
            raw_track = str(selected.get("track") or "").strip()
            artist = str(selected.get("artist") or "").strip()
            if artist and raw_track.startswith(f"{artist} — "):
                title_hint = raw_track[len(artist) + 3:].strip()
            else:
                title_hint = raw_track
            if title_hint.lower() == str(selected.get("source") or "").lower():
                title_hint = ""
        return pref_source, title_hint

    def _activate_youtube_tab_uia(self, hwnd: int, title_hint: str = "") -> str:
        """
        Switches a browser window's active tab to the YouTube tab via Windows UI Automation
        (`SelectionItemPattern.Select()`). Passes hint via environment variable (no script interpolation).
        Returns 'SELECTED', 'ALREADY_SELECTED', 'NOT_FOUND', or 'SKIPPED'.
        """
        if sys.platform != "win32" or not hwnd or self._is_win32_mocked():
            return "SKIPPED"

        system_root = os.environ.get("SystemRoot", r"C:\Windows")
        ps_exe = os.path.join(system_root, "System32", "WindowsPowerShell", "v1.0", "powershell.exe")
        if not os.path.isfile(ps_exe):
            ps_exe = "powershell.exe"

        ps_script = r"""
$ErrorActionPreference = 'Stop'
Add-Type -AssemblyName UIAutomationClient
$hwndVal = [int64]$env:TGMOST_HWND
$win = [System.Windows.Automation.AutomationElement]::FromHandle([IntPtr]$hwndVal)
if ($null -eq $win) { Write-Output 'NOT_FOUND'; exit 0 }
$cond = New-Object System.Windows.Automation.PropertyCondition(
    [System.Windows.Automation.AutomationElement]::ControlTypeProperty,
    [System.Windows.Automation.ControlType]::TabItem
)
$tabs = $win.FindAll([System.Windows.Automation.TreeScope]::Descendants, $cond)
$hint = [string]$env:TGMOST_TAB_HINT
if ($hint.Length -gt 28) { $hint = $hint.Substring(0, 28) }
$hintLow = $hint.Trim().ToLowerInvariant()
$targetTab = $null
if ($hintLow.Length -ge 3) {
    foreach ($tab in $tabs) {
        $n = [string]$tab.Current.Name
        if ($n.ToLowerInvariant().Contains($hintLow)) { $targetTab = $tab; break }
    }
}
if ($null -eq $targetTab) {
    foreach ($tab in $tabs) {
        $n = [string]$tab.Current.Name
        if ($n.ToLowerInvariant().Contains('youtube')) { $targetTab = $tab; break }
    }
}
if ($null -eq $targetTab) { Write-Output 'NOT_FOUND'; exit 0 }
$selPat = $null
if ($targetTab.TryGetCurrentPattern([System.Windows.Automation.SelectionItemPattern]::Pattern, [ref]$selPat)) {
    if ($selPat.Current.IsSelected) { Write-Output 'ALREADY_SELECTED'; exit 0 }
    $selPat.Select()
    Write-Output 'SELECTED'
    exit 0
}
$invPat = $null
if ($targetTab.TryGetCurrentPattern([System.Windows.Automation.InvokePattern]::Pattern, [ref]$invPat)) {
    $invPat.Invoke()
    Write-Output 'SELECTED'
    exit 0
}
Write-Output 'NOT_FOUND'
""".strip()

        env = os.environ.copy()
        env["TGMOST_HWND"] = str(int(hwnd))
        env["TGMOST_TAB_HINT"] = str(title_hint or "")[:120]
        flags = getattr(subprocess, "CREATE_NO_WINDOW", 0x08000000)

        try:
            res = subprocess.run(
                [ps_exe, "-NoProfile", "-NonInteractive", "-WindowStyle", "Hidden", "-Command", ps_script],
                env=env,
                capture_output=True,
                text=True,
                timeout=3.5,
                creationflags=flags,
                check=False,
            )
            out = (res.stdout or "").strip().splitlines()
            state = out[-1].strip() if out else "NOT_FOUND"
            if state in ("SELECTED", "ALREADY_SELECTED", "NOT_FOUND"):
                return state
        except Exception as err:
            logger.debug(f"UIA YouTube tab switch skipped for hwnd={hwnd}: {err}")
        return "NOT_FOUND"

    def _send_browser_key(self, vk_code: int, scan_code: int, action: str, toast_key: str) -> Dict[str, Any]:
        """Focuses YouTube/browser window (switching background YouTube tab if needed) and sends F / Esc."""
        user32 = self._get_user32()
        if sys.platform != "win32" or user32 is None:
            return {"success": False, "message": t("remote.err_win_only")}

        self._attach_default_desktop()
        pref_source, title_hint = self._get_active_smtc_track_hint()
        hwnd = self._find_browser_window_hwnd(preferred_source=pref_source)
        if not hwnd:
            return {"success": False, "message": t("remote.sys_err_no_browser")}

        try:
            self._focus_window(hwnd)
            if not self._is_win32_mocked():
                switched_tab = False
                if action == "fullscreen":
                    cur_title_low = self._get_window_title(hwnd).lower()
                    short_hint = title_hint[:28].strip().lower() if title_hint else ""
                    already_on_tab = ("youtube" in cur_title_low) and (not short_hint or short_hint in cur_title_low)
                    if not already_on_tab:
                        tab_state = self._activate_youtube_tab_uia(hwnd, title_hint=title_hint)
                        if tab_state == "SELECTED":
                            switched_tab = True
                if switched_tab:
                    time.sleep(0.30)
                    self._focus_window(hwnd)
                else:
                    time.sleep(0.08)

            user32.keybd_event(vk_code, scan_code, 0, 0)
            user32.keybd_event(vk_code, scan_code, KEYEVENTF_KEYUP, 0)
            return {
                "success": True,
                "message": t(toast_key),
                "action": action,
                "hwnd": hwnd,
                "vk_code": vk_code,
            }
        except Exception as e:
            logger.error(f"Failed to send browser key {action} (vk={hex(vk_code)}): {e}")
            return {"success": False, "message": t("remote.err_key", error=e)}

    def execute_action(self, action: str) -> Dict[str, Any]:
        """
        Targets selected Windows SMTC session for playback controls when available,
        handles YouTube browser fullscreen/exit_fullscreen hotkeys,
        and falls back to Win32 multimedia keys / system volume (`VK_VOLUME_*`).
        """
        if action == "fullscreen":
            return self._send_browser_key(VK_F, SCAN_F, "fullscreen", "remote.sys_cmd_fullscreen")
        if action == "exit_fullscreen":
            return self._send_browser_key(VK_ESCAPE, SCAN_ESCAPE, "exit_fullscreen", "remote.sys_cmd_exit_fullscreen")

        if action not in SYSTEM_MEDIA_COMMANDS:
            return {"success": False, "message": t("remote.err_unknown_cmd", action=action)}

        toast_key = f"remote.sys_cmd_{action}" if action in ("next", "prev") else f"remote.cmd_{action}"
        toast_msg = t(toast_key)

        if not self._is_win32_mocked() and action in ("play_pause", "next", "prev", "stop"):
            smtc_res = self._execute_smtc_action_sync(action, self._selected_app_id)
            if smtc_res and smtc_res.get("ok"):
                return {
                    "success": True,
                    "message": toast_msg,
                    "action": action,
                    "via": "smtc",
                    "app_id": smtc_res.get("app_id"),
                    "source": smtc_res.get("source"),
                }

        user32 = self._get_user32()
        if sys.platform != "win32" or user32 is None:
            return {"success": False, "message": t("remote.err_win_only")}

        self._attach_default_desktop()
        vk_code, _ = SYSTEM_MEDIA_COMMANDS[action]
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
