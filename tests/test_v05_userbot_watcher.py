import os
import sys
import unittest
import asyncio
from unittest.mock import patch, MagicMock, AsyncMock
from pathlib import Path
import time

sys.path.insert(0, os.path.abspath(os.path.join(os.path.dirname(__file__), '..')))

from src.config_manager import ConfigManager
from src.bridge_core import TelegramBridgeCore
from src.services.userbot_watcher import UserbotWatcher

class TestV05UserbotWatcher(unittest.TestCase):
    def setUp(self):
        # We need a real but temporary config path to test CRUD cleanly without affecting actual files
        self.custom_dir = Path("./tests/test_temp_config")
        self.custom_dir.mkdir(parents=True, exist_ok=True)
        self.config_manager = ConfigManager(custom_base_dir=str(self.custom_dir))

        self.mock_cm_bridge = MagicMock(spec=ConfigManager)
        self.mock_cm_bridge.get_watched_contacts.return_value = [
            {"id": "yan", "name": "DemoPartner", "username": "demo_partner", "is_active": True},
            {"id": "contact2", "name": "Contact2", "username": "c2", "is_active": False}
        ]
        self.mock_cm_bridge.allowed_user_id = 12345
        
        self.bridge_core = TelegramBridgeCore(
            config_manager=self.mock_cm_bridge,
            bridge_config={
                "id": "test_bridge",
                "name": "Test Bridge",
                "bot_token": "test_token",
                "conversation_id": "test_conv_id",
                "outbox_dir": str(self.custom_dir / "outbox")
            }
        )

    def tearDown(self):
        import shutil
        if self.custom_dir.exists():
            shutil.rmtree(self.custom_dir)

    def test_config_watcher_crud(self):
        # Starts with default demo contact
        contacts = self.config_manager.get_watched_contacts()
        self.assertEqual(len(contacts), 1)
        self.assertEqual(contacts[0]["username"], "demo_username")
        self.assertTrue(contacts[0]["is_active"])

        # Add
        self.assertTrue(self.config_manager.add_watched_contact("Test", "test_user"))
        contacts = self.config_manager.get_watched_contacts()
        self.assertEqual(len(contacts), 2)
        self.assertEqual(contacts[1]["username"], "test_user")
        self.assertTrue(contacts[1]["is_active"])

        # Check is_contact_watched
        self.assertTrue(self.config_manager.is_contact_watched("test_user"))
        self.assertFalse(self.config_manager.is_contact_watched("unknown"))

        # Toggle
        contact_id = contacts[1]["id"]
        self.assertTrue(self.config_manager.toggle_watched_contact(contact_id))
        self.assertFalse(self.config_manager.is_contact_watched("test_user"))

    def test_watch_menu_generation_and_limits(self):
        menu = self.bridge_core.get_watch_menu()
        buttons = menu.get("inline_keyboard", [])
        
        # 2 contacts + 1 action row ([➕ Добавить] [➖ Удалить]) + 1 refresh button
        self.assertEqual(len(buttons), 4)
        self.assertIn("✅ 👤 DemoPartner (@demo_partner)", buttons[0][0]["text"])
        self.assertEqual(buttons[0][0]["callback_data"], "w_tog:yan")
        self.assertTrue(len(buttons[0][0]["callback_data"].encode("utf-8")) <= 64)

        self.assertIn("⬜ 👤 Contact2 (@c2)", buttons[1][0]["text"])
        self.assertEqual(buttons[1][0]["callback_data"], "w_tog:contact2")
        self.assertTrue(len(buttons[1][0]["callback_data"].encode("utf-8")) <= 64)

        self.assertEqual(buttons[2][0]["callback_data"], "w_add")
        self.assertEqual(buttons[3][0]["callback_data"], "w_ref")

    def test_handle_callback_w_tog(self):
        async def _run():
            self.bridge_core.edit_message_reply_markup = AsyncMock()
            self.bridge_core.answer_callback_query = AsyncMock()
            self.mock_cm_bridge.toggle_watched_contact.return_value = True

            cb = {
                "id": "cb1",
                "data": "w_tog:yan",
                "message": {"chat": {"id": 1}, "message_id": 2}
            }

            await self.bridge_core.handle_callback_query(cb)
            
            self.mock_cm_bridge.toggle_watched_contact.assert_called_once_with("yan")
            self.bridge_core.edit_message_reply_markup.assert_called_once()
            self.bridge_core.answer_callback_query.assert_called_once_with("cb1", "Статус изменен")

        asyncio.run(_run())

    def test_handle_callback_w_send_and_can(self):
        async def _run():
            self.bridge_core.answer_callback_query = AsyncMock()
            self.bridge_core.send_telegram_message = AsyncMock()

            # Mock Watcher
            import concurrent.futures
            mock_watcher = MagicMock()
            fut = concurrent.futures.Future()
            fut.set_result(True)
            mock_watcher.send_user_message_threadsafe.return_value = fut
            self.bridge_core.userbot_watcher = mock_watcher

            draft_id = "test_draft_id"
            self.bridge_core._pending_drafts[draft_id] = {
                "target_user": "demo_partner",
                "text": "Hello there",
                "created_at": time.time()
            }

            # Test CANCEL
            cb_can = {
                "id": "cb2",
                "data": f"w_can:{draft_id}",
                "message": {"chat": {"id": 1}, "message_id": 2}
            }

            await self.bridge_core.handle_callback_query(cb_can)
            
            self.assertNotIn(draft_id, self.bridge_core._pending_drafts)
            self.bridge_core.answer_callback_query.assert_called_with("cb2", "Отменено")
            self.bridge_core.send_telegram_message.assert_called_with(1, "❌ Отправка отменена")

            # Reset and Test SEND
            self.bridge_core._pending_drafts[draft_id] = {
                "target_user": "demo_partner",
                "text": "Hello there",
                "created_at": time.time()
            }
            self.bridge_core.answer_callback_query.reset_mock()
            self.bridge_core.send_telegram_message.reset_mock()

            cb_send = {
                "id": "cb3",
                "data": f"w_send:{draft_id}",
                "message": {"chat": {"id": 1}, "message_id": 2}
            }
            await self.bridge_core.handle_callback_query(cb_send)

            self.assertNotIn(draft_id, self.bridge_core._pending_drafts)
            mock_watcher.send_user_message_threadsafe.assert_called_once_with("demo_partner", "Hello there")
            self.bridge_core.answer_callback_query.assert_called_with("cb3", "⏳ Отправляю сообщение...")
            self.bridge_core.send_telegram_message.assert_called_with(1, "✅ Сообщение отправлено demo_partner!")
            
        asyncio.run(_run())

    def test_userbot_watcher_filter(self):
        # We can simulate the is_contact_watched logic inside the handler context
        # Since pyrogram client is hard to mock fully, we test the logic via config manager
        cm = ConfigManager(custom_base_dir=str(self.custom_dir))
        cm.add_watched_contact("Target", "target_user")

        self.assertTrue(cm.is_contact_watched("target_user"))
        self.assertFalse(cm.is_contact_watched("ignore_me"))

if __name__ == "__main__":
    unittest.main()