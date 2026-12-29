import os
import sys
import unittest
import asyncio
from unittest.mock import patch, MagicMock, AsyncMock
from pathlib import Path
import shutil

sys.path.insert(0, os.path.abspath(os.path.join(os.path.dirname(__file__), "..")))

from src.services.userbot_watcher import UserbotWatcher
from src.config_manager import ConfigManager


class TestUserbotMediaCapture(unittest.IsolatedAsyncioTestCase):
    def setUp(self):
        self.test_dir = Path("./tests/test_temp_media_capture")
        self.test_dir.mkdir(parents=True, exist_ok=True)
        self.temp_media_dir = self.test_dir / "temp"
        self.temp_media_dir.mkdir(parents=True, exist_ok=True)

        self.mock_config = MagicMock(spec=ConfigManager)
        self.mock_config.temp_dir = self.temp_media_dir
        self.mock_config.base_dir = self.test_dir

        def fake_get(key, default=None):
            if key == "watcher":
                return {"enabled": True, "api_id": 12345, "api_hash": "dummy_hash"}
            if key == "bridges":
                return [{"id": "jarvis"}]
            return default

        self.mock_config.get.side_effect = fake_get

    def tearDown(self):
        shutil.rmtree(self.test_dir, ignore_errors=True)

    async def _get_watcher_and_handler(self, callback):
        watcher = UserbotWatcher(self.mock_config, bridge_loop=asyncio.get_running_loop(), on_message_callback=callback)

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
            mock_client.on_message = fake_on_message
            mock_client.on_raw_update = MagicMock(return_value=lambda fn: fn)
            mock_client.on_disconnect = MagicMock(return_value=lambda fn: fn)
            mock_client.start = AsyncMock(side_effect=RuntimeError("stop_after_init"))
            mock_client_cls.return_value = mock_client

            try:
                await watcher._init_and_run()
            except RuntimeError:
                pass

        return watcher, registered_handler

    async def test_captionless_photo_download_and_dispatch(self):
        """Scenario 1: Watched photo without caption is downloaded and dispatched with media_path."""
        self.mock_config.is_message_watched.return_value = (True, {"id": "t1"})

        dispatched = []

        def callback(name, username, user_id, text, chat_title, chat_id, target, media_path=None):
            dispatched.append({
                "name": name,
                "text": text,
                "media_path": media_path,
                "chat_id": chat_id,
            })

        watcher, handler = await self._get_watcher_and_handler(callback)
        self.assertIsNotNone(handler, "Handler should have been registered")

        mock_msg = MagicMock()
        mock_msg.chat.id = 12345
        mock_msg.chat.title = "Logistics Group"
        mock_msg.from_user.id = 67890
        mock_msg.from_user.first_name = "Alex"
        mock_msg.from_user.last_name = None
        mock_msg.from_user.username = "alex_user"
        mock_msg.text = None
        mock_msg.caption = None
        mock_msg.id = 101

        photo_mock = MagicMock()
        photo_mock.file_size = 1024 * 50  # 50 KB
        mock_msg.photo = photo_mock
        mock_msg.document = None

        fake_downloaded_path = str(self.temp_media_dir / "watched_photo_101.jpg")
        mock_msg.download = AsyncMock(return_value=fake_downloaded_path)

        await handler(watcher.client, mock_msg)

        mock_msg.download.assert_awaited_once()
        self.assertEqual(len(dispatched), 1)
        self.assertEqual(dispatched[0]["media_path"], fake_downloaded_path)
        self.assertEqual(dispatched[0]["text"], "")

    async def test_unwatched_photo_not_downloaded(self):
        """Scenario 2: Photos from unwatched chats are strictly NOT downloaded (DoS protection)."""
        self.mock_config.is_message_watched.return_value = (False, None)

        callback = MagicMock()
        watcher, handler = await self._get_watcher_and_handler(callback)
        self.assertIsNotNone(handler, "Handler should have been registered")

        mock_msg = MagicMock()
        mock_msg.chat.id = 99999
        mock_msg.chat.title = "Public Meme Channel"
        mock_msg.from_user = None
        mock_msg.text = None
        mock_msg.caption = None
        mock_msg.id = 202

        photo_mock = MagicMock()
        photo_mock.file_size = 1024 * 500
        mock_msg.photo = photo_mock
        mock_msg.document = None
        mock_msg.download = AsyncMock()

        await handler(watcher.client, mock_msg)

        mock_msg.download.assert_not_awaited()
        callback.assert_not_called()

    async def test_oversized_media_and_dangerous_extension_sanitization(self):
        """Scenario 3: Media >20MB is rejected; dangerous doc filename extension is sanitized to .png."""
        self.mock_config.is_message_watched.return_value = (True, {"id": "t2"})

        dispatched = []

        def callback(name, username, user_id, text, chat_title, chat_id, target, media_path=None):
            dispatched.append({"text": text, "media_path": media_path})

        watcher, handler = await self._get_watcher_and_handler(callback)
        self.assertIsNotNone(handler, "Handler should have been registered")

        # Case A: Oversized photo > 20 MB with text caption
        mock_large = MagicMock()
        mock_large.chat.id = 12345
        mock_large.chat.title = "Chat"
        mock_large.from_user = None
        mock_large.text = None
        mock_large.caption = "Huge file attached"
        mock_large.id = 301
        mock_large.photo = MagicMock(file_size=25 * 1024 * 1024)
        mock_large.document = None
        mock_large.download = AsyncMock()

        await handler(watcher.client, mock_large)
        mock_large.download.assert_not_awaited()
        self.assertEqual(len(dispatched), 1)
        self.assertIsNone(dispatched[0]["media_path"])
        self.assertEqual(dispatched[0]["text"], "Huge file attached")

        # Case B: Image document with malicious name exploit.exe
        dispatched.clear()
        mock_exploit = MagicMock()
        mock_exploit.chat.id = 12345
        mock_exploit.chat.title = "Chat"
        mock_exploit.from_user = None
        mock_exploit.text = "Look at this image"
        mock_exploit.caption = None
        mock_exploit.id = 302
        mock_exploit.photo = None
        mock_doc = MagicMock()
        mock_doc.file_size = 50 * 1024
        mock_doc.mime_type = "image/png"
        mock_doc.file_name = "invoice.exe"
        mock_exploit.document = mock_doc

        captured_filename = []

        async def fake_download(file_name=None):
            captured_filename.append(file_name)
            return file_name

        mock_exploit.download = AsyncMock(side_effect=fake_download)

        await handler(watcher.client, mock_exploit)
        mock_exploit.download.assert_awaited_once()
        self.assertTrue(captured_filename[0].endswith(".png"), f"Expected safe .png, got {captured_filename[0]}")
        self.assertFalse(captured_filename[0].endswith(".exe"))

    async def test_network_disconnect_during_download_handled_gracefully(self):
        """Scenario 4: OSError during download is caught; watcher does not crash, text is delivered."""
        self.mock_config.is_message_watched.return_value = (True, {"id": "t3"})

        dispatched = []

        def callback(name, username, user_id, text, chat_title, chat_id, target, media_path=None):
            dispatched.append({"text": text, "media_path": media_path})

        watcher, handler = await self._get_watcher_and_handler(callback)
        self.assertIsNotNone(handler, "Handler should have been registered")

        mock_msg = MagicMock()
        mock_msg.chat.id = 12345
        mock_msg.chat.title = "Group"
        mock_msg.from_user = None
        mock_msg.text = "Important urgent note"
        mock_msg.caption = None
        mock_msg.id = 401
        mock_msg.photo = MagicMock(file_size=100 * 1024)
        mock_msg.document = None
        mock_msg.download = AsyncMock(side_effect=OSError("Connection reset by peer"))

        await handler(watcher.client, mock_msg)

        self.assertEqual(len(dispatched), 1)
        self.assertIsNone(dispatched[0]["media_path"])
        self.assertEqual(dispatched[0]["text"], "Important urgent note")


if __name__ == "__main__":
    unittest.main()
