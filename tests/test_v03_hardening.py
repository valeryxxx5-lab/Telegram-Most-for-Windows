import os
import time
import shutil
import asyncio
import tempfile
import unittest
from pathlib import Path
from unittest.mock import AsyncMock

from src.config_manager import ConfigManager
from src.bridge_core import TelegramBridgeCore, BridgeStatus

class TestV03Hardening(unittest.TestCase):
    """Test suite for Telegram Most v0.3 Hardening & Delivery Contract."""

    def setUp(self):
        self.test_dir = tempfile.mkdtemp()
        self.config = ConfigManager(custom_base_dir=self.test_dir)
        self.config.set("allowed_user_id", 12345, auto_save=False)
        self.config.set("bot_token", "DUMMY_TOKEN", auto_save=False)
        self.config.set("voice_enabled", False, auto_save=False)
        self.bridge = TelegramBridgeCore(self.config)

    def tearDown(self):
        shutil.rmtree(self.test_dir, ignore_errors=True)

    def test_outbox_contract_no_unlink_on_failure(self):
        """Test that outbox files are NOT unlinked when send fails."""
        loop = asyncio.new_event_loop()
        asyncio.set_event_loop(loop)

        test_file = self.config.outbox_dir / "test_msg.txt"
        test_file.write_text("Test message", encoding="utf-8")

        # Mock send_telegram_message to simulate failure (returns False)
        async def mock_fail_send(chat_id, text, **kwargs):
            return False

        self.bridge.send_telegram_message = mock_fail_send
        self.bridge._running = True

        async def run_controlled():
            task = asyncio.create_task(self.bridge.outbox_watcher_loop())
            # Give enough time for the loop to process the file
            await asyncio.sleep(0.5)
            self.bridge._running = False
            task.cancel()
            try:
                await task
            except asyncio.CancelledError:
                pass

        loop.run_until_complete(run_controlled())

        # Verify that file was NOT deleted because send failed!
        self.assertTrue(test_file.exists(), "P0-1 Failure: File was unlinked even though send returned False!")
        loop.close()

    def test_outbox_contract_unlink_on_success(self):
        """Test that outbox files ARE unlinked when send succeeds."""
        loop = asyncio.new_event_loop()
        asyncio.set_event_loop(loop)

        test_file = self.config.outbox_dir / "test_success.txt"
        test_file.write_text("Hello Success", encoding="utf-8")

        # Mock send_telegram_message to return True
        async def mock_success_send(chat_id, text, **kwargs):
            return True

        self.bridge.send_telegram_message = mock_success_send
        self.bridge._running = True

        async def run_controlled():
            task = asyncio.create_task(self.bridge.outbox_watcher_loop())
            await asyncio.sleep(0.5)
            self.bridge._running = False
            task.cancel()
            try:
                await task
            except asyncio.CancelledError:
                pass

        loop.run_until_complete(run_controlled())

        # Verify file is deleted upon success
        self.assertFalse(test_file.exists(), "File should be unlinked upon confirmed success!")
        loop.close()

    def test_fail_closed_authorization(self):
        """Test that allowed_user_id == 0 completely rejects requests (Fail-Closed)."""
        loop = asyncio.new_event_loop()
        asyncio.set_event_loop(loop)

        self.config.set("allowed_user_id", 0, auto_save=False)

        sent_messages = []
        async def mock_send(chat_id, text, **kwargs):
            sent_messages.append((chat_id, text))
            return True

        self.bridge.send_telegram_message = mock_send

        update = {
            "update_id": 100,
            "message": {
                "chat": {"id": 12345, "type": "private"},
                "from": {"id": 12345},
                "text": "Hello"
            }
        }
        loop.run_until_complete(self.bridge.process_update(update))
        # v0.4.2 Hardening: Silent drop for unauthorized users (Fail-Closed)
        self.assertEqual(len(sent_messages), 0)
        loop.close()

    def test_private_chat_enforcement(self):
        """Test that messages from group chats are ignored to prevent AI leak."""
        loop = asyncio.new_event_loop()
        asyncio.set_event_loop(loop)

        forwarded = []
        async def mock_forward(chat_id, text, conversation_id=None):
            forwarded.append((chat_id, text))
            return True

        self.bridge.forward_to_agent = mock_forward

        group_update = {
            "update_id": 101,
            "message": {
                "chat": {"id": -1001234567, "type": "supergroup"},
                "from": {"id": 12345},
                "text": "Group message"
            }
        }
        loop.run_until_complete(self.bridge.process_update(group_update))
        self.assertEqual(len(forwarded), 0, "Group message should be ignored!")
        loop.close()

if __name__ == "__main__":
    unittest.main()
