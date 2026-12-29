import re
import asyncio
import threading
import concurrent.futures
import logging
import time
import json
import os
import shutil
import tempfile
from pathlib import Path
from collections import deque
from typing import Optional, Callable, Any, Tuple, List, Dict

from src.i18n import t

# Python 3.14+ compatibility safeguard for pyrogram sync import
try:
    asyncio.get_event_loop()
except RuntimeError:
    asyncio.set_event_loop(asyncio.new_event_loop())

import pyrogram
from pyrogram import Client, filters
from pyrogram.errors import AuthKeyUnregistered, FloodWait
from pyrogram.raw import types as raw_types, functions as raw_functions

logger = logging.getLogger("TelegramMost.UserbotWatcher")


class TokenBucket:
    def __init__(
        self,
        minute_limit: int = 30,
        hour_limit: int = 100,
        cooldown_seconds: float = 900.0,
        minute_window: float = 60.0,
        hour_window: float = 3600.0,
    ):
        self.minute_limit = minute_limit
        self.hour_limit = hour_limit
        self.cooldown_seconds = cooldown_seconds
        self.minute_window = minute_window
        self.hour_window = hour_window
        self._minute_timestamps: List[float] = []
        self._hour_timestamps: List[float] = []
        self._cooldown_until: float = 0.0
        self._lock = threading.Lock()

    def can_consume(self) -> Tuple[bool, float]:
        with self._lock:
            now = time.monotonic()
            if now < self._cooldown_until:
                return False, self._cooldown_until - now

            self._minute_timestamps = [t for t in self._minute_timestamps if now - t < self.minute_window]
            self._hour_timestamps = [t for t in self._hour_timestamps if now - t < self.hour_window]

            if len(self._minute_timestamps) >= self.minute_limit or len(self._hour_timestamps) >= self.hour_limit:
                self._cooldown_until = now + self.cooldown_seconds
                return False, self.cooldown_seconds

            return True, 0.0

    def consume(self) -> bool:
        with self._lock:
            now = time.monotonic()
            if now < self._cooldown_until:
                return False

            self._minute_timestamps = [t for t in self._minute_timestamps if now - t < self.minute_window]
            self._hour_timestamps = [t for t in self._hour_timestamps if now - t < self.hour_window]

            if len(self._minute_timestamps) >= self.minute_limit or len(self._hour_timestamps) >= self.hour_limit:
                self._cooldown_until = now + self.cooldown_seconds
                return False

            self._minute_timestamps.append(now)
            self._hour_timestamps.append(now)
            return True


class UsernameResolveLimiter:
    def __init__(self, max_per_hour: int = 5):
        self.max_per_hour = max_per_hour
        self._resolve_timestamps: List[float] = []
        self._cache: Dict[str, int] = {}
        self._lock = threading.Lock()

    def get_cached(self, username: str) -> Optional[int]:
        with self._lock:
            return self._cache.get(username.lower().lstrip("@"))

    def record_resolved(self, username: str, chat_id: int) -> None:
        with self._lock:
            self._cache[username.lower().lstrip("@")] = chat_id

    def can_resolve(self) -> bool:
        with self._lock:
            now = time.monotonic()
            self._resolve_timestamps = [t for t in self._resolve_timestamps if now - t < 3600.0]
            return len(self._resolve_timestamps) < self.max_per_hour

    def record_resolve_attempt(self) -> bool:
        with self._lock:
            now = time.monotonic()
            self._resolve_timestamps = [t for t in self._resolve_timestamps if now - t < 3600.0]
            if len(self._resolve_timestamps) >= self.max_per_hour:
                return False
            self._resolve_timestamps.append(now)
            return True


def _extract_typing_chat_id(update) -> Optional[int]:
    from pyrogram.raw.types import UpdateUserTyping, UpdateChatUserTyping, UpdateChannelUserTyping, SendMessageCancelAction
    action = getattr(update, "action", None)
    if isinstance(action, SendMessageCancelAction):
        return None
    if isinstance(update, UpdateUserTyping):
        return int(update.user_id)
    if isinstance(update, UpdateChatUserTyping):
        return -int(update.chat_id)
    if isinstance(update, UpdateChannelUserTyping):
        return int(f"-100{update.channel_id}")
    return None


class MessageBatcher:
    def __init__(
        self,
        callback: Callable,
        batch_debounce_sec: float = 25.0,
        batch_max_wait_sec: float = 60.0,
        typing_extension_sec: float = 10.0,
        loop: Optional[asyncio.AbstractEventLoop] = None,
        live_chat_debounce_sec: float = 90.0,
        live_chat_window_sec: float = 180.0,
    ):
        self.callback = callback
        self.batch_debounce_sec = batch_debounce_sec
        self.batch_max_wait_sec = batch_max_wait_sec
        self.typing_extension_sec = typing_extension_sec
        self.live_chat_debounce_sec = live_chat_debounce_sec
        self.live_chat_window_sec = live_chat_window_sec
        self.loop = loop or asyncio.get_event_loop()
        
        self.batches: Dict[int, List[Dict[str, Any]]] = {}
        self.first_msg_time: Dict[int, float] = {}
        self.last_msg_time: Dict[int, float] = {}
        self.typing_time: Dict[int, float] = {}
        self.flush_tasks: Dict[int, asyncio.Task] = {}
        self.media_paths: Dict[int, List[str]] = {}
        self.last_msg_ids: Dict[int, int] = {}
        self.live_chat_until: Dict[int, float] = {}
        
        self._lock = threading.Lock()

    def mark_owner_manual_reply(self, chat_id: int) -> None:
        if self.live_chat_window_sec <= 0:
            return
        with self._lock:
            self.live_chat_until[int(chat_id)] = time.time() + self.live_chat_window_sec

    def cancel_chat(self, chat_id: int, up_to_msg_id: Optional[int] = None) -> bool:
        with self._lock:
            if chat_id not in self.batches:
                return False
            if up_to_msg_id is not None and self.last_msg_ids.get(chat_id, 0) > int(up_to_msg_id):
                return False
            task = self.flush_tasks.pop(chat_id, None)
            if task and not task.done():
                task.cancel()
            self.batches.pop(chat_id, None)
            self.media_paths.pop(chat_id, None)
            self.last_msg_ids.pop(chat_id, None)
            self.first_msg_time.pop(chat_id, None)
            self.last_msg_time.pop(chat_id, None)
            self.typing_time.pop(chat_id, None)
        logger.info(f"MessageBatcher: Cancelled pending batch for chat {chat_id} (owner replied, out_msg_id={up_to_msg_id})")
        return True

    def add_message(self, chat_id: int, message_data: Dict[str, Any], media_path: Optional[str] = None, msg_id: int = 0):
        with self._lock:
            now = time.time()
            if chat_id not in self.batches:
                self.batches[chat_id] = []
                self.first_msg_time[chat_id] = now
                self.media_paths[chat_id] = []
            
            self.batches[chat_id].append(message_data)
            self.last_msg_time[chat_id] = now
            if media_path:
                self.media_paths[chat_id].append(media_path)
            if msg_id:
                self.last_msg_ids[chat_id] = msg_id
                
            count = len(self.batches[chat_id])
            logger.info(f'MessageBatcher: Buffered message in chat {chat_id} (count={count}), waiting {self.batch_debounce_sec}s silence (max {self.batch_max_wait_sec}s)')
            self._schedule_flush(chat_id)

    def record_typing(self, chat_id: int):
        with self._lock:
            if chat_id in self.batches:
                self.typing_time[chat_id] = time.time()
                logger.info(f'MessageBatcher: Typing activity detected in chat {chat_id}, extending window by +{self.typing_extension_sec}s')
                self._schedule_flush(chat_id)

    def _schedule_flush(self, chat_id: int):
        if chat_id in self.flush_tasks and not self.flush_tasks[chat_id].done():
            self.flush_tasks[chat_id].cancel()
        self.flush_tasks[chat_id] = self.loop.create_task(self._wait_and_flush(chat_id))

    async def _wait_and_flush(self, chat_id: int):
        try:
            while True:
                with self._lock:
                    if chat_id not in self.batches:
                        return
                    now = time.time()
                    in_live = now < self.live_chat_until.get(chat_id, 0.0)
                    if in_live:
                        eff_debounce = max(self.batch_debounce_sec, self.live_chat_debounce_sec)
                        eff_max_wait = max(self.batch_max_wait_sec, eff_debounce + 30.0)
                    else:
                        eff_debounce = self.batch_debounce_sec
                        eff_max_wait = self.batch_max_wait_sec

                    time_since_first = now - self.first_msg_time.get(chat_id, now)
                    time_since_last = now - self.last_msg_time.get(chat_id, now)
                    time_since_typing = now - self.typing_time.get(chat_id, 0)
                    
                    # Check max wait
                    if time_since_first >= eff_max_wait:
                        break
                        
                    # Check typing extension
                    if time_since_typing < self.typing_extension_sec:
                        wait_time = min(self.typing_extension_sec - time_since_typing, eff_max_wait - time_since_first)
                    else:
                        wait_time = min(eff_debounce - time_since_last, eff_max_wait - time_since_first)
                    
                    if wait_time <= 0:
                        break
                        
                await asyncio.sleep(wait_time)
                    
            await self.flush_chat(chat_id)
        except asyncio.CancelledError:
            pass
        except Exception as e:
            logger.error(f"Error in _wait_and_flush: {e}")

    async def flush_chat(self, chat_id: int):
        messages_to_dispatch = []
        media_paths = []
        last_msg_id = None
        
        with self._lock:
            if chat_id not in self.batches:
                return
            messages_to_dispatch = self.batches.pop(chat_id)
            media_paths = self.media_paths.pop(chat_id, [])
            last_msg_id = self.last_msg_ids.pop(chat_id, None)
            
            self.first_msg_time.pop(chat_id, None)
            self.last_msg_time.pop(chat_id, None)
            self.typing_time.pop(chat_id, None)
            self.flush_tasks.pop(chat_id, None)
            
        if not messages_to_dispatch:
            return
        logger.info(f'MessageBatcher: Flushing batch for chat {chat_id} (total {len(messages_to_dispatch)} messages)')
            
        # Format batched text
        first_msg = messages_to_dispatch[0]
        if len(messages_to_dispatch) == 1:
            combined_text = first_msg.get("text", "")
        else:
            lines = []
            for msg in messages_to_dispatch:
                ts = time.strftime("[%H:%M:%S]", time.localtime(msg.get("timestamp", time.time())))
                txt = msg.get("text", "")
                lines.append(f"{ts} {txt}")
            combined_text = "\n".join(lines)
            
        try:
            res = self.callback(
                first_msg.get("name", ""),
                first_msg.get("username", ""),
                first_msg.get("user_id", 0),
                combined_text,
                first_msg.get("chat_title", ""),
                chat_id,
                first_msg.get("target"),
                media_paths[0] if media_paths else None,
                media_paths,
                last_msg_id
            )
            if asyncio.iscoroutine(res):
                await res
        except Exception as e:
            logger.error(f"Error in MessageBatcher callback: {e}")

    async def flush_all(self):
        chat_ids = []
        with self._lock:
            chat_ids = list(self.batches.keys())
        for cid in chat_ids:
            if cid in self.flush_tasks and not self.flush_tasks[cid].done():
                self.flush_tasks[cid].cancel()
            await self.flush_chat(cid)


