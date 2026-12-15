import os
import json
import time
import asyncio
import tempfile
import unittest
from pathlib import Path
from unittest.mock import AsyncMock, MagicMock, patch

from src.config_manager import ConfigManager
from src.bridge_core import TelegramBridgeCore


class TestV103Multimodal(unittest.IsolatedAsyncioTestCase):
    """Unit tests for v1.0.3 Multimodal Bridge Integration:
    1. process_update filters out media and service commands from early notify_inbound.
    2. handle_incoming_voice notifies gateway_server with transcript and message_type='voice'.
    3. handle_incoming_photo notifies gateway_server with media_path and message_type='photo'.
    4. handle_incoming_document notifies gateway_server with media_path and message_type='document'.
    """

    async def asyncSetUp(self):
        self.test_dir = tempfile.mkdtemp()
        self.config_dir = Path(self.test_dir) / "config"
        self.config_dir.mkdir(parents=True, exist_ok=True)
        self.config_manager = ConfigManager(custom_base_dir=self.test_dir)
        self.config_manager.set("bot_token", "123456789:MOCK_TOKEN_TEST_MM", auto_save=True)
        self.config_manager.set("allowed_user_id", 12345, auto_save=True)

        self.bridge = TelegramBridgeCore(
            config_manager=self.config_manager,
            bridge_config={"id": "test_mm_bridge", "bot_token": "123456789:MOCK_TOKEN"},
        )
        self.mock_gateway = MagicMock()
        self.bridge.gateway_server = self.mock_gateway
        self.bridge.send_chat_action = AsyncMock(return_value=True)
        self.bridge.send_telegram_message = AsyncMock(return_value=True)
        self.bridge.forward_to_agent = AsyncMock(return_value=True)

    async def asyncTearDown(self):
        import shutil
        shutil.rmtree(self.test_dir, ignore_errors=True)

    async def test_process_update_filters_out_media_and_menu_commands(self):
        """process_update must not trigger notify_inbound on media updates or menu commands."""
        # 1. Update with photo: must not notify gateway early with empty text
        photo_update = {
            "update_id": 1,
            "message": {
                "message_id": 10,
                "from": {"id": 12345, "username": "testuser"},
                "chat": {"id": 12345, "type": "private"},
                "photo": [{"file_id": "photo_123", "file_size": 1000}],
            },
        }
        self.bridge.handle_incoming_photo = AsyncMock()
        await self.bridge.process_update(photo_update)
        self.mock_gateway.notify_inbound.assert_not_called()

        # 2. Update with menu command /status: must not notify gateway
        status_update = {
            "update_id": 2,
            "message": {
                "message_id": 11,
                "from": {"id": 12345, "username": "testuser"},
                "chat": {"id": 12345, "type": "private"},
                "text": "/status",
            },
        }
        self.bridge.send_status_diagnostic = AsyncMock()
        await self.bridge.process_update(status_update)
        self.mock_gateway.notify_inbound.assert_not_called()

        # 3. Update with genuine text prompt: must notify gateway with text payload
        text_update = {
            "update_id": 3,
            "message": {
                "message_id": 12,
                "from": {"id": 12345, "username": "testuser"},
                "chat": {"id": 12345, "type": "private"},
                "text": "Создай отчет по сделкам",
            },
        }
        await self.bridge.process_update(text_update)
        self.mock_gateway.notify_inbound.assert_called_once()
        args = self.mock_gateway.notify_inbound.call_args[0]
        self.assertEqual(args[0], "test_mm_bridge")
        self.assertEqual(args[1]["text"], "Создай отчет по сделкам")
        self.assertEqual(args[1]["message_type"], "text")

    async def test_handle_incoming_voice_notifies_gateway_with_transcript(self):
        """handle_incoming_voice notifies gateway_server with transcribed text and voice message_type."""
        self.bridge.download_telegram_file = AsyncMock(return_value=True)
        self.bridge.transcribe_voice = AsyncMock(return_value="Проверь остатки на складе")

        await self.bridge.handle_incoming_voice(chat_id=12345, file_id="voice_abc")

        self.mock_gateway.notify_inbound.assert_called_once()
        args = self.mock_gateway.notify_inbound.call_args[0]
        payload = args[1]
        self.assertEqual(payload["message_type"], "voice")
        self.assertEqual(payload["transcript"], "Проверь остатки на складе")
        self.assertIn("🎙️ [Голосовое сообщение]", payload["text"])

    async def test_handle_incoming_photo_notifies_gateway_with_media_path(self):
        """handle_incoming_photo notifies gateway_server with local media path and caption."""
        self.bridge.download_telegram_file = AsyncMock(return_value=True)
        photo_obj = {"file_id": "ph_999", "file_size": 5000}

        await self.bridge.handle_incoming_photo(
            chat_id=12345, photo_obj=photo_obj, caption="Спецификация к договору"
        )

        self.mock_gateway.notify_inbound.assert_called_once()
        args = self.mock_gateway.notify_inbound.call_args[0]
        payload = args[1]
        self.assertEqual(payload["message_type"], "photo")
        self.assertEqual(payload["caption"], "Спецификация к договору")
        self.assertTrue(payload["media_path"].endswith(".jpg"))
        self.assertEqual(payload["media_path"], payload["local_media_path"])

    async def test_handle_incoming_document_notifies_gateway_with_media_path(self):
        """handle_incoming_document notifies gateway_server with local media path and caption."""
        self.bridge.download_telegram_file = AsyncMock(return_value=True)
        doc_obj = {"file_id": "doc_888", "file_name": "contract.pdf", "file_size": 12000}

        await self.bridge.handle_incoming_document(
            chat_id=12345, doc_obj=doc_obj, caption="Договор перевозки"
        )

        self.mock_gateway.notify_inbound.assert_called_once()
        args = self.mock_gateway.notify_inbound.call_args[0]
        payload = args[1]
        self.assertEqual(payload["message_type"], "document")
        self.assertEqual(payload["caption"], "Договор перевозки")
        self.assertTrue(payload["media_path"].endswith("contract.pdf"))
        self.assertEqual(payload["media_path"], payload["local_media_path"])


if __name__ == "__main__":
    unittest.main()
