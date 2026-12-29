"""

Telegram Most for Windows — Unified Desktop Entry Point.

Initializes Windows SingleInstance Mutex, logging, System Tray controller,

Background Bridge Core, and Settings GUI.

"""



import os

import sys

# Enable Windows High-DPI Awareness
if sys.platform == "win32":
    try:
        import ctypes
        ctypes.windll.shcore.SetProcessDpiAwareness(1)
    except Exception:
        try:
            import ctypes
            ctypes.windll.user32.SetProcessDPIAware()
        except Exception:
            pass

import time

import signal

import asyncio

import logging

import logging.handlers

import argparse

import threading

import queue

from pathlib import Path

from typing import Optional, Dict, Any, List



# Ensure 'src' package is in python path

current_dir = Path(__file__).resolve().parent

project_root = current_dir.parent

if str(project_root) not in sys.path:

    sys.path.insert(0, str(project_root))



from src.config_manager import ConfigManager

from src.utils.single_instance import SingleInstance

from src.utils.ffmpeg_resolver import FFmpegResolver

from src.bridge_core import TelegramBridgeCore, BridgeStatus

from src.services.userbot_watcher import UserbotWatcher

from src.watchdog_service import WatchdogService

from src.ui.tray_controller import TrayController

from src.ui.settings_window import SettingsWindow

from src.ui.log_viewer import GLOBAL_LOG_HANDLER

from src.gateway.server import LocalGatewayServer

from src.i18n import t, register_language_listener, unregister_language_listener

from src.services.updater import __version__ as APP_VERSION



import re



logger = logging.getLogger("TelegramMost")



class SecretRedactingFilter(logging.Filter):

    """Filters out Telegram bot tokens, gateway hex tokens, API keys and DPAPI secrets from log records."""

    _TOKEN_RE = re.compile(r'(?:\b|(?<=bot))[0-9]{8,10}:[a-zA-Z0-9_-]{35}\b')

    _GATEWAY_TOKEN_RE = re.compile(r'\b[a-f0-9]{64}\b', re.IGNORECASE)

    _GEMINI_KEY_RE = re.compile(r'\bAIzaSy[a-zA-Z0-9_-]{33}\b')

    _DPAPI_RE = re.compile(r'dpapi:[a-zA-Z0-9+/=]+')

    _BEARER_RE = re.compile(r'\bBearer\s+[A-Za-z0-9._-]+\b', re.IGNORECASE)



    @classmethod

    def _redact_str(cls, text: str) -> str:

        if not isinstance(text, str) or not text:

            return text

        text = cls._BEARER_RE.sub("Bearer [REDACTED_TOKEN]", text)

        text = cls._TOKEN_RE.sub("[REDACTED_BOT_TOKEN]", text)

        text = cls._GATEWAY_TOKEN_RE.sub("[REDACTED_GATEWAY_TOKEN]", text)

        text = cls._GEMINI_KEY_RE.sub("[REDACTED_API_KEY]", text)

        text = cls._DPAPI_RE.sub("[REDACTED_SECRET]", text)

        return text



    def filter(self, record: logging.LogRecord) -> bool:

        if isinstance(record.msg, str):

            record.msg = self._redact_str(record.msg)

        if record.args:

            if isinstance(record.args, dict):

                record.args = {

                    k: (self._redact_str(v) if isinstance(v, str) else v)

                    for k, v in record.args.items()

                }

            elif isinstance(record.args, tuple):

                record.args = tuple(

                    (self._redact_str(v) if isinstance(v, str) else v)

                    for v in record.args

                )

        if record.exc_info:

            try:

                raw_exc = logging.Formatter().formatException(record.exc_info)

                record.exc_text = self._redact_str(raw_exc)

            except Exception:

                pass

            record.exc_info = None

        elif getattr(record, "exc_text", None) and isinstance(record.exc_text, str):

            record.exc_text = self._redact_str(record.exc_text)



        if getattr(record, "stack_info", None) and isinstance(record.stack_info, str):

            record.stack_info = self._redact_str(record.stack_info)



        return True



