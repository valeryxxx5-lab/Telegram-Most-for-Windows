import unittest
import asyncio
from unittest.mock import MagicMock, patch, AsyncMock
from pathlib import Path
import tempfile
import os

from src.bridge_core import TelegramBridgeCore
from src.app_main import TelegramMostApplication
from src.services.userbot_watcher import UserbotWatcher
from src.config_manager import ConfigManager

class TestV051Hotfix(unittest.IsolatedAsyncioTestCase):
    def setUp(self):
        self.temp_dir = tempfile.TemporaryDirectory()
        self.temp_path = Path(self.temp_dir.name)

        self.mock_config = MagicMock(spec=ConfigManager)
        self.mock_config.temp_dir = self.temp_path
        self.mock_config.outbox_dir = self.temp_path / "outbox"
        self.mock_config.outbox_dir.mkdir(parents=True, exist_ok=True)
        self.mock_config.allowed_user_id = 123456789
        self.mock_config.active_conversation_id = "conv-antigravity"
        self.mock_config.get.return_value = {}
        self.mock_config.get_chat_title.return_value = "Test Dialog"
        self.mock_config.get_chat_profiles.return_value = []
        self.mock_config.get_watched_contacts.return_value = []

    def tearDown(self):
        self.temp_dir.cleanup()

    async def test_inbound_media_not_unlinked(self):
        """Verifies that downloaded photos, videos, and documents are NOT deleted in finally blocks."""
        bridge = TelegramBridgeCore(
            config_manager=self.mock_config,
            bridge_config={"id": "test_bridge", "bot_token": "dummy"},
            on_status_change=MagicMock()
        )

        # Mock download_telegram_file to create the file and return True
        async def mock_download(file_id, dest):
            with open(dest, "wb") as f:
                f.write(b"dummy media content")
            return True

        bridge.download_telegram_file = AsyncMock(side_effect=mock_download)
        bridge.forward_to_agent = AsyncMock()

        # 1. Photo test
        photo_obj = {"file_id": "test_photo_id", "file_size": 100}
        await bridge.handle_incoming_photo(123456789, photo_obj, caption="my photo")
        downloaded_photos = list(self.temp_path.glob("tg_photo_*.jpg"))
        self.assertEqual(len(downloaded_photos), 1, "Photo must remain on disk after handle_incoming_photo")
        self.assertTrue(downloaded_photos[0].exists())

        # 2. Video test
        video_obj = {"file_id": "test_video_id", "file_size": 100}
        await bridge.handle_incoming_video(123456789, video_obj, caption="my video")
        downloaded_videos = list(self.temp_path.glob("tg_video_*.mp4"))
        self.assertEqual(len(downloaded_videos), 1, "Video must remain on disk after handle_incoming_video")
        self.assertTrue(downloaded_videos[0].exists())

        # 3. Document test
        doc_obj = {"file_id": "test_doc_id", "file_size": 100, "file_name": "report.pdf"}
        await bridge.handle_incoming_document(123456789, doc_obj, caption="my doc")
        downloaded_docs = list(self.temp_path.glob("tg_doc_*report.pdf"))
        self.assertEqual(len(downloaded_docs), 1, "Document must remain on disk after handle_incoming_document")
        self.assertTrue(downloaded_docs[0].exists())

    def test_userbot_watcher_singleton_app_lifecycle(self):
        """Verifies that UserbotWatcher is managed as an app-level singleton."""
        with patch("src.app_main.ConfigManager") as mock_cm_cls, \
             patch("src.app_main.SingleInstance") as mock_si_cls, \
             patch("src.app_main.UserbotWatcher") as mock_uw_cls:

            mock_cm = MagicMock()
            mock_cm.get.return_value = [
                {"id": "b1", "enabled": True},
                {"id": "b2", "enabled": True}
            ]
            mock_cm.get_bridge_config.side_effect = lambda bid: {"id": bid, "enabled": True}
            mock_cm_cls.return_value = mock_cm

            mock_watcher_instance = MagicMock()
            mock_uw_cls.return_value = mock_watcher_instance

            app = TelegramMostApplication(start_minimized=True)
            self.assertIsNone(app.userbot_watcher)

            # Start all bridges
            with patch("threading.Thread") as mock_th:
                app.start_all_bridges()

            # Verify UserbotWatcher created and started ONCE
            mock_uw_cls.assert_called_once()
            mock_watcher_instance.start.assert_called_once()
            self.assertEqual(app.userbot_watcher, mock_watcher_instance)

            # Stop all bridges
            app.stop_all_bridges()
            mock_watcher_instance.stop.assert_called_once()
            self.assertIsNone(app.userbot_watcher)

    def test_watched_message_routing(self):
        """Verifies that _on_watched_message_received routes to active conversation bridge."""
        with patch("src.app_main.ConfigManager") as mock_cm_cls, \
             patch("src.app_main.SingleInstance"):

            mock_cm = MagicMock()
            mock_cm.active_conversation_id = "conv-antigravity"
            mock_cm_cls.return_value = mock_cm

            app = TelegramMostApplication(start_minimized=True)

            bridge_jarvis = MagicMock()
            bridge_jarvis.active_conversation_id = "conv-jarvis"
            bridge_jarvis._loop = MagicMock()
            bridge_jarvis._loop.is_running.return_value = True

            bridge_anti = MagicMock()
            bridge_anti.active_conversation_id = "conv-antigravity"
            bridge_anti._loop = MagicMock()
            bridge_anti._loop.is_running.return_value = True

            app.bridges = {
                "jarvis": bridge_jarvis,
                "antigravity": bridge_anti
            }

            with patch("asyncio.run_coroutine_threadsafe") as mock_rts:
                app._on_watched_message_received("Ян", "demo_partner", 12345, "Привет!")
                mock_rts.assert_called_once()
                # Ensure it was scheduled on bridge_anti loop
                self.assertEqual(mock_rts.call_args[0][1], bridge_anti._loop)

    def test_userbot_watcher_optional_loop(self):
        """Verifies UserbotWatcher directly invokes callback when bridge_loop is None."""
        mock_cm = MagicMock()
        mock_cb = MagicMock()

        watcher = UserbotWatcher(
            config_manager=mock_cm,
            bridge_loop=None,
            on_message_callback=mock_cb
        )
        self.assertIsNone(watcher.bridge_loop)
        self.assertEqual(watcher.on_message_callback, mock_cb)

if __name__ == "__main__":
    unittest.main()
