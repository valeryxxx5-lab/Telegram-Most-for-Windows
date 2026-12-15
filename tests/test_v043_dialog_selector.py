import os
import sys
import unittest
import asyncio
from unittest.mock import patch, MagicMock, AsyncMock
from pathlib import Path

sys.path.insert(0, os.path.abspath(os.path.join(os.path.dirname(__file__), '..')))

from src.config_manager import ConfigManager
from src.bridge_core import TelegramBridgeCore, BridgeStatus

import tempfile

class TestV043DialogSelector(unittest.TestCase):

    def setUp(self):
        self.temp_dir = tempfile.TemporaryDirectory()
        self.mock_cm = MagicMock(spec=ConfigManager)
        self.mock_cm.bot_token = "test_token"
        self.mock_cm.active_conversation_id = "test_conv_id"
        self.mock_cm.outbox_dir = MagicMock()
        self.mock_cm.get.return_value = []
        
        # Mocking get_chat_title
        self.mock_cm.get_chat_title.return_value = "Test Title"
        
        # Mocking get_chat_profiles
        self.mock_cm.get_chat_profiles.return_value = [
            {"name": "Profile 1", "conversation_id": "uuid-1", "icon": "📁"},
            {"name": "Profile 2", "conversation_id": "uuid-2", "icon": "📁"}
        ]
        
        # Mocking get_known_conversations
        self.mock_cm.get_known_conversations.return_value = [
            {"conversation_id": f"uuid-{i}", "title": f"Conv {i}", "display_name": f"📁 Conv {i}"}
            for i in range(1, 12)
        ]
        
        self.bridge_core = TelegramBridgeCore(
            config_manager=self.mock_cm,
            bridge_config={
                "id": "test_bridge",
                "name": "Test Bridge",
                "bot_token": "test_token",
                "conversation_id": "test_conv_id",
                "outbox_dir": self.temp_dir.name
            }
        )

    def tearDown(self):
        self.temp_dir.cleanup()

    def test_register_telegram_menu(self):
        async def _run():
            with patch("httpx.AsyncClient") as mock_client_class:
                mock_client = AsyncMock()
                mock_client_class.return_value.__aenter__.return_value = mock_client
                
                await self.bridge_core._register_telegram_menu()
                
                self.assertEqual(mock_client.post.call_count, 2)
                calls = mock_client.post.call_args_list
                
                # Check setMyCommands
                self.assertEqual(calls[0][0][0], "https://api.telegram.org/bottest_token/setMyCommands")
                self.assertIn("commands", calls[0][1]["json"])
                
                # Check setChatMenuButton
                self.assertEqual(calls[1][0][0], "https://api.telegram.org/bottest_token/setChatMenuButton")
                self.assertEqual(calls[1][1]["json"]["menu_button"]["type"], "commands")

        asyncio.run(_run())

    def test_dynamic_reply_keyboard(self):
        kb = self.bridge_core.get_reply_keyboard()
        self.assertEqual(kb["keyboard"][0][0]["text"], "💬 Диалог: Test Title ▾")
        self.assertEqual(kb["keyboard"][0][1]["text"], "📊 Статус")

    def test_get_inline_chat_menu_profiles(self):
        menu = self.bridge_core.get_inline_chat_menu(view_mode="profiles")
        buttons = menu["inline_keyboard"]
        
        # In v0.8: 1 pin current + 2 profiles + 1 action row + 1 "all" button = 5 rows
        self.assertEqual(len(buttons), 5)
        self.assertEqual(buttons[0][0]["callback_data"], "c_pin:test_conv_id")
        self.assertEqual(buttons[1][0]["callback_data"], "c_sw:uuid-1")
        self.assertEqual(buttons[2][0]["callback_data"], "c_sw:uuid-2")
        self.assertEqual(buttons[3][0]["callback_data"], "c_view:pin_list")
        self.assertEqual(buttons[3][2]["callback_data"], "c_sw:refresh")
        self.assertEqual(buttons[4][0]["callback_data"], "c_view:all:0")
        
        # Check 64-byte limits
        for row in buttons:
            for btn in row:
                self.assertLessEqual(len(btn["callback_data"].encode("utf-8")), 64)

    def test_get_inline_chat_menu_all_pagination(self):
        # Page 0 (0 to 4)
        menu_p0 = self.bridge_core.get_inline_chat_menu(page=0, view_mode="all")
        buttons_p0 = menu_p0["inline_keyboard"]
        
        self.assertEqual(len(buttons_p0), 7) # 5 items + 1 nav + 1 back to profiles
        self.assertEqual(buttons_p0[0][0]["callback_data"], "c_sw:uuid-1")
        self.assertEqual(buttons_p0[4][0]["callback_data"], "c_sw:uuid-5")
        self.assertEqual(buttons_p0[5][0]["text"], "Стр 1/3")
        self.assertEqual(buttons_p0[5][1]["text"], "Вперед ➡️")
        self.assertEqual(buttons_p0[5][1]["callback_data"], "c_page:1")
        self.assertEqual(buttons_p0[6][0]["callback_data"], "c_view:prof")
        
        # Page 1 (5 to 9)
        menu_p1 = self.bridge_core.get_inline_chat_menu(page=1, view_mode="all")
        buttons_p1 = menu_p1["inline_keyboard"]
        
        self.assertEqual(len(buttons_p1), 7) # 5 items + 1 nav + 1 back to profiles
        self.assertEqual(buttons_p1[0][0]["callback_data"], "c_sw:uuid-6")
        self.assertEqual(buttons_p1[4][0]["callback_data"], "c_sw:uuid-10")
        self.assertEqual(buttons_p1[5][0]["text"], "⬅️ Назад")
        self.assertEqual(buttons_p1[5][0]["callback_data"], "c_page:0")
        self.assertEqual(buttons_p1[5][1]["text"], "Стр 2/3")
        self.assertEqual(buttons_p1[5][2]["text"], "Вперед ➡️")
        self.assertEqual(buttons_p1[5][2]["callback_data"], "c_page:2")
        
        # Page 2 (10)
        menu_p2 = self.bridge_core.get_inline_chat_menu(page=2, view_mode="all")
        buttons_p2 = menu_p2["inline_keyboard"]
        
        self.assertEqual(len(buttons_p2), 3) # 1 item + 1 nav + 1 back to profiles
        self.assertEqual(buttons_p2[0][0]["callback_data"], "c_sw:uuid-11")
        self.assertEqual(buttons_p2[1][0]["text"], "⬅️ Назад")
        self.assertEqual(buttons_p2[1][1]["text"], "Стр 3/3")

    def test_handle_callback_query_c_view_all(self):
        async def _run():
            self.bridge_core.edit_message_reply_markup = AsyncMock()
            self.bridge_core.answer_callback_query = AsyncMock()
            
            cb = {
                "id": "123",
                "data": "c_view:all:1",
                "message": {"chat": {"id": 1}, "message_id": 2}
            }
            
            await self.bridge_core.handle_callback_query(cb)
            
            self.bridge_core.edit_message_reply_markup.assert_called_once()
            args, _ = self.bridge_core.edit_message_reply_markup.call_args
            self.assertEqual(args[0], 1)
            self.assertEqual(args[1], 2)
            # Check that it rendered page 1
            menu = args[2]
            self.assertEqual(menu["inline_keyboard"][0][0]["callback_data"], "c_sw:uuid-6")
            
            self.bridge_core.answer_callback_query.assert_called_once_with("123")

        asyncio.run(_run())

    def test_handle_callback_query_c_page(self):
        async def _run():
            self.bridge_core.edit_message_reply_markup = AsyncMock()
            self.bridge_core.answer_callback_query = AsyncMock()
            
            cb = {
                "id": "123",
                "data": "c_page:2",
                "message": {"chat": {"id": 1}, "message_id": 2}
            }
            
            await self.bridge_core.handle_callback_query(cb)
            
            self.bridge_core.edit_message_reply_markup.assert_called_once()
            args, _ = self.bridge_core.edit_message_reply_markup.call_args
            menu = args[2]
            self.assertEqual(menu["inline_keyboard"][0][0]["callback_data"], "c_sw:uuid-11")
            
            self.bridge_core.answer_callback_query.assert_called_once_with("123")

        asyncio.run(_run())

    def test_handle_callback_query_c_sw(self):
        async def _run():
            self.bridge_core.edit_message_reply_markup = AsyncMock()
            self.bridge_core.answer_callback_query = AsyncMock()
            self.bridge_core.send_telegram_message = AsyncMock()
            self.bridge_core._update_agent_env = MagicMock()
            
            cb = {
                "id": "123",
                "data": "c_sw:new_uuid",
                "message": {"chat": {"id": 1}, "message_id": 2}
            }
            
            await self.bridge_core.handle_callback_query(cb)
            
            self.assertEqual(self.bridge_core.conversation_id, "new_uuid")
            self.assertEqual(self.bridge_core.active_conversation_id, "new_uuid")
            self.bridge_core.config_manager.set_active_chat.assert_called_once_with("new_uuid")
            self.bridge_core._update_agent_env.assert_called_once_with("new_uuid")
            
            self.bridge_core.edit_message_reply_markup.assert_called_once()
            self.bridge_core.send_telegram_message.assert_called_once()
            
            args, kwargs = self.bridge_core.send_telegram_message.call_args
            self.assertIn("✅ Активный чат переключен на сессию", args[1])
            self.assertIn("reply_markup", kwargs)
            
            self.bridge_core.answer_callback_query.assert_called_once_with("123", "Чат переключен")

        asyncio.run(_run())

if __name__ == "__main__":
    unittest.main()