class TelegramMostApplication:

    """Master application coordinator."""



    def __init__(

        self,

        start_minimized: bool = False,

        force_settings: bool = False,

        config_manager: Optional[ConfigManager] = None,

        enable_file_logging: bool = True

    ):

        self.start_minimized = start_minimized

        self.force_settings = force_settings

        self.enable_file_logging = enable_file_logging



        self.config_manager = config_manager or ConfigManager()

        self._file_handler: Optional[logging.Handler] = None

        self._setup_logging()



        self.single_instance = SingleInstance(lock_dir=str(self.config_manager.base_dir))

        

        self._lifecycle_lock = threading.Lock()

        self._bridges_lock = threading.RLock()

        self._orphaned_threads: set = set()

        self.bridges: Dict[str, TelegramBridgeCore] = {}

        self.bridge_threads: Dict[str, threading.Thread] = {}

        self.userbot_watcher: Optional[UserbotWatcher] = None

        

        self.watchdog: Optional[WatchdogService] = None

        self.tray: Optional[TrayController] = None

        self.settings_window: Optional[SettingsWindow] = None

        self.updater: Optional[Any] = None



        self._shutdown_event = threading.Event()

        self.gui_queue = queue.Queue()

        register_language_listener(self._on_global_language_changed)



        # Local Gateway Server (v1.0 REST & Streaming API)

        self.gateway_server: Optional[LocalGatewayServer] = None

        self.gateway_port: Optional[int] = None

        self._gateway_loop: Optional[asyncio.AbstractEventLoop] = None

        self._gateway_thread: Optional[threading.Thread] = None



    def get_bridges_list(self) -> List[TelegramBridgeCore]:

        """Returns a snapshot list of current bridges in a thread-safe manner."""

        with self._bridges_lock:

            return list(self.bridges.values())



    def get_bridge(self, bridge_id: str) -> Optional[TelegramBridgeCore]:

        """Returns a bridge instance by ID in a thread-safe manner."""

        with self._bridges_lock:

            return self.bridges.get(bridge_id)



    def set_bridge(self, bridge_id: str, bridge_core: TelegramBridgeCore) -> None:

        """Stores a bridge instance in a thread-safe manner."""

        with self._bridges_lock:

            self.bridges[bridge_id] = bridge_core



    def remove_bridge(self, bridge_id: str) -> None:

        """Removes a bridge instance in a thread-safe manner."""

        with self._bridges_lock:

            self.bridges.pop(bridge_id, None)



    def _setup_logging(self) -> None:
        logger.setLevel(logging.INFO)
        logger.propagate = False
        formatter = logging.Formatter("[%(asctime)s] [%(levelname)s] [%(name)s]: %(message)s")
        redact_filter = SecretRedactingFilter()

        if not any(isinstance(f, SecretRedactingFilter) for f in logger.filters):
            logger.addFilter(redact_filter)

        root_logger = logging.getLogger()
        if not any(isinstance(f, SecretRedactingFilter) for f in root_logger.filters):
            root_logger.addFilter(redact_filter)

        # Silence and redact noisy libraries
        for noisy in ("httpx", "httpcore", "telethon"):
            nl = logging.getLogger(noisy)
            nl.setLevel(logging.WARNING)
            if not any(isinstance(f, SecretRedactingFilter) for f in nl.filters):
                nl.addFilter(redact_filter)

        # Console
        if not any(getattr(h, "_tgmost_console", False) for h in logger.handlers):
            ch = logging.StreamHandler(sys.stdout)
            ch._tgmost_console = True  # type: ignore[attr-defined]
            ch.setFormatter(formatter)
            ch.addFilter(redact_filter)
            logger.addHandler(ch)

        # File
        if self.enable_file_logging and not any(
            isinstance(h, logging.handlers.RotatingFileHandler) for h in logger.handlers
        ):
            log_file = self.config_manager.logs_dir / "app.log"
            try:
                self._file_handler = logging.handlers.RotatingFileHandler(
                    str(log_file),
                    maxBytes=5 * 1024 * 1024,
                    backupCount=3,
                    encoding="utf-8",
                )
                self._file_handler.setFormatter(formatter)
                self._file_handler.addFilter(redact_filter)
                logger.addHandler(self._file_handler)
            except Exception as e:
                print(f"Warning: Could not open log file {log_file}: {e}")

        # Memory Handler
        if not any(isinstance(f, SecretRedactingFilter) for f in GLOBAL_LOG_HANDLER.filters):
            GLOBAL_LOG_HANDLER.addFilter(redact_filter)
        if GLOBAL_LOG_HANDLER not in logger.handlers:
            logger.addHandler(GLOBAL_LOG_HANDLER)



    def close(self) -> None:

        """Closes file handlers and releases lock resources."""

        if self._file_handler:

            try:

                self._file_handler.close()

                logger.removeHandler(self._file_handler)

                self._file_handler = None

            except Exception:

                pass

        if hasattr(self, "single_instance") and self.single_instance:

            self.single_instance.release()



    def run(self) -> int:

        """Main lifecycle runner."""

        logger.info(f"=== Starting Telegram Most for Windows v{APP_VERSION} ===")



        # 1. Single Instance Check

        if not self.single_instance.acquire():

            logger.warning("Another instance of Telegram Most is already running. Exiting.")

            return 0



        # 2. FFmpeg Injection

        ffmpeg_bin = FFmpegResolver.resolve_and_inject()

        if ffmpeg_bin:

            logger.info(f"Using FFmpeg: {ffmpeg_bin}")

        else:

            logger.warning("FFmpeg binary not detected in bin/ or PATH. Voice transcription will be degraded.")



        # 3. Initialize UI & Subsystems

        self.settings_window = SettingsWindow(

            config_manager=self.config_manager,

            on_save_callback=self.restart_all_bridges,

            gui_queue=self.gui_queue,

            app=self

        )



        self.tray = TrayController(

            on_open_settings=self.open_settings,

            on_restart_bridge=self.restart_all_bridges,

            on_open_outbox=self.open_outbox_folder,

            on_open_logs=self.open_logs_folder,

            on_exit_app=self.trigger_shutdown,

            on_check_updates=self._on_manual_check_updates,

            on_change_language=self._on_language_changed

        )



        # 4. Initialize Gateway, Bridge & Watchdog

        self._start_gateway_server()

        self.start_all_bridges()



        self.watchdog = WatchdogService(

            config_manager=self.config_manager,

            restart_callback=self.restart_bridge,

            bridges_ref=self.get_bridges_list

        )

        self.watchdog.start()



        # 5. Start Tray & Auto-Updater

        self.tray.start()

        try:
            from src.services.updater import AutoUpdateService
            self.updater = AutoUpdateService(
                config_manager=self.config_manager,
                on_update_available=self._on_update_available,
                on_trigger_shutdown=self.trigger_shutdown,
                app=self
            )
            self.updater.start_background_checker()
            self._start_post_update_notifier()
        except Exception as upd_err:
            logger.warning(f"Failed to start AutoUpdateService: {upd_err}")



        # 6. First Run Wizard Check

        if self.force_settings or not self.config_manager.bot_token:

            logger.info("Bot Token is not configured. Opening Settings Window wizard...")

            self.open_settings()

        elif not self.start_minimized and not self.config_manager.get("start_minimized_to_tray", True):

            self.open_settings()

            

        # 7. Start Main Loop

        try:

            self.settings_window.run_mainloop(self._shutdown_event)

        except (KeyboardInterrupt, SystemExit):

            self.trigger_shutdown()



        # Execute shutdown strictly after run loop exits

        self.shutdown()

        return 0



    def _on_bridge_status(self, bridge_id: str, status: BridgeStatus, msg: str):

        """Aggregates statuses from all bridges and updates tray icon."""

        if not self.tray:

            return

            

        bridges = self.get_bridges_list()

        all_statuses = [b.status for b in bridges]

        

        if not all_statuses:

            self.tray.set_status_threadsafe(BridgeStatus.STOPPED.value, t("tray.no_bridges"))

            return

            

        active_names = [b.bridge_name for b in bridges if b.status == BridgeStatus.ACTIVE]

        

        if all(s == BridgeStatus.ACTIVE for s in all_statuses):

            aggr_status = BridgeStatus.ACTIVE

            

            # Append Watcher Status if available

            watcher_info = ""

            if self.userbot_watcher:

                ws = self.userbot_watcher.get_status()

                if ws == "DISABLED":

                    watcher_info = " [W:DISABLED]"

                elif ws == "ERROR":

                    watcher_info = " [W:ERROR]"

            

            tooltip = " | ".join([f"{name} [ACTIVE]" for name in active_names]) + watcher_info

            if not tooltip:

                tooltip = t("tray.all_active")

        elif any(s == BridgeStatus.ERROR for s in all_statuses):

            aggr_status = BridgeStatus.ERROR

            err_names = [b.bridge_name for b in bridges if b.status == BridgeStatus.ERROR]

            tooltip = t("tray.status_error_prefix") + ", ".join(err_names)

        else:

            aggr_status = BridgeStatus.CONNECTING

            tooltip = t("tray.connecting")

            

        self.tray.set_status_threadsafe(aggr_status.value, tooltip)



    def _on_watched_message_received(
        self,
        sender_name: str,
        sender_username: str,
        sender_id: int,
        text: str,
        chat_title: str = "",
        chat_id: int = 0,
        target: Optional[Dict[str, Any]] = None,
        media_path: Optional[str] = None,
        media_paths: Optional[List[str]] = None,
        last_msg_id: Optional[int] = None,
    ):

        """Routes watched message to active conversation bridge safely."""

        target_bridges = []

        with self._bridges_lock:
            if target:
                active_bids = target.get("active_bridges") or target.get("bridges") or []
                if active_bids:
                    for bid in active_bids:
                        if bid in self.bridges:
                            target_bridges.append(self.bridges[bid])
                else:
                    target_bridges.extend(self.bridges.values())

            elif not target:

                active_cid = self.config_manager.active_conversation_id

                for b in self.bridges.values():

                    if b.active_conversation_id == active_cid or getattr(b, "conversation_id", None) == active_cid:

                        target_bridges.append(b)

                        break

                if not target_bridges and self.bridges:

                    target_bridges.append(next(iter(self.bridges.values())))

                

        for target_bridge in target_bridges:

            if target_bridge and target_bridge._loop and target_bridge._loop.is_running():

                asyncio.run_coroutine_threadsafe(

                    target_bridge.on_watched_message_received(

                        sender_name,
                        sender_username,
                        sender_id,
                        text,
                        chat_title,
                        chat_id,
                        target,
                        media_path=media_path,
                        media_paths=media_paths,
                        last_msg_id=last_msg_id,

                    ),

                    target_bridge._loop

                )



    def _on_owner_replied_in_chat(
        self,
        chat_id: int,
        outgoing_msg_id: int,
        is_manual: bool = True,
    ) -> None:
        """Notifies all running bridges that the owner replied in a watched chat."""
        with self._bridges_lock:
            bridges = list(self.bridges.values())
        for b in bridges:
            if b and b._loop and b._loop.is_running() and hasattr(b, "on_owner_replied_in_chat"):
                asyncio.run_coroutine_threadsafe(
                    b.on_owner_replied_in_chat(chat_id, outgoing_msg_id, is_manual=is_manual),
                    b._loop,
                )

    def _start_gateway_server(self) -> None:

        """Initializes and starts LocalGatewayServer in a dedicated background worker thread."""

        if not self.config_manager.gateway_enabled:

            logger.info("LocalGatewayServer is disabled in configuration.")

            return



        gateway_ready_event = threading.Event()

        gateway_error: List[Exception] = []



        def _worker():

            loop = asyncio.new_event_loop()

            asyncio.set_event_loop(loop)

            self._gateway_loop = loop



            allowed_dirs = [self.config_manager.outbox_dir, self.config_manager.temp_dir]

            for b in self.config_manager.get("bridges", []):

                if b.get("outbox_dir"):

                    allowed_dirs.append(Path(b["outbox_dir"]))



            self.gateway_server = LocalGatewayServer(

                bearer_token=self.config_manager.gateway_token,

                initial_port=self.config_manager.gateway_port,

                allowed_media_dirs=allowed_dirs,

            )



            async def _run_server():

                try:

                    port = await self.gateway_server.start()

                    self.gateway_port = port

                    self.config_manager.set("gateway_port", port, auto_save=False)

                    logger.info(f"LocalGatewayServer active on 127.0.0.1:{port}")

                    gateway_ready_event.set()

                except Exception as e:

                    gateway_error.append(e)

                    gateway_ready_event.set()

                    return



                while not self._shutdown_event.is_set():

                    await asyncio.sleep(0.5)



                await self.gateway_server.stop()



            try:

                loop.run_until_complete(_run_server())

            except Exception as ex:

                logger.error(f"LocalGatewayServer loop exception: {ex}")

            finally:

                loop.close()



        thread = threading.Thread(target=_worker, name="GatewayServerThread", daemon=True)

        self._gateway_thread = thread

        thread.start()

        gateway_ready_event.wait(timeout=10.0)

        if gateway_error:

            logger.error(f"Failed to start LocalGatewayServer: {gateway_error[0]}")



    def _stop_gateway_server(self) -> None:

        """Gracefully stops the LocalGatewayServer and joins its thread."""

        if self._gateway_thread and self._gateway_thread.is_alive():

            self._gateway_thread.join(timeout=3.0)

            self._gateway_thread = None

        self.gateway_server = None

        self.gateway_port = None



    def start_all_bridges(self) -> None:

        """Starts application-level UserbotWatcher and all enabled bridges."""

        if not self.userbot_watcher:

            self.userbot_watcher = UserbotWatcher(

                config_manager=self.config_manager,

                bridge_loop=None,

                on_message_callback=self._on_watched_message_received,

                on_outgoing_callback=self._on_owner_replied_in_chat

            )

            self.userbot_watcher.start()



        bridges_config = self.config_manager.get("bridges", [])

        for bridge_cfg in bridges_config:

            if bridge_cfg.get("enabled", True):

                self.start_bridge(bridge_cfg.get("id"))



    def start_bridge(self, bridge_id: str) -> None:

        """Starts a specific async bridge in a background worker thread."""

        bridge_config = self.config_manager.get_bridge_config(bridge_id)

        if not bridge_config or not bridge_config.get("enabled", True):

            return



        self.stop_bridge(bridge_id)



        def _worker(cfg: Dict[str, Any]):

            loop = asyncio.new_event_loop()

            asyncio.set_event_loop(loop)

            bridge_core = None

            try:

                bridge_core = TelegramBridgeCore(

                    config_manager=self.config_manager,

                    bridge_config=cfg,

                    on_status_change=self._on_bridge_status,

                    gui_queue=self.gui_queue,

                    app=self

                )

                

                # Attach singleton watcher and gateway_server to bridge

                bridge_core.userbot_watcher = self.userbot_watcher

                bridge_core.gateway_server = self.gateway_server

                

                self.set_bridge(bridge_id, bridge_core)



                # Register with LocalGatewayServer if active

                if self.gateway_server:

                    self.gateway_server.register_bridge_handler(

                        bridge_id=bridge_id,

                        outbox_handler=bridge_core.dispatch_gateway_outbox,

                        stream_handler=bridge_core.dispatch_gateway_stream,

                        confirmation_handler=bridge_core.dispatch_gateway_confirmation,

                        loop=loop,

                        allowed_user_id=bridge_core.config_manager.allowed_user_id,

                        allowed_chat_ids_provider=lambda cm=bridge_core.config_manager: {cm.allowed_user_id},

                    )



                loop.run_until_complete(bridge_core.run())

            except Exception as e:

                logger.exception(f"Bridge {bridge_id} worker encountered error: {e}")

            finally:

                if self.gateway_server:

                    try:

                        self.gateway_server.unregister_bridge_handler(bridge_id)

                    except Exception:

                        pass

                try:

                    loop.close()

                except Exception:

                    pass

                with self._bridges_lock:

                    if bridge_core and self.bridges.get(bridge_id) is bridge_core:

                        self.bridges.pop(bridge_id, None)



        thread_name = f"BridgeWorker_{bridge_id}"

        thread = threading.Thread(target=_worker, args=(bridge_config,), name=thread_name, daemon=True)

        with self._bridges_lock:

            self.bridge_threads[bridge_id] = thread

        thread.start()

        logger.info(f"Telegram bridge worker thread launched for {bridge_id}.")



    def stop_all_bridges(self) -> None:

        """Stops all bridge workers and the singleton UserbotWatcher."""

        if self.userbot_watcher:

            self.userbot_watcher.stop()

            self.userbot_watcher = None



        with self._bridges_lock:

            bridge_ids = list(self.bridge_threads.keys())

        for bid in bridge_ids:

            self.stop_bridge(bid)



    def stop_bridge(self, bridge_id: str) -> None:

        """Stops a specific bridge worker and ensures thread termination."""

        with self._lifecycle_lock:

            with self._bridges_lock:

                bridge_core = self.bridges.get(bridge_id)

                thread = self.bridge_threads.get(bridge_id)

            if bridge_core:

                bridge_core.stop()

                

            if thread and thread.is_alive():

                thread.join(timeout=3.0)

                if thread.is_alive():

                    logger.warning(f"Bridge worker thread {bridge_id} did not exit within 3s timeout; marking as orphaned.")

                    self._orphaned_threads.add(thread)

            

            with self._bridges_lock:

                self.bridge_threads.pop(bridge_id, None)

                if self.bridges.get(bridge_id) is bridge_core:

                    self.bridges.pop(bridge_id, None)



    def restart_all_bridges(self) -> None:

        logger.info("Restarting all Telegram bridges...")

        self.stop_all_bridges()

        self.start_all_bridges()



    def restart_bridge(self, bridge_id: str) -> None:

        """Restarts a specific bridge worker safely."""

        logger.info(f"Restarting Telegram bridge {bridge_id}...")

        self.stop_bridge(bridge_id)

        self.start_bridge(bridge_id)



    def open_settings(self) -> None:

        """Opens or activates the Settings GUI."""

        if self.settings_window:

            self.gui_queue.put(('show', None))



    def open_outbox_folder(self) -> None:

        p = str(self.config_manager.outbox_dir)

        self._open_local_path(p)



    def open_logs_folder(self) -> None:

        p = str(self.config_manager.logs_dir)

        self._open_local_path(p)



    def _open_local_path(self, path: str) -> None:

        import subprocess

        if sys.platform == "win32":

            os.startfile(path)

        elif sys.platform == "darwin":

            subprocess.run(["open", path])

        else:

            subprocess.run(["xdg-open", path])



    def trigger_shutdown(self) -> None:

        """Triggers the shutdown event safely to break loops."""

        self._shutdown_event.set()

        self.gui_queue.put(('quit', None))



    def _on_language_changed(self, lang_code: str) -> None:
        """Triggered from Tray menu or Settings GUI to persist and broadcast new language."""
        try:
            self.config_manager.set_language(lang_code, auto_save=True)
        except Exception as e:
            logger.warning(f"Failed to persist language '{lang_code}': {e}")

    def _on_global_language_changed(self, lang_code: str) -> None:
        """Synchronizes Tray menu, Settings GUI, and Telegram bot commands on language change."""
        if self.tray and hasattr(self.tray, "refresh_menu"):
            try:
                self.tray.refresh_menu()
            except Exception as e:
                logger.debug(f"Tray refresh failed: {e}")

        if self.gui_queue:
            try:
                self.gui_queue.put(("language_changed", lang_code))
            except Exception:
                pass

        for br in self.get_bridges_list():
            try:
                if hasattr(br, "sync_language_to_telegram"):
                    br.sync_language_to_telegram()
            except Exception as e:
                logger.debug(f"Bridge {br.bridge_id} language sync failed: {e}")

    def _get_primary_bridge(self, require_active: bool = False):
        """Deterministically selects the primary bridge following config order, then sorted IDs."""
        bridges_cfg = self.config_manager.get("bridges", []) if hasattr(self.config_manager, "get") else []
        ordered_ids: List[str] = []
        if isinstance(bridges_cfg, list):
            for entry in bridges_cfg:
                if isinstance(entry, dict) and entry.get("enabled", True) is not False and entry.get("id"):
                    ordered_ids.append(str(entry["id"]))
            for entry in bridges_cfg:
                if isinstance(entry, dict) and entry.get("id") and str(entry["id"]) not in ordered_ids:
                    ordered_ids.append(str(entry["id"]))
        for bid in sorted(self.bridges.keys()):
            if bid not in ordered_ids:
                ordered_ids.append(bid)

        for bid in ordered_ids:
            br = self.bridges.get(bid)
            if not br or not getattr(br, "loop", None):
                continue
            if require_active:
                st_val = getattr(getattr(br, "status", None), "value", "")
                if st_val != "ACTIVE":
                    continue
            return br
        return None

    def _on_update_available(self, info) -> None:
        """Invoked when a new release is detected by AutoUpdateService."""
        if self.tray:
            self.tray.notify_threadsafe(
                t("tray.update_notify_title"),
                t("tray.update_notify_body", version=info.version)
            )
        primary_bridge = self._get_primary_bridge(require_active=True) or self._get_primary_bridge(require_active=False)
        if primary_bridge and primary_bridge.loop and self.config_manager.allowed_user_id and self.updater:
            text, markup = self.updater.format_telegram_notification(info)
            asyncio.run_coroutine_threadsafe(
                primary_bridge.send_telegram_message(self.config_manager.allowed_user_id, text, reply_markup=markup),
                primary_bridge.loop,
            )

    def _start_post_update_notifier(self) -> None:
        """Consumes post-update marker on startup and sends tray + Telegram confirmation."""
        if not self.updater:
            return
        try:
            marker = self.updater.consume_post_update_marker()
        except Exception as err:
            logger.debug(f"Post-update marker check failed: {err}")
            return
        if not marker:
            return

        def _worker():
            status = marker.get("status")
            if status == "updated":
                msg_text = t("updater.post_update_ok", version=marker.get("current_version", ""))
            else:
                msg_text = t(
                    "updater.post_update_rollback",
                    target=marker.get("target_version", ""),
                    current=marker.get("current_version", ""),
                )

            if self.tray:
                self.tray.notify_threadsafe("Telegram Most", msg_text)

            target_chat = marker.get("chat_id") or getattr(self.config_manager, "allowed_user_id", None)
            if not target_chat:
                return

            target_bridge_id = str(marker.get("bridge_id") or "").strip() or None
            target_thread_id = marker.get("message_thread_id")
            known_cfg_ids = set()
            bridges_cfg = self.config_manager.get("bridges", []) if hasattr(self.config_manager, "get") else []
            if isinstance(bridges_cfg, list):
                known_cfg_ids = {str(b.get("id")) for b in bridges_cfg if isinstance(b, dict) and b.get("id")}
            wait_for_target = bool(target_bridge_id and (target_bridge_id in self.bridges or target_bridge_id in known_cfg_ids))

            deadline = time.time() + 25.0
            chosen_bridge = None
            while time.time() < deadline and not self._shutdown_event.is_set():
                if wait_for_target and target_bridge_id:
                    cand = self.bridges.get(target_bridge_id)
                    if cand and getattr(cand, "loop", None):
                        st_val = getattr(getattr(cand, "status", None), "value", "")
                        if st_val == "ACTIVE":
                            chosen_bridge = cand
                            break
                else:
                    cand = self._get_primary_bridge(require_active=True)
                    if cand:
                        chosen_bridge = cand
                        break
                time.sleep(0.5)

            if not chosen_bridge and target_bridge_id:
                cand = self.bridges.get(target_bridge_id)
                if cand and getattr(cand, "loop", None):
                    chosen_bridge = cand

            if not chosen_bridge:
                chosen_bridge = self._get_primary_bridge(require_active=True) or self._get_primary_bridge(require_active=False)

            if chosen_bridge and chosen_bridge.loop:
                send_kwargs: Dict[str, Any] = {}
                if (
                    target_bridge_id
                    and getattr(chosen_bridge, "bridge_id", None) == target_bridge_id
                    and target_thread_id is not None
                ):
                    if hasattr(chosen_bridge, "_thread_kw"):
                        send_kwargs.update(chosen_bridge._thread_kw(target_thread_id))
                    else:
                        send_kwargs["message_thread_id"] = target_thread_id
                try:
                    fut = asyncio.run_coroutine_threadsafe(
                        chosen_bridge.send_telegram_message(target_chat, msg_text, **send_kwargs),
                        chosen_bridge.loop,
                    )
                    fut.result(timeout=15.0)
                except Exception as send_err:
                    logger.warning(f"Failed to send post-update Telegram notification: {send_err}")

        threading.Thread(target=_worker, daemon=True, name="PostUpdateNotifier").start()

    @staticmethod
    def _prompt_install_update_native(info) -> bool:
        """Shows a native Windows Yes/No confirmation box when a tray update check finds a release."""
        if sys.platform != "win32":
            return False
        try:
            import ctypes
            MB_YESNO = 0x00000004
            MB_ICONQUESTION = 0x00000020
            MB_TOPMOST = 0x00040000
            IDYES = 6
            res = ctypes.windll.user32.MessageBoxW(
                0,
                t("tray.upd_confirm_body", version=info.version),
                t("tray.upd_confirm_title"),
                MB_YESNO | MB_ICONQUESTION | MB_TOPMOST,
            )
            return res == IDYES
        except Exception as err:
            logger.debug(f"Native update prompt failed: {err}")
            return False

    def _on_manual_check_updates(self) -> None:
        """Triggered from tray or settings to run manual update check (M-04 + PC-native install prompt)."""
        if not self.updater:
            return
        try:
            info = self.updater.check_for_updates_sync(manual=True)
            if info:
                self._on_update_available(info)
                if self._prompt_install_update_native(info):
                    if self.tray:
                        self.tray.notify_threadsafe(
                            "Telegram Most",
                            t("gui.upd_downloading", version=info.version, pct=0),
                        )
                    zip_path = self.updater.download_and_verify_sync(info)
                    primary_bridge = self._get_primary_bridge(require_active=True) or self._get_primary_bridge(require_active=False)
                    launch_kw: Dict[str, Any] = {"target_version": info.version}
                    allowed_uid = getattr(self.config_manager, "allowed_user_id", None)
                    if allowed_uid:
                        launch_kw["notify_chat_id"] = allowed_uid
                    if primary_bridge and getattr(primary_bridge, "bridge_id", None):
                        launch_kw["notify_bridge_id"] = primary_bridge.bridge_id
                    self.updater.launch_installer_and_shutdown(zip_path, **launch_kw)
            else:
                if self.tray:
                    self.tray.notify_threadsafe(
                        "Telegram Most",
                        t("tray.up_to_date_body", version=getattr(self.updater, 'current_version', APP_VERSION))
                    )
        except Exception as err:
            logger.warning(f"Manual update check failed: {err}")
            if self.tray:
                self.tray.notify_threadsafe("Telegram Most", str(err))

    def shutdown(self) -> None:

        """Performs graceful shutdown of all threads and components."""

        logger.info("Shutting down Telegram Most...")

        unregister_language_listener(self._on_global_language_changed)

        self._shutdown_event.set()

        if hasattr(self, 'updater') and self.updater:
            try:
                self.updater.stop()
            except Exception:
                pass



        if self.watchdog:

            self.watchdog.stop()



        self.stop_all_bridges()

        self._stop_gateway_server()



        if self.tray:

            self.tray.stop()



        self.single_instance.release()

        logger.info("Shutdown completed cleanly.")



def main():
    if sys.platform == "win32":
        try:
            import ctypes
            user32 = ctypes.windll.user32
            if not (hasattr(user32, '_mock_return_value') or 'Mock' in type(user32).__name__):
                h_desk = user32.OpenDesktopW("default", 0, False, 0x01FF)
                if h_desk:
                    user32.SetThreadDesktop(h_desk)
        except Exception:
            pass

    parser = argparse.ArgumentParser(description="Telegram Most for Windows")

    parser.add_argument("--minimized", action="store_true", help="Start minimized to system tray")

    parser.add_argument("--settings", action="store_true", help="Open settings window immediately")

    args = parser.parse_args()



    app = TelegramMostApplication(

        start_minimized=args.minimized,

        force_settings=args.settings

    )



    def _sig_handler(sig, frame):

        app.trigger_shutdown()



    signal.signal(signal.SIGINT, _sig_handler)

    signal.signal(signal.SIGTERM, _sig_handler)



    exit_code = app.run()

    sys.exit(exit_code)



if __name__ == "__main__":

    main()

