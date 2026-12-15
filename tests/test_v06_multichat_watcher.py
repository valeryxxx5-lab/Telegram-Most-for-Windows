import os
import sys
import unittest
import asyncio
from unittest.mock import patch, MagicMock, AsyncMock
from pathlib import Path
import shutil

sys.path.insert(0, os.path.abspath(os.path.join(os.path.dirname(__file__), '..')))

from src.config_manager import ConfigManager
from src.bridge_core import TelegramBridgeCore
from src.services.userbot_watcher import UserbotWatcher
from tools.auth_userbot import _decrypt_dpapi

class TestV06MultiChatWatcher(unittest.TestCase):
    def setUp(self):
        self.temp_dir = Path("./tests/test_temp_v06")
        self.temp_dir.mkdir(parents=True, exist_ok=True)
        self.config_manager = ConfigManager(custom_base_dir=str(self.temp_dir))

        self.mock_cm_bridge = MagicMock(spec=ConfigManager)
        self.mock_cm_bridge.get_watched_targets.return_value = [
            {
                "id": "target_yan",
                "name": "Ян (DemoPartner)",
                "username": "demo_partner",
                "chat_id": 0,
                "chat_type": "user",
                "keywords": [],
                "is_active": True
            },
            {
                "id": "target_warehouse",
                "name": "Global Logistics",
                "username": "",
                "chat_id": -100123456789,
                "chat_type": "group",
                "keywords": ["logistics", "warehouse", "погрузка"],
                "is_active": True
            },
            {
                "id": "target_long_" + "x" * 60,
                "name": "Длинный ID Тест",
                "username": "long_user",
                "chat_id": 0,
                "chat_type": "user",
                "keywords": [],
                "is_active": False
            }
        ]
        self.mock_cm_bridge.allowed_user_id = 123456789

        self.bridge_core = TelegramBridgeCore(
            config_manager=self.mock_cm_bridge,
            bridge_config={
                "id": "test_bridge",
                "name": "Test Bridge",
                "bot_token": "test_token",
                "conversation_id": "test_conv",
                "outbox_dir": str(self.temp_dir / "outbox")
            }
        )

    def tearDown(self):
        if self.temp_dir.exists():
            shutil.rmtree(self.temp_dir)

    def test_targets_crud_and_migration(self):
        targets = self.config_manager.get_watched_targets()
        self.assertGreaterEqual(len(targets), 2)
        
        # Add new target
        self.assertTrue(self.config_manager.add_watched_target(
            name="Express Transit",
            username="beltrans",
            chat_id=-100999888,
            chat_type="group",
            keywords=["ставка", "фрахт"]
        ))
        
        updated_targets = self.config_manager.get_watched_targets()
        new_target = [t for t in updated_targets if t["name"] == "Express Transit"][0]
        self.assertEqual(new_target["chat_id"], -100999888)
        self.assertEqual(new_target["keywords"], ["ставка", "фрахт"])
        self.assertTrue(new_target["is_active"])
        
        # Toggle target
        target_id = new_target["id"]
        self.assertTrue(self.config_manager.toggle_watched_target(target_id))
        toggled_target = [t for t in self.config_manager.get_watched_targets() if t["id"] == target_id][0]
        self.assertFalse(toggled_target["is_active"])

    def test_is_message_watched_logic(self):
        # 1. User without keywords -> matches any text
        watched, target = self.config_manager.is_message_watched(
            chat_id=12345,
            username="demo_username",
            text="Привет, как дела?"
        )
        self.assertTrue(watched)
        self.assertIsNotNone(target)
        self.assertEqual(target["id"], "target_demo_user")

        # 2. Group with keywords -> matches when keyword present
        self.config_manager.add_watched_target(
            name="Global Logistics Тест",
            username="",
            chat_id=-100123456789,
            chat_type="group",
            keywords=["logistics", "погрузка"]
        )
        watched, target = self.config_manager.is_message_watched(
            chat_id=-100123456789,
            username="",
            text="Срочно нужна погрузка на Берлин"
        )
        self.assertTrue(watched)
        self.assertEqual(target["name"], "Global Logistics Тест")

        # 3. Group with keywords -> does not match when keyword absent
        watched, target = self.config_manager.is_message_watched(
            chat_id=-100123456789,
            username="",
            text="Доброе утро всем участникам чата"
        )
        self.assertFalse(watched)
        self.assertIsNone(target)

        # 4. Unknown chat/user -> does not match
        watched, target = self.config_manager.is_message_watched(
            chat_id=999999,
            username="stranger",
            text="Важное сообщение"
        )
        self.assertFalse(watched)
        self.assertIsNone(target)

    def test_watch_menu_buttons_and_64_byte_limit(self):
        menu = self.bridge_core.get_watch_menu()
        keyboard = menu.get("inline_keyboard", [])
        self.assertTrue(len(keyboard) >= 3)

        for row in keyboard:
            for btn in row:
                cb_data = btn.get("callback_data", "")
                cb_bytes = cb_data.encode("utf-8")
                self.assertLessEqual(len(cb_bytes), 64, f"Callback data exceeds 64 bytes: {cb_data}")

    def test_on_watched_message_received_group_formatting(self):
        self.bridge_core.send_telegram_message = AsyncMock()
        self.bridge_core.forward_to_agent = AsyncMock()

        asyncio.run(self.bridge_core.on_watched_message_received(
            sender_name="Алексей",
            sender_username="alex_driver",
            sender_id=555666,
            text="Машина прибыла на погрузку",
            chat_title="Логистика Global Logistics",
            chat_id=-100123456789
        ))

        self.bridge_core.send_telegram_message.assert_called_once()
        sent_text = self.bridge_core.send_telegram_message.call_args[0][1]
        self.assertIn("Логистика Global Logistics", sent_text)
        self.assertIn("Алексей", sent_text)
        self.assertIn("Машина прибыла на погрузку", sent_text)

    def test_auth_userbot_dpapi_helper(self):
        # Gracefully passes through unencrypted text
        result = _decrypt_dpapi("plain_text_api_hash")
        self.assertEqual(result, "plain_text_api_hash")

if __name__ == '__main__':
    unittest.main()