class UserbotWatcher:
    def __init__(
        self,
        config_manager,
        bridge_loop: Optional[asyncio.AbstractEventLoop] = None,
        on_message_callback: Optional[Callable] = None,
        on_outgoing_callback: Optional[Callable] = None,
    ):
        self.config_manager = config_manager
        self.bridge_loop = bridge_loop
        self.on_message_callback = on_message_callback
        self.on_outgoing_callback = on_outgoing_callback
        self.client: Optional[Client] = None
        self._watcher_loop: Optional[asyncio.AbstractEventLoop] = None
        self._thread: Optional[threading.Thread] = None
        self._running = False
        self.status = "STOPPED"
        self._status_lock = threading.Lock()
        self._save_state_lock = threading.Lock()
        self._outgoing_lock = threading.Lock()
        self._history_write_lock = threading.Lock()
        self._self_user_id: Optional[int] = None
        self._last_send_error: Optional[Tuple[str, str]] = None
        self._is_mtproto_online = False
        self._disconnect_event: Optional[asyncio.Event] = None
        self._seen_messages = deque(maxlen=500)
        self._last_outgoing_msg_id: Dict[int, int] = {}
        self._bridge_sending_inflight: Dict[int, int] = {}
        self._bridge_sending_any: int = 0
        self._bridge_sent_msg_ids = deque(maxlen=200)
        self._history_seen_ids = deque(maxlen=1000)
        self.token_bucket = TokenBucket(minute_limit=30, hour_limit=100, cooldown_seconds=900.0)
        self.resolve_limiter = UsernameResolveLimiter(max_per_hour=5)
        self.batcher: Optional[MessageBatcher] = None
        
        self.last_pts = 0
        self.last_date = 0
        self._sync_lock: Optional[asyncio.Lock] = None
        self._catch_up_lock: Optional[asyncio.Lock] = None
        self._last_seen_msg_id: Dict[int, int] = {}
        self._last_online_wall_ts: float = time.time()
        self._startup_sync_task: Optional[asyncio.Task] = None

        try:
            if hasattr(self.config_manager, "get_watched_targets"):
                targets = self.config_manager.get_watched_targets()
                for t in targets:
                    uname = str(t.get("username") or "").strip().lower().lstrip("@")
                    cid = t.get("chat_id", 0)
                    if uname and cid:
                        self.resolve_limiter.record_resolved(uname, int(cid))
        except Exception as e:
            logger.warning(f"Failed to preload UsernameResolveLimiter cache: {e}")

    def get_last_outgoing_msg_id(self, chat_id: int) -> int:
        with self._outgoing_lock:
            return int(self._last_outgoing_msg_id.get(int(chat_id), 0))

    def _record_outgoing_msg_id(self, chat_id: int, msg_id: int) -> None:
        cid = int(chat_id or 0)
        mid = int(msg_id or 0)
        if cid == 0 or mid <= 0:
            return
        with self._outgoing_lock:
            if mid > self._last_outgoing_msg_id.get(cid, 0):
                self._last_outgoing_msg_id[cid] = mid

    @staticmethod
    def _format_message_for_history(message) -> str:
        body = (getattr(message, "text", None) or getattr(message, "caption", None) or "").strip()
        tag = ""
        if getattr(message, "photo", None):
            tag = "[Фото]"
        elif getattr(message, "voice", None):
            dur = getattr(message.voice, "duration", 0) or 0
            tag = f"[Голосовое {dur}с]" if dur else "[Голосовое]"
        elif getattr(message, "video_note", None):
            tag = "[Кружок]"
        elif getattr(message, "video", None):
            tag = "[Видео]"
        elif getattr(message, "sticker", None):
            em = getattr(message.sticker, "emoji", "") or ""
            tag = f"[Стикер {em}]".strip()
        elif getattr(message, "audio", None):
            tag = "[Аудио]"
        elif getattr(message, "animation", None):
            tag = "[GIF]"
        elif getattr(message, "document", None):
            fn = getattr(message.document, "file_name", "") or "файл"
            tag = f"[Документ: {fn}]"
        elif getattr(message, "location", None):
            tag = "[Геолокация]"
        elif getattr(message, "contact", None):
            tag = "[Контакт]"
        elif getattr(message, "poll", None):
            tag = "[Опрос]"
        if tag and body:
            return f"{tag} {body}"
        return body or tag

    def _append_secretary_history(
        self,
        chat_id: int,
        msg_id: int,
        is_outgoing: bool,
        text: str,
        timestamp: float = 0.0,
    ) -> None:
        if not text:
            return
        watcher_cfg = (self.config_manager.get("watcher", {}) or {}) if hasattr(self.config_manager, "get") else {}
        raw_dir = str(watcher_cfg.get("secretary_history_dir", "") or "").strip()
        if not raw_dir:
            return
        cid = int(chat_id or 0)
        mid = int(msg_id or 0)
        if cid == 0:
            return
        if mid > 0:
            dedup = (cid, mid)
            with self._history_write_lock:
                if dedup in self._history_seen_ids:
                    return
                self._history_seen_ids.append(dedup)

        clean_text = text.replace("\r\n", "\n").replace("\r", "\n")
        if "\n" in clean_text:
            clean_text = "\n    ".join(clean_text.split("\n"))
        date_str = time.strftime("%Y-%m-%d %H:%M", time.localtime(timestamp or time.time()))

        def _write():
            try:
                contacts_root = Path(raw_dir)
                if not contacts_root.is_dir():
                    return
                prefix = f"{cid}_"
                matches = sorted(
                    p for p in contacts_root.iterdir()
                    if p.is_dir() and p.name.startswith(prefix)
                )
                if not matches:
                    return
                folder = matches[0]
                label = folder.name.split("_", 1)[1] if "_" in folder.name else "Собеседник"
                who = "Я" if is_outgoing else (label or "Собеседник")
                hist_path = folder / "history.txt"
                line = f"[{date_str}] {who}: {clean_text}\n"
                with self._history_write_lock:
                    with open(hist_path, "a", encoding="utf-8") as hf:
                        hf.write(line)
            except Exception as he:
                logger.debug(f"UserbotWatcher: Failed to append secretary history for chat {cid}: {he}")

        if self._watcher_loop and self._watcher_loop.is_running():
            self._watcher_loop.run_in_executor(None, _write)
        else:
            _write()

    def _get_sync_state_path(self) -> Path:
        return self.config_manager.base_dir / "userbot_sync_state.json"

    def _load_sync_state(self):
        state_path = self._get_sync_state_path()
        try:
            if state_path.exists():
                with open(state_path, "r", encoding="utf-8") as f:
                    data = json.load(f)
                    self.last_pts = data.get("last_pts", 0)
                    self.last_date = data.get("last_date", 0)
                    self._last_online_wall_ts = data.get("last_wall_ts", time.time())
                    self._last_seen_msg_id = {int(k): int(v) for k, v in data.get("last_seen_msg_id", {}).items()}
                    with self._outgoing_lock:
                        self._last_outgoing_msg_id = {
                            int(k): int(v) for k, v in data.get("last_outgoing_msg_id", {}).items()
                        }
                    seen = data.get("seen_messages", [])
                    self._seen_messages.clear()
                    for item in seen:
                        if isinstance(item, (list, tuple)) and len(item) == 2:
                            self._seen_messages.append((item[0], item[1]))
                logger.info(f"Loaded sync state: pts={self.last_pts}, date={self.last_date}, seen={len(self._seen_messages)}")
        except Exception as e:
            logger.warning(f"Failed to load sync state: {e}")

    def _save_sync_state(self):
        state_path = self._get_sync_state_path()
        # W7: Snapshot mutable collections before handing off to executor thread
        with self._outgoing_lock:
            outgoing_snapshot = dict(self._last_outgoing_msg_id)
        data = {
            "last_pts": self.last_pts,
            "last_date": self.last_date,
            "last_wall_ts": self._last_online_wall_ts,
            "last_seen_msg_id": dict(self._last_seen_msg_id),
            "last_outgoing_msg_id": outgoing_snapshot,
            "seen_messages": list(self._seen_messages)
        }
        
        def save():
            temp_path = None
            try:
                with self._save_state_lock:
                    state_path.parent.mkdir(parents=True, exist_ok=True)
                    fd, temp_path = tempfile.mkstemp(dir=state_path.parent, prefix="sync_state_", suffix=".json.tmp")
                    with os.fdopen(fd, "w", encoding="utf-8") as f:
                        json.dump(data, f, ensure_ascii=False)
                        f.flush()
                        os.fsync(f.fileno())
                    # W3: Atomic os.replace (Win32 MoveFileExW) with short retry for AV/Indexer locks
                    last_err = None
                    for attempt in range(5):
                        try:
                            os.replace(temp_path, state_path)
                            temp_path = None
                            last_err = None
                            break
                        except PermissionError as pe:
                            last_err = pe
                            time.sleep(0.04 * (attempt + 1))
                    if last_err is not None:
                        raise last_err
            except Exception as e:
                logger.warning(f"Failed to save sync state: {e}")
            finally:
                if temp_path and os.path.exists(temp_path):
                    try:
                        os.unlink(temp_path)
                    except OSError:
                        pass

        if self._watcher_loop and self._watcher_loop.is_running():
            self._watcher_loop.run_in_executor(None, save)
        else:
            save()

    async def _sync_difference(self, message_handler):
        async with self._sync_lock:
            try:
                if self.last_pts == 0:
                    state = await self.client.invoke(raw_functions.updates.GetState())
                    self.last_pts = state.pts
                    self.last_date = state.date
                    self._save_sync_state()
                    logger.info(f"Initialized sync state: pts={self.last_pts}, date={self.last_date}")
                    return

                logger.info(f"Catch-Up: Starting sync from pts={self.last_pts}")
                iterations = 0
                max_iterations = 25
                too_long_hits = 0
                while iterations < max_iterations:
                    iterations += 1
                    diff = await self.client.invoke(raw_functions.updates.GetDifference(
                        pts=self.last_pts,
                        date=self.last_date,
                        qts=-1
                    ))

                    if isinstance(diff, raw_types.updates.DifferenceEmpty):
                        self.last_date = diff.date
                        self._save_sync_state()
                        logger.info("Catch-Up: DifferenceEmpty, sync complete.")
                        break
                    
                    elif isinstance(diff, raw_types.updates.DifferenceTooLong):
                        self.last_pts = diff.pts
                        self._save_sync_state()
                        logger.warning(
                            f"Catch-Up: DifferenceTooLong, updated pts to {self.last_pts}. Triggering history catch-up..."
                        )
                        try:
                            await self._catch_up_missed_messages(
                                message_handler,
                                self._last_online_wall_ts,
                                max_per_chat=100,
                            )
                        except Exception as cu_err:
                            logger.warning(f"Catch-Up: DifferenceTooLong history recovery error: {cu_err}")
                        too_long_hits += 1
                        if too_long_hits >= 2:
                            logger.warning("Catch-Up: Repeated DifferenceTooLong, ending sync cycle cleanly.")
                            break
                        continue
                    
                    elif isinstance(diff, (raw_types.updates.Difference, raw_types.updates.DifferenceSlice)):
                        users = {u.id: u for u in diff.users}
                        chats = {c.id: c for c in diff.chats}

                        def _peer_to_chat_id(peer) -> int:
                            if isinstance(peer, raw_types.PeerUser):
                                return int(peer.user_id)
                            if isinstance(peer, raw_types.PeerChat):
                                return -int(peer.chat_id)
                            if isinstance(peer, raw_types.PeerChannel):
                                return int(f"-100{peer.channel_id}")
                            return 0

                        for raw_m in diff.new_messages:
                            if isinstance(raw_m, raw_types.MessageEmpty):
                                continue
                            if getattr(raw_m, "out", False):
                                out_cid = _peer_to_chat_id(getattr(raw_m, "peer_id", None))
                                out_mid = int(getattr(raw_m, "id", 0) or 0)
                                if out_cid and out_mid > 0:
                                    self._record_outgoing_msg_id(out_cid, out_mid)
                                    if self.batcher:
                                        self.batcher.cancel_chat(out_cid, up_to_msg_id=out_mid)

                        for raw_m in diff.new_messages:
                            if isinstance(raw_m, raw_types.MessageEmpty) or getattr(raw_m, "out", False):
                                continue
                            in_cid = _peer_to_chat_id(getattr(raw_m, "peer_id", None))
                            in_mid = int(getattr(raw_m, "id", 0) or 0)
                            if in_cid and in_mid > 0 and self.get_last_outgoing_msg_id(in_cid) >= in_mid:
                                continue
                            try:
                                parsed = await pyrogram.types.Message._parse(self.client, raw_m, users, chats)
                                if parsed:
                                    await message_handler(self.client, parsed)
                            except Exception as parse_e:
                                logger.error(f"Catch-Up: Error parsing message: {parse_e}")
                        
                        if isinstance(diff, raw_types.updates.DifferenceSlice):
                            self.last_pts = diff.intermediate_state.pts
                            self.last_date = diff.intermediate_state.date
                            self._save_sync_state()
                            logger.info(f"Catch-Up: DifferenceSlice processed, updated pts to {self.last_pts}")
                            continue
                        
                        elif isinstance(diff, raw_types.updates.Difference):
                            self.last_pts = diff.state.pts
                            self.last_date = diff.state.date
                            self._save_sync_state()
                            logger.info(f"Catch-Up: Difference processed, updated pts to {self.last_pts}. Sync complete.")
                            break
                            
            except Exception as e:
                err_upper = str(e).upper()
                if any(tok in err_upper for tok in ("PERSISTENT_TIMESTAMP_INVALID", "PERSISTENT_TIMESTAMP_OUTDATED", "PTS_INVALID")):
                    logger.warning(f"Catch-Up: Sync state stale ({e}). Resetting pts via GetState() and catching up history...")
                    try:
                        state = await self.client.invoke(raw_functions.updates.GetState())
                        self.last_pts = state.pts
                        self.last_date = state.date
                        self._save_sync_state()
                    except Exception as st_err:
                        logger.warning(f"Catch-Up: GetState reset failed: {st_err}")
                    try:
                        await self._catch_up_missed_messages(
                            message_handler,
                            self._last_online_wall_ts,
                            max_per_chat=100,
                        )
                    except Exception as cu_err:
                        logger.warning(f"Catch-Up: Stale state history catch-up failed: {cu_err}")
                else:
                    logger.error(f"Error during Catch-Up sync: {e}")

    async def _catch_up_missed_messages(self, message_handler, since_wall_ts: float, max_per_chat: int = 50):
        """Подхватывает сообщения из отслеживаемых чатов через get_chat_history, пришедшие во время сна ПК или реконнекта."""
        if not self.client or not hasattr(self.config_manager, "get_watched_targets"):
            return
        if self._catch_up_lock is None:
            self._catch_up_lock = asyncio.Lock()

        limit = max(1, min(int(max_per_chat), 100))
        async with self._catch_up_lock:
            targets = self.config_manager.get_watched_targets()
            active_chat_ids = []
            for t in targets:
                cid = int(t.get("chat_id", 0) or 0)
                is_act = bool(t.get("active_bridges")) if t.get("bridges") else t.get("is_active", True)
                if cid != 0 and is_act and cid not in active_chat_ids:
                    active_chat_ids.append(cid)

            delivered_any = False
            for idx, cid in enumerate(active_chat_ids):
                if idx > 0:
                    await asyncio.sleep(0.25)
                try:
                    watermark_id = self._last_seen_msg_id.get(cid, 0)
                    last_out_id = self.get_last_outgoing_msg_id(cid)
                    missed_msgs = []
                    async for hist_msg in self.client.get_chat_history(cid, limit=limit):
                        if not hist_msg:
                            continue
                        m_id = getattr(hist_msg, "id", 0) or getattr(hist_msg, "message_id", 0) or 0
                        if getattr(hist_msg, "outgoing", False):
                            if m_id:
                                self._record_outgoing_msg_id(cid, m_id)
                                if m_id > self._last_seen_msg_id.get(cid, 0):
                                    self._last_seen_msg_id[cid] = m_id
                            break
                        if last_out_id > 0 and m_id <= last_out_id:
                            break
                        m_ts = hist_msg.date.timestamp() if getattr(hist_msg, "date", None) else 0.0
                        if (cid, m_id) in self._seen_messages:
                            continue
                        if watermark_id > 0:
                            if m_id <= watermark_id:
                                break
                            missed_msgs.append(hist_msg)
                        elif m_ts >= (since_wall_ts - 30.0):
                            missed_msgs.append(hist_msg)
                        else:
                            break
                    for m in reversed(missed_msgs):
                        await message_handler(self.client, m)
                        delivered_any = True
                except FloodWait as fw:
                    wait_sec = getattr(fw, "value", 5)
                    logger.warning(f"UserbotWatcher: FloodWait ({wait_sec}s) during history catch-up for chat {cid}.")
                    if wait_sec > 10:
                        logger.warning("UserbotWatcher: Stopping remaining catch-up chats due to FloodWait > 10s.")
                        break
                    await asyncio.sleep(wait_sec)
                except Exception as cu_err:
                    logger.debug(f"UserbotWatcher: Catch-up skipped for chat {cid}: {cu_err}")

            if delivered_any:
                self._last_online_wall_ts = time.time()
                self._save_sync_state()

    def _cleanup_stale_media_temps(self, max_age_sec: float = 600.0) -> int:
        """Removes stale watched_*.temp files left behind by interrupted Pyrogram downloads."""
        removed = 0
        try:
            temp_dir = getattr(self.config_manager, "temp_dir", None)
            if not temp_dir:
                return 0
            temp_path = Path(temp_dir)
            if not temp_path.is_dir():
                return 0
            now = time.time()
            for p in temp_path.glob("watched_*.temp"):
                try:
                    if not p.is_file():
                        continue
                    if (now - p.stat().st_mtime) >= max_age_sec:
                        p.unlink()
                        removed += 1
                except OSError:
                    pass
            if removed:
                logger.info(f"UserbotWatcher: Cleaned up {removed} stale watched_*.temp file(s).")
        except Exception as e:
            logger.debug(f"UserbotWatcher: Failed to clean stale media temp files: {e}")
        return removed

    @staticmethod
    def _remove_temp_download_file(dest_path: str) -> None:
        for candidate in (f"{dest_path}.temp",):
            try:
                if os.path.exists(candidate):
                    os.remove(candidate)
            except OSError:
                pass

    async def _download_watched_media(
        self,
        message,
        dest_path: str,
        timeout_sec: float = 60.0,
        max_attempts: int = 2,
        retry_delay_sec: float = 3.0,
    ) -> Optional[str]:
        """Downloads watched media with strict per-attempt timeout, temp cleanup, and retry."""
        eff_timeout = max(0.05, float(timeout_sec))
        eff_attempts = max(1, int(max_attempts))
        eff_delay = max(0.0, float(retry_delay_sec))
        chat_id = getattr(getattr(message, "chat", None), "id", 0) or 0
        msg_id = getattr(message, "id", None) or getattr(message, "message_id", 0) or 0

        for attempt in range(1, eff_attempts + 1):
            target_msg = message
            if attempt > 1 and self.client and chat_id and msg_id and hasattr(self.client, "get_messages"):
                try:
                    refreshed = await asyncio.wait_for(
                        self.client.get_messages(chat_id, msg_id),
                        timeout=min(10.0, eff_timeout),
                    )
                    if refreshed and (getattr(refreshed, "photo", None) or getattr(refreshed, "document", None)):
                        target_msg = refreshed
                except asyncio.CancelledError:
                    self._remove_temp_download_file(dest_path)
                    raise
                except Exception as ref_err:
                    logger.debug(
                        f"UserbotWatcher: Could not refresh message {chat_id}:{msg_id} before retry: {ref_err}"
                    )

            try:
                downloaded = await asyncio.wait_for(
                    target_msg.download(file_name=dest_path),
                    timeout=eff_timeout,
                )
                if downloaded:
                    dl_str = str(downloaded)
                    if os.path.exists(dl_str) and os.path.getsize(dl_str) == 0:
                        logger.warning(
                            f"UserbotWatcher: Empty media file downloaded for chat {chat_id} msg {msg_id} "
                            f"(attempt {attempt}/{eff_attempts})."
                        )
                        try:
                            os.remove(dl_str)
                        except OSError:
                            pass
                        downloaded = None
                    else:
                        if attempt > 1:
                            logger.info(
                                f"UserbotWatcher: Media download succeeded on retry {attempt}/{eff_attempts} "
                                f"for chat {chat_id} msg {msg_id}."
                            )
                        return dl_str
                else:
                    logger.warning(
                        f"UserbotWatcher: Media download returned empty result for chat {chat_id} msg {msg_id} "
                        f"(attempt {attempt}/{eff_attempts})."
                    )
                self._remove_temp_download_file(dest_path)
            except asyncio.TimeoutError:
                self._remove_temp_download_file(dest_path)
                logger.warning(
                    f"UserbotWatcher: Media download timed out after {eff_timeout:.1f}s for chat {chat_id} "
                    f"msg {msg_id} (attempt {attempt}/{eff_attempts})."
                )
            except asyncio.CancelledError:
                self._remove_temp_download_file(dest_path)
                raise
            except Exception as ex:
                self._remove_temp_download_file(dest_path)
                log_fn = logger.warning if attempt < eff_attempts else logger.error
                log_fn(
                    f"UserbotWatcher: Failed to download watched media in chat {chat_id} msg {msg_id} "
                    f"(attempt {attempt}/{eff_attempts}): {ex}"
                )

            if attempt < eff_attempts and eff_delay > 0:
                await asyncio.sleep(eff_delay)

        return None

    def _self_heal_status_if_connected(self, reason: str = "") -> bool:
        """Restores ACTIVE only from DISCONNECTED when the underlying Pyrogram client is actually connected."""
        if not self._running or not self.client or not getattr(self.client, "is_connected", False):
            return False
        if self.get_status() != "DISCONNECTED":
            return False
        self._is_mtproto_online = True
        self.set_status("ACTIVE")
        if self._disconnect_event:
            try:
                if self._watcher_loop and self._watcher_loop.is_running():
                    try:
                        running_loop = asyncio.get_running_loop()
                    except RuntimeError:
                        running_loop = None
                    if running_loop is self._watcher_loop:
                        self._disconnect_event.clear()
                    else:
                        self._watcher_loop.call_soon_threadsafe(self._disconnect_event.clear)
                else:
                    self._disconnect_event.clear()
            except Exception:
                pass
        logger.info(f"UserbotWatcher: Self-healed status DISCONNECTED -> ACTIVE ({reason}).")
        return True

    def set_status(self, new_status: str):
        with self._status_lock:
            self.status = new_status

    def get_status(self) -> str:
        with self._status_lock:
            return self.status

    def start(self):
        if self._running:
            return
        
        self.set_status("STARTING")
        self._running = True
        self._thread = threading.Thread(target=self._run_loop, daemon=True, name="UserbotWatcherThread")
        self._thread.start()

    def _run_loop(self):
        self._watcher_loop = asyncio.new_event_loop()
        asyncio.set_event_loop(self._watcher_loop)
        
        def _dispatch_batch(*args):
            if not self.on_message_callback:
                return
            try:
                try:
                    res = self.on_message_callback(*args)
                except TypeError:
                    res = self.on_message_callback(*args[:8])
                if asyncio.iscoroutine(res):
                    if self.bridge_loop and self.bridge_loop.is_running():
                        asyncio.run_coroutine_threadsafe(res, self.bridge_loop)
                    else:
                        asyncio.create_task(res)
            except Exception as ex:
                logger.error(f"Error executing on_message_callback from batch: {ex}")
                
        watcher_config = self.config_manager.get('watcher', {}) if hasattr(self.config_manager, 'get') else {}
        b_debounce = float(watcher_config.get('batch_debounce_sec', 25.0))
        b_max_wait = float(watcher_config.get('batch_max_wait_sec', 60.0))
        t_ext = float(watcher_config.get('typing_extension_sec', 10.0))
        live_debounce = float(watcher_config.get('live_chat_debounce_sec', 90.0))
        live_window = float(watcher_config.get('live_chat_window_sec', 180.0))
        
        self.batcher = MessageBatcher(
            callback=_dispatch_batch,
            batch_debounce_sec=b_debounce,
            batch_max_wait_sec=b_max_wait,
            typing_extension_sec=t_ext,
            loop=self._watcher_loop,
            live_chat_debounce_sec=live_debounce,
            live_chat_window_sec=live_window,
        )
        
        try:
            self._watcher_loop.run_until_complete(self._init_and_run())
        except Exception as e:
            logger.error(f"UserbotWatcher loop crashed: {e}")
            self.set_status("ERROR")
        finally:
            if self.batcher:
                self._watcher_loop.run_until_complete(self.batcher.flush_all())
            self._watcher_loop.close()
            self._running = False

    async def _init_and_run(self):
        self._sync_lock = asyncio.Lock()
        self._load_sync_state()
        self._cleanup_stale_media_temps()

        watcher_config = self.config_manager.get("watcher", {})
        if not watcher_config.get("enabled", True):
            self.set_status("DISABLED")
            return

        api_id = watcher_config.get("api_id")
        api_hash = watcher_config.get("api_hash")
        
        if not api_id or not api_hash:
            logger.warning("api_id or api_hash missing for UserbotWatcher. Disabling.")
            self.set_status("DISABLED")
            return
            
        session_path = watcher_config.get("session_path")
        if not session_path:
            session_path = str(self.config_manager.base_dir / "telegram_user_session")
            
        try:
            from src.utils.dpapi_helper import unprotect_secret
            decrypted_hash = unprotect_secret(api_hash)
        except Exception as e:
            logger.warning(f"Failed to decrypt api_hash: {e}")
            decrypted_hash = api_hash

        session_name = session_path
        if session_name.endswith('.session'):
            session_name = session_name[:-8]

        self.client = Client(
            name=session_name,
            api_id=api_id,
            api_hash=decrypted_hash,
            in_memory=False,
            device_model="Desktop",
            system_version="Windows 11 x64",
            app_version="1.0.0",
        )

        async def message_handler(client, message):
            if not message or not message.chat or (getattr(message, "outgoing", False) is True):
                return
            if getattr(message, "from_user", None) and (getattr(message.from_user, "is_self", False) is True):
                return
            self._self_heal_status_if_connected("incoming update")

            try:
                chat_id = message.chat.id
                msg_id = getattr(message, "id", None) or getattr(message, "message_id", 0) or 0
                if msg_id:
                    dedup_key = (chat_id, msg_id)
                    if dedup_key in self._seen_messages:
                        logger.debug(f"UserbotWatcher: Skipping duplicate message {dedup_key}")
                        return
                    self._seen_messages.append(dedup_key)
                    if msg_id > self._last_seen_msg_id.get(chat_id, 0):
                        self._last_seen_msg_id[chat_id] = msg_id
                    self._last_online_wall_ts = time.time()
                    self._save_sync_state()

                chat_title = message.chat.title or ""
                from_user = message.from_user
                username = from_user.username or "" if from_user else ""
                user_id = from_user.id if from_user else 0
                
                name = ""
                if from_user:
                    name = from_user.first_name or ""
                    if from_user.last_name:
                        name += f" {from_user.last_name}"
                else:
                    name = chat_title or "Неизвестный"
                    
                text = message.text or message.caption or ""
                
                bridges = self.config_manager.get("bridges", [])
                is_watched = False
                target = None

                matched_bids = []
                for bridge in bridges:
                    bid = bridge.get("id")
                    if bid:
                        w_ok, w_target = self.config_manager.is_message_watched(
                            chat_id=chat_id,
                            username=username,
                            text=text,
                            sender_name=name,
                            chat_title=chat_title,
                            bridge_id=bid
                        )
                        if w_ok:
                            is_watched = True
                            matched_bids.append(bid)
                            if target is None:
                                target = w_target

                if is_watched and target is not None and matched_bids:
                    merged_bids = list(dict.fromkeys((target.get("active_bridges") or []) + matched_bids))
                    target["active_bridges"] = merged_bids
                
                if not is_watched:
                    is_watched, target = self.config_manager.is_message_watched(
                        chat_id=chat_id, 
                        username=username, 
                        text=text, 
                        sender_name=name, 
                        chat_title=chat_title
                    )
                logger.info(
                    f"UserbotWatcher: Incoming message from '{name}' (@{username}, chat_id={chat_id}): "
                    f"watched={is_watched}, text='{text[:60]}'"
                )
                
                if is_watched:
                    msg_ts = getattr(message, "date", None) and message.date.timestamp() or time.time()
                    hist_text = self._format_message_for_history(message)
                    if hist_text:
                        self._append_secretary_history(chat_id, msg_id, is_outgoing=False, text=hist_text, timestamp=msg_ts)

                media_path = None
                if is_watched:
                    has_photo = bool(getattr(message, "photo", None))
                    doc = getattr(message, "document", None)
                    doc_mime = (getattr(doc, "mime_type", "") or "").lower() if doc else ""
                    has_image_doc = bool(doc and doc_mime.startswith("image/"))
                    if has_photo or has_image_doc:
                        MAX_MEDIA_BYTES = 20 * 1024 * 1024
                        ALLOWED_IMG_EXTS = {".jpg", ".jpeg", ".png", ".webp"}
                        media_obj = message.photo if has_photo else doc
                        file_size = getattr(media_obj, "file_size", 0) or 0
                        if file_size > MAX_MEDIA_BYTES:
                            logger.warning(
                                f"Watched media in chat {chat_id} exceeds 20 MB limit ({file_size} bytes). Skipping download."
                            )
                        else:
                            temp_dir = getattr(self.config_manager, "temp_dir", None)
                            temp_dir = Path(temp_dir) if temp_dir else (Path.home() / ".telegram_most" / "temp")
                            temp_dir.mkdir(parents=True, exist_ok=True)
                            msg_id = getattr(message, "id", None) or getattr(message, "message_id", 0) or 0
                            ts_ms = int(time.time() * 1000)
                            if has_photo:
                                dest_path = str(temp_dir / f"watched_photo_{ts_ms}_{msg_id}.jpg")
                            else:
                                raw_ext = Path(getattr(doc, "file_name", "") or "img.png").suffix.lower()
                                safe_ext = raw_ext if raw_ext in ALLOWED_IMG_EXTS else ".png"
                                dest_path = str(temp_dir / f"watched_doc_{ts_ms}_{msg_id}{safe_ext}")
                            w_cfg = (self.config_manager.get("watcher", {}) or {}) if hasattr(self.config_manager, "get") else {}
                            try:
                                dl_timeout = float(w_cfg.get("media_download_timeout_sec", 60.0))
                            except (TypeError, ValueError):
                                dl_timeout = 60.0
                            try:
                                dl_retries = max(0, min(5, int(w_cfg.get("media_download_retries", 1))))
                            except (TypeError, ValueError):
                                dl_retries = 1
                            try:
                                dl_retry_delay = max(0.0, float(w_cfg.get("media_download_retry_delay_sec", 3.0)))
                            except (TypeError, ValueError):
                                dl_retry_delay = 3.0
                            media_path = await self._download_watched_media(
                                message,
                                dest_path,
                                timeout_sec=dl_timeout,
                                max_attempts=1 + dl_retries,
                                retry_delay_sec=dl_retry_delay,
                            )

                if is_watched and (text or media_path):
                    if self.batcher:
                        msg_data = {
                            "name": name,
                            "username": username,
                            "user_id": user_id,
                            "text": text,
                            "chat_title": chat_title,
                            "target": target,
                            "timestamp": getattr(message, "date", None) and message.date.timestamp() or time.time()
                        }
                        self.batcher.add_message(chat_id, msg_data, media_path, msg_id)
                    elif self.on_message_callback:
                        try:
                            res = self.on_message_callback(
                                name, username, user_id, text, chat_title, chat_id, target, media_path=media_path, last_msg_id=msg_id
                            )
                        except TypeError:
                            res = self.on_message_callback(
                                name, username, user_id, text, chat_title, chat_id, target, media_path=media_path
                            )
                        if asyncio.iscoroutine(res):
                            asyncio.create_task(res)
            except Exception as e:
                logger.error(f"Error in UserbotWatcher message_handler: {e}")

        original_handle_updates = self.client.handle_updates
        
        async def custom_handle_updates(update):
            if isinstance(update, raw_types.UpdatesTooLong):
                logger.warning("Caught raw.types.UpdatesTooLong! Initiating catch-up sync...")
                asyncio.create_task(self._sync_difference(message_handler))
                return await original_handle_updates(update)

            def extract_pts(obj):
                if hasattr(obj, 'pts') and isinstance(obj.pts, int):
                    return obj.pts
                if hasattr(obj, 'updates'):
                    for u in obj.updates:
                        res = extract_pts(u)
                        if res:
                            return res
                if hasattr(obj, 'update'):
                    return extract_pts(obj.update)
                return None

            update_pts = extract_pts(update)
            if update_pts and update_pts > self.last_pts:
                self.last_pts = update_pts
                self._save_sync_state()

            return await original_handle_updates(update)

        self.client.handle_updates = custom_handle_updates

        async def raw_typing_handler(client, update, users, chats):
            import pyrogram
            chat_id = _extract_typing_chat_id(update)
            if chat_id and self.batcher:
                self.batcher.record_typing(chat_id)
            raise pyrogram.ContinuePropagation()

        self._disconnect_event = asyncio.Event()

        async def disconnect_handler(client):
            logger.warning("UserbotWatcher: Disconnected from MTProto.")
            self._is_mtproto_online = False
            self.set_status("DISCONNECTED")
            if self.batcher:
                await self.batcher.flush_all()
            if self._disconnect_event:
                self._disconnect_event.set()

        async def outgoing_message_handler(client, message):
            if not message or not message.chat:
                return
            self._self_heal_status_if_connected("outgoing update")
            try:
                chat_id = int(message.chat.id)
                if self._self_user_id is not None and chat_id == self._self_user_id:
                    return
                msg_id = int(getattr(message, "id", None) or getattr(message, "message_id", 0) or 0)
                if msg_id <= 0:
                    return

                is_watched_chat = False
                if hasattr(self.config_manager, "get_watched_targets"):
                    try:
                        targets = self.config_manager.get_watched_targets()
                        is_watched_chat = any(int(t.get("chat_id", 0) or 0) == chat_id for t in targets)
                    except Exception:
                        pass
                in_batch = bool(self.batcher and chat_id in self.batcher.batches)
                if not is_watched_chat and not in_batch:
                    return

                with self._outgoing_lock:
                    sent_by_bridge = (
                        (chat_id, msg_id) in self._bridge_sent_msg_ids
                        or self._bridge_sending_inflight.get(chat_id, 0) > 0
                        or self._bridge_sending_any > 0
                    )
                is_manual = not sent_by_bridge

                self._record_outgoing_msg_id(chat_id, msg_id)
                if msg_id > self._last_seen_msg_id.get(chat_id, 0):
                    self._last_seen_msg_id[chat_id] = msg_id
                self._last_online_wall_ts = time.time()
                self._save_sync_state()

                msg_ts = getattr(message, "date", None) and message.date.timestamp() or time.time()
                hist_text = self._format_message_for_history(message)
                if hist_text:
                    self._append_secretary_history(chat_id, msg_id, is_outgoing=True, text=hist_text, timestamp=msg_ts)

                if self.batcher:
                    self.batcher.cancel_chat(chat_id, up_to_msg_id=msg_id)
                    if is_manual:
                        self.batcher.mark_owner_manual_reply(chat_id)

                if self.on_outgoing_callback:
                    try:
                        res = self.on_outgoing_callback(chat_id, msg_id, is_manual)
                        if asyncio.iscoroutine(res):
                            if self.bridge_loop and self.bridge_loop.is_running():
                                asyncio.run_coroutine_threadsafe(res, self.bridge_loop)
                            else:
                                asyncio.create_task(res)
                    except Exception as cb_err:
                        logger.error(f"Error executing on_outgoing_callback: {cb_err}")
            except Exception as e:
                logger.error(f"Error in UserbotWatcher outgoing_message_handler: {e}")

        async def _register_client_handlers():
            if hasattr(self.client, "dispatcher") and hasattr(self.client.dispatcher, "groups"):
                self.client.dispatcher.groups.clear()
            self.client.on_raw_update(group=1)(raw_typing_handler)
            self.client.on_message(filters.incoming & ~filters.me & ~filters.bot)(message_handler)
            self.client.on_message(filters.outgoing & ~filters.bot, group=2)(outgoing_message_handler)
            self.client.on_disconnect()(disconnect_handler)
            await asyncio.sleep(0.01)

        await _register_client_handlers()

        try:
            while self._running:
                try:
                    if not self._is_mtproto_online:
                        self.set_status("CONNECTING")
                        logger.info(f"UserbotWatcher: Connecting Pyrogram client (session: {session_name})...")
                        try:
                            if self.client.is_initialized:
                                await self.client.stop()
                        except Exception as stop_err:
                            logger.debug(f"Error stopping client before connect: {stop_err}")

                        await _register_client_handlers()
                        await self.client.start()
                        try:
                            from src.utils.fs_security import restrict_file_permissions
                            restrict_file_permissions(f"{session_name}.session")
                        except Exception as acl_err:
                            logger.debug(f"Could not restrict session ACL: {acl_err}")
                        try:
                            me = await self.client.get_me()
                            if me and getattr(me, "id", None):
                                self._self_user_id = int(me.id)
                        except Exception as me_err:
                            logger.debug(f"Could not cache self user id: {me_err}")
                        self._is_mtproto_online = True
                        self._disconnect_event.clear()
                        self.set_status("ACTIVE")
                        logger.info("UserbotWatcher: Connected and listening for personal chat updates.")

                        if self._startup_sync_task and not self._startup_sync_task.done():
                            self._startup_sync_task.cancel()

                        async def _run_startup_sync():
                            try:
                                await asyncio.wait_for(self._sync_difference(message_handler), timeout=180.0)
                            except asyncio.CancelledError:
                                raise
                            except asyncio.TimeoutError:
                                logger.warning("UserbotWatcher: Startup _sync_difference timed out after 180s.")
                            except Exception as sd_err:
                                logger.warning(f"UserbotWatcher: Startup _sync_difference error: {sd_err}")

                            try:
                                await asyncio.wait_for(
                                    self._catch_up_missed_messages(message_handler, self._last_online_wall_ts),
                                    timeout=120.0,
                                )
                            except asyncio.CancelledError:
                                raise
                            except asyncio.TimeoutError:
                                logger.warning("UserbotWatcher: Startup _catch_up_missed_messages timed out after 120s.")
                            except Exception as cu_err:
                                logger.warning(f"UserbotWatcher: Startup _catch_up_missed_messages error: {cu_err}")

                            try:
                                await asyncio.wait_for(self.scan_and_enrich_all_targets(), timeout=60.0)
                            except asyncio.CancelledError:
                                raise
                            except asyncio.TimeoutError:
                                logger.warning("UserbotWatcher: Startup scan_and_enrich_all_targets timed out after 60s.")
                            except Exception as se_err:
                                logger.warning(f"UserbotWatcher: Startup scan_and_enrich_all_targets error: {se_err}")

                        self._startup_sync_task = asyncio.create_task(_run_startup_sync())

                    last_tick_wall = time.time()
                    woke_from_sleep = False
                    for _ in range(12):
                        try:
                            await asyncio.wait_for(self._disconnect_event.wait(), timeout=5.0)
                            logger.warning("UserbotWatcher: Disconnect signal received.")
                            break
                        except asyncio.TimeoutError:
                            now_wall = time.time()
                            if now_wall - last_tick_wall > 20.0:
                                logger.info(
                                    f"UserbotWatcher: Wall-clock jump detected ({now_wall - last_tick_wall:.1f}s, OS woke from sleep). Triggering reconnect & catch-up..."
                                )
                                self._is_mtproto_online = False
                                self.set_status("DISCONNECTED")
                                self._disconnect_event.set()
                                woke_from_sleep = True
                                break
                            last_tick_wall = now_wall

                    if not woke_from_sleep and not self._disconnect_event.is_set():
                        try:
                            if self.client and self.client.is_initialized:
                                state = await self.client.invoke(raw_functions.updates.GetState())
                                if state.pts > self.last_pts:
                                    logger.info(f"Watchdog detected pts lag (current: {self.last_pts}, server: {state.pts}). Triggering catch-up...")
                                    asyncio.create_task(self._sync_difference(message_handler))
                                    asyncio.create_task(self._catch_up_missed_messages(message_handler, self._last_online_wall_ts))
                        except Exception as hb_err:
                            logger.warning(f"UserbotWatcher: Heartbeat ping (GetState) failed ({hb_err}). Marking disconnected...")
                            self._is_mtproto_online = False
                            self.set_status("DISCONNECTED")
                            self._disconnect_event.set()
                        continue

                    if self._running and not self._is_mtproto_online:
                        logger.info("UserbotWatcher: Connection lost detected, will reconnect in 5s...")
                        self.set_status("DISCONNECTED")
                        if self._startup_sync_task and not self._startup_sync_task.done():
                            self._startup_sync_task.cancel()
                        try:
                            if self.client.is_initialized:
                                await self.client.stop()
                        except Exception:
                            pass
                        if self._running:
                            if self._disconnect_event:
                                self._disconnect_event.clear()
                            await self._interruptible_sleep(5)

                except AuthKeyUnregistered:
                    logger.warning("AuthKeyUnregistered: Session is invalid or revoked. Disabling UserbotWatcher.")
                    self.set_status("DISABLED")
                    self._is_mtproto_online = False
                    break
                except FloodWait as fw:
                    logger.warning(f"UserbotWatcher: FloodWait hit ({fw.value}s). Sleeping...")
                    self.set_status("FLOOD_WAIT")
                    self._is_mtproto_online = False
                    await self._interruptible_sleep(fw.value)
                except Exception as e:
                    logger.error(f"Error in UserbotWatcher loop: {e}. Retrying in 5s...")
                    self.set_status("DISCONNECTED")
                    self._is_mtproto_online = False
                    try:
                        if self.client.is_initialized:
                            await self.client.stop()
                    except Exception:
                        pass
                    await self._interruptible_sleep(5)
        finally:
            if self._startup_sync_task and not self._startup_sync_task.done():
                self._startup_sync_task.cancel()
                try:
                    await self._startup_sync_task
                except (asyncio.CancelledError, Exception):
                    pass
            if hasattr(self, "batcher") and self.batcher:
                try:
                    await self.batcher.flush_all()
                except Exception as fe:
                    logger.warning(f"UserbotWatcher: Error flushing batches on shutdown: {fe}")
            if self.client and self.client.is_initialized:
                try:
                    await self.client.stop()
                except Exception:
                    pass

    async def _interruptible_sleep(self, seconds: float) -> None:
        """Sleeps for given seconds, but returns early if self._running is False or disconnect_event is set."""
        if not self._running:
            return
        disconnect_evt = getattr(self, "_disconnect_event", None)
        if disconnect_evt:
            try:
                await asyncio.wait_for(disconnect_evt.wait(), timeout=seconds)
            except asyncio.TimeoutError:
                pass
        else:
            await asyncio.sleep(seconds)

    def stop(self):
        self._running = False
        if hasattr(self, "_disconnect_event") and self._disconnect_event:
            try:
                if self._watcher_loop and self._watcher_loop.is_running():
                    self._watcher_loop.call_soon_threadsafe(self._disconnect_event.set)
            except Exception:
                pass
        if self._thread and self._thread.is_alive():
            self._thread.join(timeout=5)

    async def _resolve_recipient(self, target_user: Any) -> Any:
        recipient = target_user
        if isinstance(target_user, str):
            clean_str = target_user.strip()
            if clean_str.isdigit() or (clean_str.startswith("-") and clean_str[1:].isdigit()):
                recipient = int(clean_str)
            else:
                clean_uname = clean_str.lstrip("@").lower()
                cached_chat_id = self.resolve_limiter.get_cached(clean_uname)
                if cached_chat_id:
                    recipient = cached_chat_id
                else:
                    matched = False
                    if hasattr(self.config_manager, "get_watched_targets"):
                        targets = self.config_manager.get_watched_targets()
                        for t in targets:
                            t_name = str(t.get("name", "")).strip().lower()
                            t_id = str(t.get("id", "")).strip().lower()
                            t_uname = str(t.get("username", "")).strip().lower().lstrip("@")
                            if clean_str.lower() in (t_name, t_id, t_uname):
                                c_id = t.get("chat_id", 0)
                                if c_id:
                                    recipient = int(c_id)
                                    matched = True
                                    self.resolve_limiter.record_resolved(clean_uname, recipient)
                                    break
                                elif t.get("username"):
                                    uname = t["username"].strip().lstrip("@")
                                    recipient = f"@{uname}" if uname else target_user
                                    matched = True
                                    break
                    if not matched:
                        if not clean_str.startswith("@") and not any(ch in clean_str for ch in " ,:/\n"):
                            recipient = f"@{clean_str}"

                    if isinstance(recipient, str) and recipient.startswith("@"):
                        if not self.resolve_limiter.record_resolve_attempt():
                            logger.warning(f"UserbotWatcher: resolve_peer limit exceeded (>5/hour) for '{recipient}'. Dropping to prevent Telegram spam flag.")
                            return None
        return recipient

    def _set_last_send_error(self, code: Optional[str], detail: str = "") -> None:
        with self._status_lock:
            self._last_send_error = (code, detail) if code else None

    def get_last_send_error(self) -> Optional[Tuple[str, str]]:
        with self._status_lock:
            return self._last_send_error

    def _is_self_target(self, recipient: Any) -> bool:
        """W2 Defense-in-Depth: Blocks sending to Saved Messages / owner account after resolution."""
        if recipient is None:
            return True
        s = str(recipient).strip().lower()
        s_clean = s.lstrip("@").strip()
        if not s_clean or s_clean in ("me", "self", "saved messages", "избранное"):
            return True
        if self._self_user_id is not None and s_clean == str(self._self_user_id):
            return True
        if self.config_manager:
            owner_id = getattr(self.config_manager, "allowed_user_id", None)
            if owner_id is not None and str(owner_id).strip() and s_clean == str(owner_id).strip():
                return True
            raw_ids = getattr(self.config_manager, "allowed_user_ids", None)
            if isinstance(raw_ids, (set, list, tuple)):
                for uid in raw_ids:
                    if uid is not None and str(uid).strip() and s_clean == str(uid).strip():
                        return True
        return False

    async def _send_reaction_async(self, target_user: Any, message_id: int, emoji: str) -> bool:
        self._set_last_send_error(None)
        if not self.client or self.get_status() != "ACTIVE":
            self._set_last_send_error("OFFLINE", t("watcher.err_offline"))
            return False

        if not self.token_bucket.consume():
            logger.warning("UserbotWatcher: TokenBucket rate limit exceeded (cooldown active). Reaction dropped to protect personal account.")
            self._set_last_send_error("RATE_LIMIT", t("watcher.err_rate_limit"))
            return False

        recipient = None  # W5: Always initialize before try block
        try:
            recipient = await self._resolve_recipient(target_user)
            if recipient is None:
                self._set_last_send_error("INVALID_RECIPIENT", t("watcher.err_invalid_recipient", target=target_user))
                return False

            if self._is_self_target(recipient):
                logger.warning(f"UserbotWatcher: Blocked self-targeted reaction to {recipient} (input: {target_user}).")
                self._set_last_send_error("SELF_TARGET_BLOCKED", t("watcher.err_self_reaction"))
                return False

            logger.info(f"UserbotWatcher sending reaction '{emoji}' to msg_id={message_id} in {recipient} (input: {target_user})")
            try:
                await self.client.send_reaction(chat_id=recipient, message_id=message_id, emoji=emoji)
            except Exception as send_err:
                if "\ufe0f" in emoji:
                    clean_emoji = emoji.replace("\ufe0f", "")
                    logger.debug(f"UserbotWatcher: Retrying send_reaction with normalized emoji '{clean_emoji}' after {send_err}")
                    await self.client.send_reaction(chat_id=recipient, message_id=message_id, emoji=clean_emoji)
                else:
                    raise send_err
            if isinstance(target_user, str) and isinstance(recipient, int):
                self.resolve_limiter.record_resolved(str(target_user), recipient)
                try:
                    if hasattr(self.config_manager, "update_target_chat_id"):
                        self.config_manager.update_target_chat_id(str(target_user), recipient)
                except Exception as e:
                    logger.debug(f"Could not persist resolved chat_id for {target_user}: {e}")
            return True
        except FloodWait as e:
            wait_sec = getattr(e, "value", 5)
            logger.warning(f"FloodWait on send_reaction: {wait_sec}s (recipient={recipient})")
            if recipient is None or wait_sec > 10:
                self._set_last_send_error("FLOOD_WAIT", t("watcher.err_flood_wait", seconds=wait_sec))
                return False
            await asyncio.sleep(wait_sec)
            try:
                await self.client.send_reaction(chat_id=recipient, message_id=message_id, emoji=emoji)
                return True
            except Exception as ex:
                logger.error(f"Failed to send reaction after FloodWait: {ex}")
                self._set_last_send_error("NETWORK_ERROR", str(ex))
                return False
        except Exception as e:
            logger.error(f"Error sending reaction '{emoji}' to {recipient} (input: {target_user}): {e}")
            self._set_last_send_error("NETWORK_ERROR", str(e))
            return False

    def send_reaction_threadsafe(self, target_user: Any, message_id: int, emoji: str):
        self._self_heal_status_if_connected("send_reaction check")
        if not self._watcher_loop or self.get_status() != "ACTIVE":
            self._set_last_send_error("OFFLINE", t("watcher.err_inactive"))
            fut = concurrent.futures.Future()
            fut.set_result(False)
            return fut
        return asyncio.run_coroutine_threadsafe(
            self._send_reaction_async(target_user, message_id, emoji),
            self._watcher_loop
        )

    def _compute_typing_delay(self, text: str) -> float:
        """W8: Adaptive typing simulation delay based on message length and optional config."""
        max_delay = 1.5
        enabled = True
        if self.config_manager and hasattr(self.config_manager, "get"):
            try:
                cfg = self.config_manager.get("userbot", {})
                if isinstance(cfg, dict):
                    enabled = bool(cfg.get("typing_delay_enabled", True))
                    raw_max = cfg.get("typing_delay_max", 1.5)
                    if isinstance(raw_max, (int, float)) and raw_max >= 0:
                        max_delay = float(raw_max)
            except Exception:
                pass
        if not enabled:
            return 0.0
        clean_len = len((text or "").strip())
        if clean_len <= 15:
            return min(max_delay, 0.3)
        return round(min(max_delay, max(0.3, clean_len / 100.0)), 3)

    async def _send_user_message_async(self, target_user: Any, text: str, reply_to_message_id: Optional[int] = None) -> Optional[int]:
        self._set_last_send_error(None)
        if not self.client or self.get_status() != "ACTIVE":
            self._set_last_send_error("OFFLINE", t("watcher.err_offline"))
            return None

        if not self.token_bucket.consume():
            logger.warning("UserbotWatcher: TokenBucket rate limit exceeded (cooldown active). Message dropped to protect personal account.")
            self._set_last_send_error("RATE_LIMIT", t("watcher.err_rate_limit"))
            return None

        recipient = None  # W5: Always initialize before try block
        try:
            recipient = await self._resolve_recipient(target_user)
            if recipient is None:
                self._set_last_send_error("INVALID_RECIPIENT", t("watcher.err_invalid_recipient", target=target_user))
                return None

            if self._is_self_target(recipient):
                logger.warning(f"UserbotWatcher: Blocked self-targeted message to {recipient} (input: {target_user}).")
                self._set_last_send_error("SELF_TARGET_BLOCKED", t("watcher.err_self_message"))
                return None

            typing_delay = self._compute_typing_delay(text)
            if typing_delay > 0:
                try:
                    await self.client.send_chat_action(recipient, "typing")
                    await asyncio.sleep(typing_delay)
                except Exception:
                    pass

            logger.info(f"UserbotWatcher sending message to resolved recipient: {recipient} (input: {target_user})")
            with self._outgoing_lock:
                if isinstance(recipient, int):
                    self._bridge_sending_inflight[recipient] = self._bridge_sending_inflight.get(recipient, 0) + 1
                else:
                    self._bridge_sending_any += 1
            try:
                if reply_to_message_id is not None:
                    try:
                        msg = await self.client.send_message(recipient, text, reply_to_message_id=reply_to_message_id)
                    except Exception as send_err:
                        logger.warning(f"Failed to send with reply_to_message_id={reply_to_message_id}, falling back... error: {send_err}")
                        msg = await self.client.send_message(recipient, text)
                else:
                    msg = await self.client.send_message(recipient, text)
                if msg and getattr(msg, "chat", None) and getattr(msg, "id", None):
                    sent_cid = int(msg.chat.id)
                    sent_mid = int(msg.id)
                    with self._outgoing_lock:
                        self._bridge_sent_msg_ids.append((sent_cid, sent_mid))
                    self._record_outgoing_msg_id(sent_cid, sent_mid)
            finally:
                with self._outgoing_lock:
                    if isinstance(recipient, int):
                        self._bridge_sending_inflight[recipient] = max(0, self._bridge_sending_inflight.get(recipient, 1) - 1)
                        if self._bridge_sending_inflight[recipient] == 0:
                            self._bridge_sending_inflight.pop(recipient, None)
                    else:
                        self._bridge_sending_any = max(0, self._bridge_sending_any - 1)
                    
            if msg and msg.chat and isinstance(target_user, str):
                self.resolve_limiter.record_resolved(str(target_user), msg.chat.id)
                try:
                    if hasattr(self.config_manager, "update_target_chat_id"):
                        self.config_manager.update_target_chat_id(str(target_user), msg.chat.id)
                except Exception as e:
                    logger.debug(f"Could not persist resolved chat_id for {target_user}: {e}")
            return msg.id
        except FloodWait as e:
            wait_sec = getattr(e, "value", 5)
            logger.warning(f"FloodWait on send_message: {wait_sec}s (recipient={recipient})")
            if recipient is None or wait_sec > 10:
                self._set_last_send_error("FLOOD_WAIT", t("watcher.err_flood_wait", seconds=wait_sec))
                return None
            await asyncio.sleep(wait_sec)
            try:
                msg = await self.client.send_message(recipient, text, reply_to_message_id=reply_to_message_id)
                return msg.id
            except Exception as ex:
                logger.error(f"Failed to send message after FloodWait: {ex}")
                self._set_last_send_error("NETWORK_ERROR", str(ex))
                return None
        except Exception as e:
            logger.error(f"Error sending message to {recipient} (input: {target_user}): {e}")
            self._set_last_send_error("NETWORK_ERROR", str(e))
            return None

    def send_user_message_threadsafe(self, target_user: str, text: str, reply_to_message_id: Optional[int] = None):
        self._self_heal_status_if_connected("send_user_message check")
        if not self._watcher_loop or self.get_status() != "ACTIVE":
            self._set_last_send_error("OFFLINE", t("watcher.err_inactive"))
            fut = concurrent.futures.Future()
            fut.set_result(None)
            return fut
        return asyncio.run_coroutine_threadsafe(
            self._send_user_message_async(target_user, text, reply_to_message_id=reply_to_message_id),
            self._watcher_loop
        )

    @staticmethod
    def _normalize_match_str(val: Any) -> str:
        if not val:
            return ""
        return str(val).strip().lower().replace("ё", "е")

    async def _collect_dialogs(self, limit: int = 200) -> List[Dict[str, Any]]:
        if not self.client or not self.client.is_connected:
            return []
        dialogs = []
        try:
            async for dialog in self.client.get_dialogs(limit=limit):
                if not dialog or not dialog.chat:
                    continue
                chat = dialog.chat
                first_name = chat.first_name or ""
                last_name = chat.last_name or ""
                full_name = f"{first_name} {last_name}".strip()
                title = chat.title or ""
                username = (chat.username or "").lstrip("@")
                c_type = str(getattr(chat, "type", "user")).replace("ChatType.", "").lower()
                display_name = full_name or title or username or str(chat.id)
                dialogs.append({
                    "chat_id": chat.id,
                    "title": title,
                    "first_name": first_name,
                    "last_name": last_name,
                    "full_name": full_name or title or username,
                    "display_name": display_name,
                    "username": username,
                    "chat_type": c_type,
                })
        except FloodWait as fw:
            logger.warning(f"UserbotWatcher: FloodWait ({fw.value}s) during dialog collection.")
        except Exception as ex:
            logger.warning(f"UserbotWatcher: Error collecting dialogs: {ex}")
        return dialogs

    def _match_dialogs_from_snapshot(self, target_name: str, snapshot: List[Dict[str, Any]]) -> List[Dict[str, Any]]:
        if not target_name or not snapshot:
            return []
        t_norm = self._normalize_match_str(target_name).lstrip("@")
        if not t_norm:
            return []

        tier1 = []
        tier2 = []
        tier3 = []

        t_tokens = set(re.findall(r"\w+", t_norm))

        for d in snapshot:
            d_title_norm = self._normalize_match_str(d.get("title", ""))
            d_full_norm = self._normalize_match_str(d.get("full_name", ""))
            d_uname_norm = self._normalize_match_str(d.get("username", "")).lstrip("@")
            d_id_str = str(d.get("chat_id", ""))

            if t_norm in (d_title_norm, d_full_norm, d_uname_norm, d_id_str):
                tier1.append(d)
                continue

            d_tokens = set(re.findall(r"\w+", f"{d_full_norm} {d_title_norm}"))
            if t_tokens and t_tokens.issubset(d_tokens):
                tier2.append(d)
                continue

            if len(t_norm) >= 3:
                if (d_title_norm and t_norm in d_title_norm) or (d_full_norm and t_norm in d_full_norm):
                    tier3.append(d)

        if tier1:
            return tier1
        if tier2:
            return tier2
        return tier3

    async def auto_resolve_target(self, target_name: str, snapshot: Optional[List[Dict[str, Any]]] = None) -> List[Dict[str, Any]]:
        if snapshot is None:
            snapshot = await self._collect_dialogs(limit=200)
        return self._match_dialogs_from_snapshot(target_name, snapshot)

    def resolve_from_bridge(self, target_name: str, timeout: float = 10.0) -> List[Dict[str, Any]]:
        if not self._running or not self._watcher_loop or not self._watcher_loop.is_running():
            return []
        try:
            future = asyncio.run_coroutine_threadsafe(
                self.auto_resolve_target(target_name),
                self._watcher_loop
            )
            return future.result(timeout=timeout)
        except Exception as ex:
            logger.warning(f"UserbotWatcher: resolve_from_bridge timed out or failed: {ex}")
            return []

    async def scan_and_enrich_all_targets(self) -> None:
        if not hasattr(self.config_manager, "get_watched_targets"):
            return
        targets = self.config_manager.get_watched_targets()
        unresolved = [t for t in targets if int(t.get("chat_id", 0) or 0) == 0]
        if not unresolved:
            return

        logger.info(f"UserbotWatcher: Scanning dialogs for {len(unresolved)} unresolved targets...")
        snapshot = await self._collect_dialogs(limit=200)
        if not snapshot:
            return

        for t in unresolved:
            t_name = t.get("name") or t.get("id") or ""
            matches = self._match_dialogs_from_snapshot(t_name, snapshot)
            if len(matches) == 1:
                c = matches[0]
                self.config_manager.enrich_target_metadata(
                    target_id=t.get("id") or t_name,
                    chat_id=c["chat_id"],
                    username=c["username"],
                    full_name=c["full_name"],
                    chat_type=c["chat_type"]
                )
            elif len(matches) > 1:
                logger.info(f"UserbotWatcher: Ambiguous match for '{t_name}' ({len(matches)} candidates), skipping startup auto-bind.")