import unittest
from unittest.mock import MagicMock, AsyncMock, patch
from pathlib import Path
import tempfile
import shutil
import asyncio

from src.bridge_core import TelegramBridgeCore


class TestV09InboundMetadata(unittest.TestCase):
    def setUp(self):
        self.temp_dir = tempfile.mkdtemp()
        self.mock_cm = MagicMock()
        self.mock_cm.base_dir = Path(self.temp_dir)
        self.mock_cm.allowed_user_id = 123456789

        self.bridge_config = {
            "id": "antigravity",
            "name": "Antigravity",
            "bot_token": "test_token",
            "conversation_id": "conv_123",
            "outbox_dir": str(Path(self.temp_dir) / "outbox")
        }
        self.bridge = TelegramBridgeCore(
            config_manager=self.mock_cm,
            bridge_config=self.bridge_config
        )

    def tearDown(self):
        shutil.rmtree(self.temp_dir, ignore_errors=True)

    @patch("asyncio.create_subprocess_exec")
    @patch("psutil.process_iter")
    def test_forward_to_agent_metadata_injection(self, mock_psutil, mock_exec):
        # Mock psutil finding language_server.exe
        mock_proc_info = MagicMock()
        mock_proc_info.info = {"name": "language_server.exe", "exe": "C:\\fake\\language_server.exe"}
        mock_psutil.return_value = [mock_proc_info]

        # Mock subprocess exec
        mock_subproc = AsyncMock()
        mock_subproc.communicate.return_value = (b"", b"")
        mock_subproc.returncode = 0
        mock_exec.return_value = mock_subproc

        with patch("os.path.exists", return_value=True):
            res = asyncio.run(
                self.bridge.forward_to_agent(
                    chat_id=123456789,
                    text="Тестовый вопрос пользователя",
                    conversation_id="conv_123"
                )
            )

        self.assertTrue(res)
        self.assertTrue(mock_exec.called)
        call_args = mock_exec.call_args[0]
        meta_msg = call_args[4]  # 5th argument: [ls_exe, 'agentapi', 'send-message', conv_id, meta_msg]

        self.assertIn("[Входящее из Telegram | Бот: Antigravity (id: 'antigravity') | Чат: 123456789]", meta_msg)
        self.assertIn("Тестовый вопрос пользователя", meta_msg)
        self.assertIn("📌 ИНСТРУКЦИЯ ДЛЯ АГЕНТА:", meta_msg)
        self.assertIn("id: 'antigravity'", meta_msg)
        self.assertIn(str(self.bridge.outbox_dir.resolve()), meta_msg)
        self.assertIn('{"chat_id": 123456789, "bot": "antigravity", "text": "Ваш ответ"}', meta_msg)
        self.assertIn("docs/TELEGRAM_BRIDGE_PROTOCOL.md", meta_msg)


if __name__ == "__main__":
    unittest.main()
