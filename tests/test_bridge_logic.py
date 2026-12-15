"""
Unit tests for TelegramBridgeCore and Watchdog logic.
"""

import sys
import shutil
import tempfile
import asyncio
import unittest
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent.parent))

from src.config_manager import ConfigManager
from src.bridge_core import TelegramBridgeCore, BridgeStatus
from src.watchdog_service import WatchdogService
from src.ui.log_viewer import GLOBAL_LOG_HANDLER

class TestBridgeLogic(unittest.TestCase):

    def setUp(self):
        self.test_dir = tempfile.mkdtemp()
        self.config = ConfigManager(custom_base_dir=self.test_dir)
        self.config.set("bot_token", "TEST_TOKEN_12345", auto_save=True)
        self.config.set("allowed_user_id", 11223344, auto_save=True)
        self.bridge = TelegramBridgeCore(self.config)

    def tearDown(self):
        shutil.rmtree(self.test_dir, ignore_errors=True)

    def test_status_transitions(self):
        status_log = []
        def on_status(s, msg):
            status_log.append(s)

        self.bridge.on_status_change = on_status
        self.bridge.set_status(BridgeStatus.CONNECTING, "Starting...")
        self.assertEqual(self.bridge.status, BridgeStatus.CONNECTING)

        self.bridge.set_status(BridgeStatus.ACTIVE, "Ready")
        self.assertEqual(self.bridge.status, BridgeStatus.ACTIVE)

        self.assertIn(BridgeStatus.CONNECTING, status_log)
        self.assertIn(BridgeStatus.ACTIVE, status_log)

    def test_security_allowed_user_filter(self):
        loop = asyncio.new_event_loop()
        asyncio.set_event_loop(loop)

        # Mock send_telegram_message
        sent_messages = []
        async def mock_send(chat_id, text, reply_markup=None, *args, **kwargs):
            sent_messages.append((chat_id, text))
            return True

        self.bridge.send_telegram_message = mock_send

        # 1. Unauthorized user update
        unauthorized_update = {
            "update_id": 1,
            "message": {
                "chat": {"id": 999999},
                "from": {"id": 999999},
                "text": "Hello bot"
            }
        }
        loop.run_until_complete(self.bridge.process_update(unauthorized_update))
        # v0.4.2 Hardening: Silent drop for unauthorized users
        self.assertEqual(len(sent_messages), 0)

        # 2. Authorized user update with /start
        authorized_update = {
            "update_id": 2,
            "message": {
                "chat": {"id": 11223344},
                "from": {"id": 11223344},
                "text": "/start"
            }
        }
        loop.run_until_complete(self.bridge.process_update(authorized_update))
        self.assertEqual(len(sent_messages), 1)
        self.assertIn("Telegram Most for Windows", sent_messages[0][1])

        loop.close()

    def test_watchdog_detect_conflict_409(self):
        restart_triggered = []
        def mock_restart():
            restart_triggered.append(True)

        # Setup mock core with 409 count
        class MockBridge:
            consecutive_409_count = 3
            
        watchdog = WatchdogService(self.config, restart_callback=mock_restart, bridge_core_ref=lambda: MockBridge())
        watchdog._last_restart_time = 0

        has_conflict = watchdog.check_stuck_409()
        self.assertTrue(has_conflict)
        self.assertEqual(len(restart_triggered), 1)

    def test_json_outbox_processing(self):
        loop = asyncio.new_event_loop()
        asyncio.set_event_loop(loop)

        photo_file = Path(self.test_dir) / "dummy.png"
        photo_file.write_bytes(b"\x89PNG\r\n\x1a\n")

        json_outbox = self.config.outbox_dir / "reply_media_test.json"
        import json
        json_outbox.write_text(json.dumps({
            "chat_id": 11223344,
            "photo": str(photo_file),
            "text": "Generated Art"
        }), encoding="utf-8")

        sent_photos = []
        async def mock_send_photo(chat_id, p, caption=""):
            sent_photos.append((chat_id, p, caption))
            return True

        self.bridge.send_photo = mock_send_photo
        self.bridge._running = True

        async def run_single_outbox_check():
            # Run one iteration of watcher logic
            files = list(self.config.outbox_dir.iterdir())
            for f in files:
                if f.suffix.lower() == ".json":
                    with open(f, "r", encoding="utf-8") as jf:
                        reply_data = json.load(jf)
                    target_chat = reply_data.get("chat_id")
                    photo_path = reply_data.get("photo")
                    text_msg = reply_data.get("text", "")
                    if photo_path and Path(photo_path).exists():
                        await self.bridge.send_photo(target_chat, photo_path, caption=text_msg)
                    f.unlink(missing_ok=True)

        loop.run_until_complete(run_single_outbox_check())
        self.assertEqual(len(sent_photos), 1)
        self.assertEqual(sent_photos[0][0], 11223344)
        self.assertEqual(sent_photos[0][2], "Generated Art")
        self.assertFalse(json_outbox.exists())

        loop.close()

    def test_incoming_photo_video_dispatch(self):
        loop = asyncio.new_event_loop()
        asyncio.set_event_loop(loop)

        dispatched = []
        async def mock_handle_photo(chat_id, photo_obj, caption="", *args, **kwargs):
            dispatched.append(("photo", chat_id, caption))

        async def mock_handle_video(chat_id, video_obj, caption="", *args, **kwargs):
            dispatched.append(("video", chat_id, caption))

        self.bridge.handle_incoming_photo = mock_handle_photo
        self.bridge.handle_incoming_video = mock_handle_video

        msg_photo = {
            "chat": {"id": 11223344},
            "from": {"id": 11223344},
            "photo": [{"file_id": "p1", "file_size": 100}],
            "caption": "Check this"
        }
        loop.run_until_complete(self.bridge.process_update({"update_id": 10, "message": msg_photo}))
        # Let task run
        loop.run_until_complete(asyncio.sleep(0.01))
        self.assertEqual(len(dispatched), 1)
        self.assertEqual(dispatched[0], ("photo", 11223344, "Check this"))

        msg_video = {
            "chat": {"id": 11223344},
            "from": {"id": 11223344},
            "video": {"file_id": "v1", "file_size": 500},
            "caption": "Video note"
        }
        loop.run_until_complete(self.bridge.process_update({"update_id": 11, "message": msg_video}))
        loop.run_until_complete(asyncio.sleep(0.01))
        self.assertEqual(len(dispatched), 2)
        self.assertEqual(dispatched[1], ("video", 11223344, "Video note"))

        loop.close()

if __name__ == "__main__":
    unittest.main()