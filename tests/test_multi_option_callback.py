import os
import sys
import unittest
import asyncio
import json
import time
from unittest.mock import patch, MagicMock, AsyncMock
from pathlib import Path
import shutil

sys.path.insert(0, os.path.abspath(os.path.join(os.path.dirname(__file__), "..")))

from src.bridge_core import TelegramBridgeCore
from src.config_manager import ConfigManager


class TestMultiOptionCallback(unittest.IsolatedAsyncioTestCase):
    def setUp(self):
        self.test_dir = Path("./tests/test_temp_multi_opt")
        self.test_dir.mkdir(parents=True, exist_ok=True)
        self.outbox_dir = self.test_dir / "outbox"
        self.outbox_dir.mkdir(parents=True, exist_ok=True)

        self.mock_config = MagicMock(spec=ConfigManager)
        self.mock_config.allowed_user_id = 123456789
        self.mock_config.bot_token = "123456:TEST_TOKEN"
        self.mock_config.temp_dir = self.test_dir / "temp"

        self.bridge = TelegramBridgeCore(
            config_manager=self.mock_config,
            bridge_config={
                "id": "test_bridge",
                "name": "Test Bridge",
                "bot_token": "123456:TEST_TOKEN",
                "conversation_id": "test_conv",
                "outbox_dir": str(self.outbox_dir)
            }
        )
        self.bridge.outbox_dir = self.outbox_dir
        self.bridge.send_telegram_message = AsyncMock(return_value=True)
        self.bridge.answer_callback_query = AsyncMock(return_value=True)
        self.bridge.edit_message_reply_markup = AsyncMock(return_value=True)

    def tearDown(self):
        shutil.rmtree(self.test_dir, ignore_errors=True)

    async def test_options_outbox_rendering_and_instant_dispatch(self):
        """Scenario 1: JSON with options is rendered as buttons (callback_data <= 64 bytes) and dispatched via w_opt."""
        reply_file = self.outbox_dir / "reply_test_opt.json"
        reply_payload = {
            "target": "userbot",
            "bot": "test_bridge",
            "recipient_chat_id": 987654,
            "recipient_name": "Demo Partner",
            "options": [
                "Да, мы готовы загрузить машину завтра в 9:00",
                "Уточните, пожалуйста, точный адрес склада",
                "К сожалению, на эту дату все машины заняты"
            ]
        }
        reply_file.write_text(json.dumps(reply_payload), encoding="utf-8")

        import concurrent.futures
        mock_watcher = MagicMock()
        fut = concurrent.futures.Future()
        fut.set_result(True)
        mock_watcher.send_user_message_threadsafe.return_value = fut
        self.bridge.userbot_watcher = mock_watcher

        # Run one iteration of outbox processing
        async def stop_after_one(duration):
            self.bridge._running = False

        self.bridge._running = True
        with patch("asyncio.sleep", side_effect=stop_after_one):
            await self.bridge.outbox_watcher_loop()

        # Check that proposal message was sent with inline keyboard
        self.bridge.send_telegram_message.assert_awaited()
        sent_call = self.bridge.send_telegram_message.call_args
        sent_text = sent_call[0][1]
        reply_markup = sent_call[1].get("reply_markup") or {}

        self.assertIn("📝 **Варианты ответа для Demo Partner**:", sent_text)
        self.assertIn("1️⃣ **Вариант 1:**", sent_text)

        kb = reply_markup.get("inline_keyboard", [])
        self.assertEqual(len(kb), 4)  # 3 options + Cancel

        # Validate callback_data length <= 64 bytes (Telegram restriction)
        draft_id = None
        for row in kb[:3]:
            btn = row[0]
            cb_data = btn["callback_data"]
            self.assertLessEqual(len(cb_data.encode("utf-8")), 64)
            self.assertTrue(cb_data.startswith("w_opt:"))
            draft_id = cb_data.split(":")[1]

        self.assertIsNotNone(draft_id)
        self.assertIn(draft_id, self.bridge._pending_drafts)

        # Simulate user tapping Option 2 (index 1)
        cb_query = {
            "id": "cb_123",
            "data": f"w_opt:{draft_id}:1",
            "message": {"chat": {"id": 123456789}, "message_id": 42},
            "from": {"id": 123456789}
        }
        await self.bridge.handle_callback_query(cb_query)

        # Check instant dispatch
        mock_watcher.send_user_message_threadsafe.assert_called_once_with(
            987654, "Уточните, пожалуйста, точный адрес склада"
        )
        self.bridge.answer_callback_query.assert_awaited_with("cb_123", "⏳ Отправляю вариант 2...")
        self.bridge.edit_message_reply_markup.assert_awaited_with(123456789, 42, None)
        self.assertNotIn(draft_id, self.bridge._pending_drafts)

    async def test_draft_preserved_when_watcher_temporarily_inactive(self):
        """Scenario 2: Draft is preserved in _pending_drafts if watcher is None, and succeeds upon reconnection."""
        draft_id = "d_test_preserved"
        async with self.bridge._drafts_lock:
            self.bridge._pending_drafts[draft_id] = {
                "target_user": "Partner",
                "chat_id": 555111,
                "text": "Fallback text",
                "options": ["First", "Second"],
                "created_at": time.time()
            }

        # Watcher is temporarily None (e.g. reconnecting)
        self.bridge.userbot_watcher = None

        cb_query = {
            "id": "cb_reconn",
            "data": f"w_opt:{draft_id}:0",
            "message": {"chat": {"id": 123456789}, "message_id": 99},
            "from": {"id": 123456789}
        }
        await self.bridge.handle_callback_query(cb_query)

        # Ensure error answer and that draft was NOT deleted
        self.bridge.answer_callback_query.assert_awaited_with("cb_reconn", "Ошибка: Watcher не активен")
        self.assertIn(draft_id, self.bridge._pending_drafts)

        # Now watcher reconnects
        import concurrent.futures
        mock_watcher = MagicMock()
        fut = concurrent.futures.Future()
        fut.set_result(True)
        mock_watcher.send_user_message_threadsafe.return_value = fut
        self.bridge.userbot_watcher = mock_watcher

        # User clicks again
        await self.bridge.handle_callback_query(cb_query)
        mock_watcher.send_user_message_threadsafe.assert_called_once_with(555111, "First")
        self.assertNotIn(draft_id, self.bridge._pending_drafts)


if __name__ == "__main__":
    unittest.main()
