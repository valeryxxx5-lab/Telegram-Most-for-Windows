"""Tests for v1.6.7 media download timeout, retry, stale temp cleanup, and status self-healing."""

import asyncio
import os
import shutil
import sys
import tempfile
import time
import unittest
from pathlib import Path
from unittest.mock import AsyncMock, MagicMock, patch

sys.path.insert(0, os.path.abspath(os.path.join(os.path.dirname(__file__), "..")))

from src.config_manager import ConfigManager
from src.services.updater import __version__
from src.services.userbot_watcher import UserbotWatcher


class TestV167MediaRetryAndResilience(unittest.IsolatedAsyncioTestCase):
    def setUp(self):
        self.test_dir = Path(tempfile.mkdtemp(prefix="tm_v167_"))
        self.temp_media_dir = self.test_dir / "temp"
        self.temp_media_dir.mkdir(parents=True, exist_ok=True)

        self.mock_config = MagicMock(spec=ConfigManager)
        self.mock_config.temp_dir = self.temp_media_dir
        self.mock_config.base_dir = self.test_dir
        self.watcher_cfg = {
            "enabled": True,
            "api_id": 12345,
            "api_hash": "dummy_hash",
            "media_download_timeout_sec": 0.15,
            "media_download_retries": 1,
            "media_download_retry_delay_sec": 0.01,
        }

        def fake_get(key, default=None):
            if key == "watcher":
                return dict(self.watcher_cfg)
            if key == "bridges":
                return [{"id": "jarvis"}]
            return default

        self.mock_config.get.side_effect = fake_get

    def tearDown(self):
        shutil.rmtree(self.test_dir, ignore_errors=True)

    def _make_watcher(self, callback=None):
        w = UserbotWatcher(
            self.mock_config,
            bridge_loop=asyncio.get_running_loop(),
            on_message_callback=callback,
        )
        w.client = MagicMock()
        w.client.is_connected = True
        return w

    def _make_photo_message(self, chat_id=123456789, msg_id=101, text=""):
        msg = MagicMock()
        msg.chat.id = chat_id
        msg.chat.title = "Chat"
        msg.from_user = None
        msg.id = msg_id
        msg.text = text
        msg.caption = None
        msg.photo = MagicMock(file_size=4096)
        msg.document = None
        return msg

    async def test_version_bumped_to_167(self):
        ver_tuple = tuple(int(x) for x in __version__.split(".")[:3])
        self.assertGreaterEqual(ver_tuple, (1, 6, 7))

    async def test_timeout_cleans_temp_and_retries_successfully(self):
        watcher = self._make_watcher()
        dest = str(self.temp_media_dir / "watched_photo_1.jpg")
        temp_file = Path(f"{dest}.temp")
        calls = {"count": 0}

        async def flaky_download(file_name=None):
            calls["count"] += 1
            if calls["count"] == 1:
                temp_file.write_bytes(b"")
                await asyncio.sleep(1.0)
                return file_name
            Path(file_name).write_bytes(b"valid-image-bytes")
            return file_name

        orig_msg = self._make_photo_message(msg_id=11)
        orig_msg.download = AsyncMock(side_effect=flaky_download)

        refreshed_msg = self._make_photo_message(msg_id=11)
        refreshed_msg.download = AsyncMock(side_effect=flaky_download)
        watcher.client.get_messages = AsyncMock(return_value=refreshed_msg)

        result = await watcher._download_watched_media(
            orig_msg, dest, timeout_sec=0.1, max_attempts=2, retry_delay_sec=0.01
        )
        self.assertEqual(result, dest)
        self.assertEqual(calls["count"], 2)
        self.assertFalse(temp_file.exists(), "Stale .temp file must be removed after timeout")
        watcher.client.get_messages.assert_awaited_once_with(123456789, 11)

    async def test_empty_file_and_none_result_trigger_retry_then_succeed(self):
        watcher = self._make_watcher()
        dest = str(self.temp_media_dir / "watched_photo_2.jpg")
        attempts = {"n": 0}

        async def sometimes_empty(file_name=None):
            attempts["n"] += 1
            if attempts["n"] == 1:
                Path(file_name).write_bytes(b"")
                return file_name
            if attempts["n"] == 2:
                return None
            Path(file_name).write_bytes(b"ok")
            return file_name

        msg = self._make_photo_message(msg_id=22)
        msg.download = AsyncMock(side_effect=sometimes_empty)
        watcher.client.get_messages = AsyncMock(side_effect=RuntimeError("refresh failed"))

        result = await watcher._download_watched_media(
            msg, dest, timeout_sec=0.5, max_attempts=3, retry_delay_sec=0.01
        )
        self.assertEqual(result, dest)
        self.assertEqual(attempts["n"], 3)
        self.assertEqual(Path(dest).read_bytes(), b"ok")

    async def test_timeout_on_all_attempts_still_delivers_caption(self):
        self.mock_config.is_message_watched.return_value = (True, {"id": "t1"})
        dispatched = []

        def callback(name, username, user_id, text, chat_title, chat_id, target, media_path=None):
            dispatched.append({"text": text, "media_path": media_path})

        watcher = UserbotWatcher(
            self.mock_config,
            bridge_loop=asyncio.get_running_loop(),
            on_message_callback=callback,
        )
        registered_handler = None

        def fake_on_message(flt=None, group=0):
            def decorator(fn):
                nonlocal registered_handler
                if group == 0:
                    registered_handler = fn
                return fn
            return decorator

        with patch("src.services.userbot_watcher.Client") as mock_client_cls, \
             patch("src.utils.dpapi_helper.unprotect_secret", return_value="dummy_hash"):
            mock_client = MagicMock()
            mock_client.is_connected = True
            mock_client.get_messages = AsyncMock(side_effect=RuntimeError("no refresh"))
            mock_client.on_message = fake_on_message
            mock_client.on_raw_update = MagicMock(return_value=lambda fn: fn)
            mock_client.on_disconnect = MagicMock(return_value=lambda fn: fn)
            mock_client.start = AsyncMock(side_effect=RuntimeError("stop_after_init"))
            mock_client_cls.return_value = mock_client
            try:
                await watcher._init_and_run()
            except RuntimeError:
                pass

        self.assertIsNotNone(registered_handler)
        msg = self._make_photo_message(msg_id=33, text="9/10")

        async def hang(file_name=None):
            Path(f"{file_name}.temp").write_bytes(b"")
            await asyncio.sleep(2.0)

        msg.download = AsyncMock(side_effect=hang)
        await registered_handler(watcher.client, msg)

        self.assertEqual(len(dispatched), 1)
        self.assertIsNone(dispatched[0]["media_path"])
        self.assertEqual(dispatched[0]["text"], "9/10")
        self.assertEqual(list(self.temp_media_dir.glob("*.temp")), [])

    async def test_self_heal_status_only_from_disconnected(self):
        watcher = self._make_watcher()
        watcher._running = True
        watcher._disconnect_event = asyncio.Event()
        watcher._disconnect_event.set()
        watcher.set_status("DISCONNECTED")

        self.assertTrue(watcher._self_heal_status_if_connected("test"))
        self.assertEqual(watcher.get_status(), "ACTIVE")
        self.assertTrue(watcher._is_mtproto_online)
        self.assertFalse(watcher._disconnect_event.is_set())

        for protected in ("DISABLED", "STOPPED", "FLOOD_WAIT", "ERROR", "STARTING"):
            watcher.set_status(protected)
            self.assertFalse(watcher._self_heal_status_if_connected("test"))
            self.assertEqual(watcher.get_status(), protected)

        watcher.set_status("DISCONNECTED")
        watcher.client.is_connected = False
        self.assertFalse(watcher._self_heal_status_if_connected("test"))
        self.assertEqual(watcher.get_status(), "DISCONNECTED")

    async def test_cleanup_stale_media_temps_and_nonblocking_startup_sync(self):
        stale = self.temp_media_dir / "watched_photo_old.jpg.temp"
        fresh = self.temp_media_dir / "watched_photo_new.jpg.temp"
        other = self.temp_media_dir / "tg_photo_keep.jpg"
        stale.write_bytes(b"")
        fresh.write_bytes(b"")
        other.write_bytes(b"keep")
        old_ts = time.time() - 3600
        os.utime(stale, (old_ts, old_ts))

        watcher = self._make_watcher()
        removed = watcher._cleanup_stale_media_temps(max_age_sec=600.0)
        self.assertEqual(removed, 1)
        self.assertFalse(stale.exists())
        self.assertTrue(fresh.exists())
        self.assertTrue(other.exists())

        # Verify startup _sync_difference runs asynchronously without blocking disconnect/reconnect
        sync_started = asyncio.Event()
        sync_cancelled = asyncio.Event()

        async def blocking_sync(handler):
            sync_started.set()
            try:
                await asyncio.sleep(30.0)
            except asyncio.CancelledError:
                sync_cancelled.set()
                raise

        disconnect_ref = {}

        def fake_on_disconnect():
            def decorator(fn):
                disconnect_ref["fn"] = fn
                return fn
            return decorator

        with patch("src.services.userbot_watcher.Client") as mock_client_cls, \
             patch("src.utils.dpapi_helper.unprotect_secret", return_value="dummy_hash"):
            mock_client = MagicMock()
            mock_client.is_connected = True
            mock_client.is_initialized = True
            mock_client.on_message = MagicMock(return_value=lambda fn: fn)
            mock_client.on_raw_update = MagicMock(return_value=lambda fn: fn)
            mock_client.on_disconnect = fake_on_disconnect
            mock_client.start = AsyncMock()
            mock_client.stop = AsyncMock()
            mock_client.get_me = AsyncMock(return_value=MagicMock(id=42))
            mock_client_cls.return_value = mock_client

            w2 = UserbotWatcher(self.mock_config, bridge_loop=asyncio.get_running_loop())
            w2._running = True
            w2._sync_difference = blocking_sync
            w2._catch_up_missed_messages = AsyncMock()
            w2.scan_and_enrich_all_targets = AsyncMock()

            run_task = asyncio.create_task(w2._init_and_run())
            await asyncio.wait_for(sync_started.wait(), timeout=2.0)
            self.assertEqual(w2.get_status(), "ACTIVE")

            # Disconnect signal must immediately break wait and cancel blocking startup sync
            w2._running = False
            await disconnect_ref["fn"](mock_client)
            await asyncio.wait_for(sync_cancelled.wait(), timeout=2.0)
            await asyncio.wait_for(run_task, timeout=3.0)


if __name__ == "__main__":
    unittest.main()
