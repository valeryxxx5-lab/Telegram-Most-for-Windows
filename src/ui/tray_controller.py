"""
System Tray Controller for Telegram Most for Windows.
Manages notification area icon, traffic-light status indicators (Green, Yellow, Red),
context menu, and user interactions.
"""

import os
import sys
import logging
import threading
import subprocess
import queue
from pathlib import Path
from typing import Optional, Callable

from src.i18n import t, SUPPORTED_LANGUAGES, LANGUAGE_CODES, get_language

logger = logging.getLogger("TelegramMost.TrayController")

class TrayController:
    """Controls the Windows System Tray icon, status badges, and contextual menu."""

    def __init__(
        self,
        on_open_settings: Optional[Callable[[], None]] = None,
        on_restart_bridge: Optional[Callable[[], None]] = None,
        on_open_outbox: Optional[Callable[[], None]] = None,
        on_open_logs: Optional[Callable[[], None]] = None,
        on_exit_app: Optional[Callable[[], None]] = None,
        on_check_updates: Optional[Callable[[], None]] = None,
        on_change_language: Optional[Callable[[str], None]] = None
    ):
        self.on_open_settings = on_open_settings
        self.on_restart_bridge = on_restart_bridge
        self.on_open_outbox = on_open_outbox
        self.on_open_logs = on_open_logs
        self.on_exit_app = on_exit_app
        self.on_check_updates = on_check_updates
        self.on_change_language = on_change_language

        self._icon = None
        self._current_status = "CONNECTING"
        self._running = False
        self._thread: Optional[threading.Thread] = None
        self._cmd_queue = queue.Queue()

        # Robust multi-path resolution for assets/icons
        candidates = [
            Path(getattr(sys, '_MEIPASS', '')) / "assets" / "icons",
            Path(sys.executable).parent / "_internal" / "assets" / "icons",
            Path(sys.executable).parent / "assets" / "icons",
            Path(__file__).resolve().parent.parent.parent / "assets" / "icons",
            Path(__file__).resolve().parent.parent / "assets" / "icons",
        ]
        self.assets_dir = next((p for p in candidates if p.exists() and p.is_dir()), candidates[-1])
        logger.info(f"[Tray] Assets icons directory resolved to: {self.assets_dir}")

    @staticmethod
    def _attach_default_desktop():
        r"""Ensures tray thread operates on the interactive user desktop WinSta0\default."""
        if sys.platform != "win32":
            return
        try:
            import ctypes
            user32 = ctypes.windll.user32
            if hasattr(user32, '_mock_return_value') or 'Mock' in type(user32).__name__:
                return
            h_desk = user32.OpenDesktopW("default", 0, False, 0x01FF)
            if h_desk:
                user32.SetThreadDesktop(h_desk)
        except Exception:
            pass

    def get_icon_image(self, status: str):
        """Loads or generates PIL Image for the requested status."""
        try:
            from PIL import Image, ImageDraw
        except ImportError:
            return None

        ico_filename = "yellow.ico"
        if status in ("ACTIVE", "OK", "READY"):
            ico_filename = "green.ico"
        elif status in ("ERROR", "CONFLICT", "STOPPED"):
            ico_filename = "red.ico"

        ico_path = self.assets_dir / ico_filename
        if ico_path.exists():
            try:
                img = Image.open(str(ico_path)).convert("RGBA")
                if img.size != (32, 32):
                    img = img.resize((32, 32), Image.Resampling.LANCZOS)
                return img
            except Exception as e:
                logger.warning(f"Error loading {ico_path}: {e}")

        # Fallback dynamic generator using Pillow (native 32x32 tray size)
        color_map = {
            "ACTIVE": "#107C41",    # Windows Green
            "CONNECTING": "#FFB900",# Windows Yellow
            "ERROR": "#E81123"      # Windows Red
        }
        fill_color = color_map.get(status, "#0078D4")
        img = Image.new("RGBA", (32, 32), (0, 0, 0, 0))
        draw = ImageDraw.Draw(img)
        draw.ellipse([2, 2, 30, 30], fill=fill_color, outline="#FFFFFF", width=2)
        return img

    def start(self) -> None:
        """Starts system tray icon in a dedicated daemon thread."""
        try:
            import pystray
            try:
                import PIL.IcoImagePlugin
                import PIL.PngImagePlugin
            except ImportError:
                pass
        except ImportError:
            logger.info("[Tray] pystray is not installed; running in background service mode.")
            return

        def _make_lang_handler(lang_code: str):
            def _handler(icon=None, item=None):
                self._action_change_language(lang_code)
            return _handler

        def _make_lang_checked(lang_code: str):
            def _checked(item) -> bool:
                return get_language() == lang_code
            return _checked

        def _tray_runner():
            try:
                self._attach_default_desktop()
                lang_items = [
                    pystray.MenuItem(
                        SUPPORTED_LANGUAGES[code],
                        _make_lang_handler(code),
                        checked=_make_lang_checked(code),
                        radio=True,
                    )
                    for code in LANGUAGE_CODES
                ]
                menu_items = (
                    pystray.MenuItem(lambda item: t("tray.settings"), self._action_open_settings, default=True),
                    pystray.MenuItem(lambda item: t("tray.restart"), self._action_restart_bridge),
                    pystray.MenuItem(lambda item: t("tray.outbox"), self._action_open_outbox),
                    pystray.MenuItem(lambda item: t("tray.logs"), self._action_open_logs),
                    pystray.MenuItem(lambda item: t("tray.check_updates"), self._action_check_updates),
                    pystray.MenuItem(lambda item: t("tray.language"), pystray.Menu(*lang_items)),
                    pystray.Menu.SEPARATOR,
                    pystray.MenuItem(lambda item: t("tray.exit"), self._action_exit)
                )

                image = self.get_icon_image(self._current_status)
                self._icon = pystray.Icon(
                    "TelegramMost",
                    image,
                    t("tray.init_tooltip"),
                    menu=pystray.Menu(*menu_items)
                )
                self._running = True
                logger.info("System Tray icon initialized.")
                
                # Run icon loop with setup handler
                logger.info("[Tray] Calling self._icon.run()...")
                self._icon.run(setup=self._tray_setup)
                logger.info("[Tray] self._icon.run() returned.")
            except Exception as e:
                logger.exception(f"[Tray] Unhandled exception in _tray_runner: {e}")

        self._thread = threading.Thread(target=_tray_runner, name="TelegramMostTrayThread", daemon=True)
        self._thread.start()

    def _tray_setup(self, icon):
        try:
            self._icon = icon
            self._icon.visible = True
            logger.info("System Tray icon visible set to True.")

            # Show native Windows notification toast so user immediately sees the tray icon
            try:
                self._icon.notify(t("tray.started_title"), t("tray.started_body"))
            except Exception as e:
                logger.debug(f"Tray initial notify skipped: {e}")
        except Exception as ex:
            logger.exception(f"[Tray] Unhandled exception in _tray_setup: {ex}")

        # Dedicated single worker thread for queue processing (no Timer thread leaks)
        def _queue_worker():
            while self._running:
                try:
                    cmd, data = self._cmd_queue.get(timeout=0.2)
                    if cmd == 'status':
                        status, tooltip = data
                        self._update_icon(status, tooltip)
                    elif cmd == 'refresh':
                        if self._icon and hasattr(self._icon, 'update_menu'):
                            try:
                                self._icon.update_menu()
                            except Exception as re_err:
                                logger.debug(f"Tray update_menu skipped: {re_err}")
                    elif cmd == 'notify':
                        title, message = data
                        if self._icon:
                            try:
                                self._icon.notify(message, title)
                            except Exception as ne:
                                logger.debug(f"Tray notify failed: {ne}")
                    elif cmd == 'stop':
                        self._running = False
                        if self._icon:
                            self._icon.stop()
                        break
                except queue.Empty:
                    continue
                except Exception as e:
                    logger.warning(f"Tray error processing queue: {e}")

        q_thread = threading.Thread(target=_queue_worker, name="TelegramMostTrayQueueThread", daemon=True)
        q_thread.start()

        
    def _update_icon(self, status: str, tooltip_message: str = "") -> None:
        self._current_status = status
        try:
            new_image = self.get_icon_image(status)
            if new_image and getattr(self, '_icon', None):
                self._icon.icon = new_image

            tip = f"Telegram Most: {status}"
            if tooltip_message:
                tip = tooltip_message
            
            if getattr(self, '_icon', None):
                self._icon.title = tip[:128]
        except Exception as e:
            logger.warning(f"Error updating tray icon: {e}")

    def set_status_threadsafe(self, status: str, tooltip_message: str = "") -> None:
        """Helper for threadsafe status setting via queue"""
        self.set_status(status, tooltip_message)
        
    def set_status(self, status: str, tooltip_message: str = "") -> None:
        """Updates tray icon color and tooltip according to connection state."""
        self._cmd_queue.put(('status', (status, tooltip_message)))

    def stop(self) -> None:
        """Hides and stops system tray icon."""
        if self._icon:
            self._cmd_queue.put(('stop', None))

    def notify_threadsafe(self, title: str, message: str) -> None:
        """Sends a native Windows balloon tip notification via the tray queue."""
        self._cmd_queue.put(('notify', (title, message)))

    def refresh_menu(self) -> None:
        """Requests dynamic refresh of the tray context menu labels (e.g. after language change)."""
        self._cmd_queue.put(('refresh', None))

    def _action_change_language(self, lang_code: str) -> None:
        if self.on_change_language:
            threading.Thread(target=self.on_change_language, args=(lang_code,), daemon=True).start()

    def _action_check_updates(self, icon=None, item=None) -> None:
        if self.on_check_updates:
            threading.Thread(target=self.on_check_updates, daemon=True).start()

    def _action_open_settings(self, icon=None, item=None) -> None:
        if self.on_open_settings:
            self.on_open_settings()

    def _action_restart_bridge(self, icon=None, item=None) -> None:
        if self.on_restart_bridge:
            self.on_restart_bridge()

    def _action_open_outbox(self, icon=None, item=None) -> None:
        if self.on_open_outbox:
            self.on_open_outbox()

    def _action_open_logs(self, icon=None, item=None) -> None:
        if self.on_open_logs:
            self.on_open_logs()

    def _action_exit(self, icon=None, item=None) -> None:
        self.stop()
        if self.on_exit_app:
            self.on_exit_app()