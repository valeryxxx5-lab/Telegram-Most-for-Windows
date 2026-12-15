import asyncio
import json
import os
import sys
import shutil
import tempfile
import unittest
from pathlib import Path
from unittest.mock import AsyncMock, MagicMock, patch
import aiohttp

# Ensure project root is in sys.path
current_dir = Path(__file__).resolve().parent
project_root = current_dir.parent
if str(project_root) not in sys.path:
    sys.path.insert(0, str(project_root))

from src.bridge_core import TelegramBridgeCore, BridgeStatus
from src.config_manager import ConfigManager
from src.gateway.server import LocalGatewayServer
from src.mcp.stdio_server import StdioMcpServer
from src.services.stt_provider import BaseSTTProvider, GoogleSTTProvider, MockSTTProvider


class TestV110ApprovalGateAndSTT(unittest.IsolatedAsyncioTestCase):
    async def asyncSetUp(self):
        self.temp_dir = tempfile.mkdtemp()
        self.config_manager = ConfigManager(custom_base_dir=self.temp_dir)
        self.config_manager.set("allowed_user_id", 12345, auto_save=True)
        self.config_manager.set("bot_token", "TEST_TOKEN_12345", auto_save=True)

        self.bridge = TelegramBridgeCore(
            config_manager=self.config_manager,
            bridge_config={"id": "bridge_v110", "bot_token": "TEST_TOKEN_12345", "name": "TestBridgeV110"},
        )
        self.bridge.status = BridgeStatus.ACTIVE
        self.bridge.send_telegram_message = AsyncMock(return_value={"message_id": 9999})
        self.bridge.send_telegram_message_return_id = AsyncMock(return_value=9999)
        self.bridge.edit_telegram_message = AsyncMock(return_value=(True, 9999))

        # LocalGatewayServer setup
        self.token = "c" * 32
        self.server = LocalGatewayServer(
            bearer_token=self.token,
            initial_port=48350,
            allowed_media_dirs=[Path(self.temp_dir)],
        )
        self.bound_port = await self.server.start()
        self.base_url = f"http://127.0.0.1:{self.bound_port}"
        self.auth_headers = {
            "Host": f"127.0.0.1:{self.bound_port}",
            "Authorization": f"Bearer {self.token}",
        }

    async def asyncTearDown(self):
        await self.server.stop()
        if hasattr(self.bridge, "close"):
            await self.bridge.close()
        shutil.rmtree(self.temp_dir, ignore_errors=True)

    # 1. STT Provider Tests
    def test_stt_mock_provider(self):
        """MockSTTProvider returns canned response for testing."""
        provider = MockSTTProvider(canned_text="Приказ принят к исполнению")
        res = provider.transcribe(Path("fake_audio.ogg"))
        self.assertEqual(res, "Приказ принят к исполнению")

    def test_stt_google_provider_init(self):
        """GoogleSTTProvider initializes with custom or default language."""
        provider = GoogleSTTProvider(api_key="TEST_KEY", language="ru-RU")
        self.assertEqual(provider.language, "ru-RU")
        self.assertEqual(provider.api_key, "TEST_KEY")

    # 2. MCP Tool Manifest and Dispatch Tests
    def test_mcp_tool_manifest_contains_ask_confirmation(self):
        """StdioMcpServer registers telegram_ask_confirmation tool with valid schema."""
        server = StdioMcpServer(port=self.bound_port, token=self.token, bridge_id="bridge_v110")
        tools = server.get_tools_manifest()
        tool_names = [t["name"] for t in tools]
        self.assertIn("telegram_ask_confirmation", tool_names)

        conf_tool = next(t for t in tools if t["name"] == "telegram_ask_confirmation")
        self.assertIn("prompt", conf_tool["inputSchema"]["required"])
        self.assertIn("action_details", conf_tool["inputSchema"]["properties"])
        self.assertIn("timeout_sec", conf_tool["inputSchema"]["properties"])

    def test_mcp_handle_ask_confirmation_dispatch(self):
        """StdioMcpServer forwards ask_confirmation with extra timeout allowance."""
        server = StdioMcpServer(port=self.bound_port, token=self.token, bridge_id="bridge_v110")
        server._send_gateway_request = MagicMock(return_value=(True, {"status": "resolved", "approved": True}))

        args = {
            "prompt": "Удалить архив договоров за 2024 год?",
            "action_details": "rm -rf /archive/2024",
            "timeout_sec": 30,
        }
        res = server.handle_tool_call("telegram_ask_confirmation", args)
        self.assertFalse(res["isError"])
        server._send_gateway_request.assert_called_once()
        call_args = server._send_gateway_request.call_args
        self.assertEqual(call_args[0][0], "POST")
        self.assertIn("/api/v1/bridges/bridge_v110/ask_confirmation", call_args[0][1])
        # Verify req_timeout is timeout_sec + 10.0
        self.assertEqual(call_args[1]["timeout"], 40.0)

    # 3. Gateway Server Route Tests
    async def test_gateway_server_ask_confirmation_route(self):
        """LocalGatewayServer routes ask_confirmation to registered handler."""
        mock_handler = AsyncMock(return_value={"status": "resolved", "approved": True})

        loop = asyncio.get_running_loop()
        self.server.register_bridge_handler(
            bridge_id="bridge_v110",
            outbox_handler=AsyncMock(),
            stream_handler=AsyncMock(),
            confirmation_handler=mock_handler,
            loop=loop,
        )

        async with aiohttp.ClientSession() as session:
            payload = {"prompt": "Форматировать диск?", "timeout_sec": 5}
            url = f"{self.base_url}/api/v1/bridges/bridge_v110/ask_confirmation"
            async with session.post(url, headers=self.auth_headers, json=payload) as resp:
                self.assertEqual(resp.status, 200)
                data = await resp.json()
                self.assertEqual(data["status"], "resolved")
                self.assertTrue(data["approved"])

    async def test_gateway_server_ask_confirmation_not_found(self):
        """LocalGatewayServer returns 404 for unknown bridge."""
        async with aiohttp.ClientSession() as session:
            payload = {"prompt": "Test?", "timeout_sec": 5}
            url = f"{self.base_url}/api/v1/bridges/unknown_bridge/ask_confirmation"
            async with session.post(url, headers=self.auth_headers, json=payload) as resp:
                self.assertEqual(resp.status, 404)

    # 4. Bridge Core HITL Execution Tests
    async def test_bridge_ask_confirmation_approved(self):
        """dispatch_gateway_confirmation creates keyboard and resolves when user approves."""
        async def _approve_after_delay():
            await asyncio.sleep(0.05)
            self.assertEqual(len(self.bridge._pending_confirmations), 1)
            req_id = list(self.bridge._pending_confirmations.keys())[0]
            cb_update = {
                "callback_query": {
                    "id": "cb_1",
                    "from": {"id": 12345},
                    "message": {"message_id": 9999, "chat": {"id": 12345}},
                    "data": f"cb_approve:{req_id}",
                }
            }
            await self.bridge.process_update(cb_update)

        asyncio.create_task(_approve_after_delay())

        res = await self.bridge.dispatch_gateway_confirmation({
            "prompt": "Подтвердите отправку договора перевозчику",
            "action_details": "Файл: MPKO_Lukov.docx, Получатель: logistic@trans.by",
            "timeout_sec": 5,
        })

        self.assertEqual(res["status"], "resolved")
        self.assertTrue(res["approved"])
        self.bridge.send_telegram_message_return_id.assert_called_once()
        self.bridge.edit_telegram_message.assert_called_once()
        edit_args = self.bridge.edit_telegram_message.call_args[0]
        self.assertIn("Разрешено пользователем", edit_args[2])
        self.assertEqual(len(self.bridge._pending_confirmations), 0)

    async def test_bridge_ask_confirmation_rejected(self):
        """dispatch_gateway_confirmation resolves with rejected when user clicks Deny."""
        async def _deny_after_delay():
            await asyncio.sleep(0.05)
            req_id = list(self.bridge._pending_confirmations.keys())[0]
            cb_update = {
                "callback_query": {
                    "id": "cb_2",
                    "from": {"id": 12345},
                    "message": {"message_id": 9999, "chat": {"id": 12345}},
                    "data": f"cb_deny:{req_id}",
                }
            }
            await self.bridge.process_update(cb_update)

        asyncio.create_task(_deny_after_delay())

        res = await self.bridge.dispatch_gateway_confirmation({
            "prompt": "Выполнить небезопасный скрипт?",
            "timeout_sec": 5,
        })

        self.assertEqual(res["status"], "resolved")
        self.assertFalse(res["approved"])
        self.bridge.edit_telegram_message.assert_called_once()
        edit_args = self.bridge.edit_telegram_message.call_args[0]
        self.assertIn("Отклонено пользователем", edit_args[2])
        self.assertEqual(len(self.bridge._pending_confirmations), 0)

    async def test_bridge_ask_confirmation_timeout(self):
        """dispatch_gateway_confirmation times out if user does not respond within timeout_sec."""
        res = await self.bridge.dispatch_gateway_confirmation({
            "prompt": "Ожидание истечет",
            "timeout_sec": 0.2,
        })

        self.assertEqual(res["status"], "timeout")
        self.assertFalse(res["approved"])
        self.bridge.edit_telegram_message.assert_called_once()
        edit_args = self.bridge.edit_telegram_message.call_args[0]
        self.assertIn("Истекло время ожидания", edit_args[2])
        self.assertEqual(len(self.bridge._pending_confirmations), 0)

    async def test_bridge_ask_confirmation_unauthorized_user_ignored(self):
        """Callback query from unauthorized user does not resolve confirmation."""
        async def _unauthorized_click():
            await asyncio.sleep(0.05)
            req_id = list(self.bridge._pending_confirmations.keys())[0]
            cb_update = {
                "callback_query": {
                    "id": "cb_evil",
                    "from": {"id": 999999},  # Unauthorized
                    "message": {"message_id": 9999, "chat": {"id": 12345}},
                    "data": f"cb_approve:{req_id}",
                }
            }
            await self.bridge.process_update(cb_update)

        asyncio.create_task(_unauthorized_click())

        # Should time out because unauthorized click is ignored
        res = await self.bridge.dispatch_gateway_confirmation({
            "prompt": "Критическая операция",
            "timeout_sec": 0.2,
        })

        self.assertEqual(res["status"], "timeout")
        self.assertFalse(res["approved"])


if __name__ == "__main__":
    unittest.main()
