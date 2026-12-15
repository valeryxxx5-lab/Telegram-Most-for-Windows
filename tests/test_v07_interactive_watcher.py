import unittest
import asyncio
import time
from unittest.mock import MagicMock, patch, AsyncMock
from pathlib import Path
import tempfile
import os

from src.bridge_core import TelegramBridgeCore
from src.config_manager import ConfigManager

class TestV07InteractiveWatcher(unittest.TestCase):
    def setUp(self):
        self.temp_dir = tempfile.TemporaryDirectory()
        self.config_dir = Path(self.temp_dir.name) / "config"
        self.config_dir.mkdir(parents=True, exist_ok=True)
        self.settings_file = self.config_dir / "settings.json"

        # Initialize test config manager with custom temp base dir
        self.config_mgr = ConfigManager(custom_base_dir=self.temp_dir.name)
        self.config_mgr._config = {
            "allowed_user_id": 123456,
            "watcher": {
                "enabled": True,
                "targets": [
                    {
                        "id": "target_1",
                        "name": "Ян",
                        "username": "demo_partner",
                        "chat_id": 0,
                        "chat_type": "user",
                        "keywords": [],
                        "is_active": True
                    }
                ]
            }
        }
        self.config_mgr.save()

        # Initialize mock bridge core
        self.bridge = TelegramBridgeCore(
            config_manager=self.config_mgr,
            bridge_config={"id": "test_bridge", "name": "Test Bridge"}
        )
        self.bridge.send_telegram_message = AsyncMock(return_value=True)
        self.bridge.edit_message_reply_markup = AsyncMock(return_value=True)
        self.bridge.answer_callback_query = AsyncMock(return_value=True)

    def tearDown(self):
        self.temp_dir.cleanup()

    def test_remove_watched_target_crud(self):
        # 1. Verify initial target
        targets = self.config_mgr.get_watched_targets()
        self.assertEqual(len(targets), 1)
        self.assertEqual(targets[0]["id"], "target_1")

        # 2. Add another target
        self.config_mgr.add_watched_target("MPKO", "mpko_chat", chat_type="group", keywords=["погрузка"])
        targets = self.config_mgr.get_watched_targets()
        self.assertEqual(len(targets), 2)

        # 3. Remove by ID
        res = self.config_mgr.remove_watched_target("target_1")
        self.assertTrue(res)
        targets = self.config_mgr.get_watched_targets()
        self.assertEqual(len(targets), 1)
        self.assertEqual(targets[0]["name"], "MPKO")

        # 4. Remove by username
        res2 = self.config_mgr.remove_watched_target("@mpko_chat")
        self.assertTrue(res2)
        targets = self.config_mgr.get_watched_targets()
        self.assertEqual(len(targets), 0)

        # 5. Remove nonexistent target returns False
        res3 = self.config_mgr.remove_watched_target("nonexistent")
        self.assertFalse(res3)

    def test_get_watch_menu_modes_and_64_byte_limit(self):
        # Add target with long name
        self.config_mgr.add_watched_target("Очень длинное название целевого чата для проверки лимита", "very_long_username")
        
        # Main mode
        main_menu = self.bridge.get_watch_menu(view_mode="main")
        buttons = main_menu.get("inline_keyboard", [])
        self.assertGreater(len(buttons), 2)
        
        # Verify ➕, ➖ and 🔄 present
        button_texts = [btn["text"] for row in buttons for btn in row]
        self.assertTrue(any("➕ Добавить" in t for t in button_texts))
        self.assertTrue(any("➖ Удалить" in t for t in button_texts))
        self.assertTrue(any("🔄 Обновить" in t for t in button_texts))

        # Delete mode
        del_menu = self.bridge.get_watch_menu(view_mode="delete")
        del_buttons = del_menu.get("inline_keyboard", [])
        del_button_texts = [btn["text"] for row in del_buttons for btn in row]
        self.assertTrue(any("❌ Удалить:" in t for t in del_button_texts))
        self.assertTrue(any("◀️ Назад" in t for t in del_button_texts))

        # Verify strict <= 64 bytes limit on all callback_data in both menus
        for row in buttons + del_buttons:
            for btn in row:
                cb_bytes = len(btn["callback_data"].encode("utf-8"))
                self.assertLessEqual(cb_bytes, 64, f"Callback data too long: {btn['callback_data']}")

    def test_handle_callback_query_navigation_and_delete(self):
        # 1. Test w_del switches to delete menu
        cb_del = {
            "id": "cb_1",
            "data": "w_del",
            "message": {"chat": {"id": 123456}, "message_id": 999}
        }
        asyncio.run(self.bridge.handle_callback_query(cb_del))
        self.bridge.edit_message_reply_markup.assert_called()
        self.bridge.answer_callback_query.assert_called_with("cb_1", "Выберите чат для удаления")

        # 2. Test w_rm removes target
        cb_rm = {
            "id": "cb_2",
            "data": "w_rm:target_1",
            "message": {"chat": {"id": 123456}, "message_id": 999}
        }
        asyncio.run(self.bridge.handle_callback_query(cb_rm))
        self.assertEqual(len(self.config_mgr.get_watched_targets()), 0)
        self.bridge.answer_callback_query.assert_called_with("cb_2", "Чат удален")

        # 3. Test w_add sets dialog state and prompts user
        cb_add = {
            "id": "cb_3",
            "data": "w_add",
            "message": {"chat": {"id": 123456}, "message_id": 999}
        }
        asyncio.run(self.bridge.handle_callback_query(cb_add))
        self.assertIn(123456, self.bridge._dialog_states)
        self.assertEqual(self.bridge._dialog_states[123456]["action"], "await_target_input")
        self.bridge.send_telegram_message.assert_called()

        # 4. Test w_back returns to main and clears dialog state
        cb_back = {
            "id": "cb_4",
            "data": "w_back",
            "message": {"chat": {"id": 123456}, "message_id": 999}
        }
        asyncio.run(self.bridge.handle_callback_query(cb_back))
        self.assertNotIn(123456, self.bridge._dialog_states)
        self.bridge.answer_callback_query.assert_called_with("cb_4", "Главное меню")

    def test_process_update_dialog_state_target_input(self):
        # Set state to await target input
        self.bridge._dialog_states[123456] = {
            "action": "await_target_input",
            "ts": time.time()
        }

        update = {
            "update_id": 101,
            "message": {
                "message_id": 555,
                "from": {"id": 123456},
                "chat": {"id": 123456, "type": "private"},
                "text": "@new_partner, договор, перевозка"
            }
        }
        asyncio.run(self.bridge.process_update(update))

        # Dialog state should be cleared
        self.assertNotIn(123456, self.bridge._dialog_states)

        # Target should be added
        targets = self.config_mgr.get_watched_targets()
        new_target = next((t for t in targets if t.get("username") == "new_partner"), None)
        self.assertIsNotNone(new_target)
        self.assertEqual(new_target["keywords"], ["договор", "перевозка"])
        self.bridge.send_telegram_message.assert_called()

    def test_max_targets_limit_safeguard(self):
        """DoS safeguard: adding beyond 50 targets is rejected."""
        # Fill to the 50-target limit
        for i in range(49):  # 49 more → total 50 (1 existing + 49)
            self.assertTrue(
                self.config_mgr.add_watched_target(
                    name=f"Target{i}", username=f"user{i}"
                )
            )
        self.assertEqual(len(self.config_mgr.get_watched_targets()), 50)

        # 51st target should be rejected
        res = self.config_mgr.add_watched_target(name="Overflow", username="overflow")
        self.assertFalse(res)
        self.assertEqual(len(self.config_mgr.get_watched_targets()), 50)

    def test_direct_watch_add_and_del_commands(self):
        # /watch add command
        update_add = {
            "update_id": 102,
            "message": {
                "message_id": 556,
                "from": {"id": 123456},
                "chat": {"id": 123456, "type": "private"},
                "text": "/watch add @direct_user, груз, погрузка"
            }
        }
        asyncio.run(self.bridge.process_update(update_add))
        targets = self.config_mgr.get_watched_targets()
        added = next((t for t in targets if t.get("username") == "direct_user"), None)
        self.assertIsNotNone(added)
        self.assertEqual(added["keywords"], ["груз", "погрузка"])

        # /watch del command
        update_del = {
            "update_id": 103,
            "message": {
                "message_id": 557,
                "from": {"id": 123456},
                "chat": {"id": 123456, "type": "private"},
                "text": "/watch del @direct_user"
            }
        }
        asyncio.run(self.bridge.process_update(update_del))
        targets = self.config_mgr.get_watched_targets()
        deleted = next((t for t in targets if t.get("username") == "direct_user"), None)
        self.assertIsNone(deleted)

if __name__ == '__main__':
    unittest.main()
