"""
Integration tests for Telegram Most v1.0 Sprint 3:
- Full integration of LocalGatewayServer and TelegramStreamSession into
  TelegramMostApplication and TelegramBridgeCore.
- Direct REST outbox dispatch and streaming token delivery.
- Agent environment auto-discovery credential injection.
"""

import sys
import json
import shutil
import tempfile
import asyncio
import unittest
from pathlib import Path
from typing import Dict, Any, Optional, Tuple

sys.path.insert(0, str(Path(__file__).resolve().parent.parent))

import unittest.mock
try:
    import tkinter
except ImportError:
    sys.modules["tkinter"] = unittest.mock.MagicMock()
    sys.modules["tkinter.ttk"] = unittest.mock.MagicMock()
    sys.modules["tkinter.messagebox"] = unittest.mock.MagicMock()

try:
    import pystray
except ImportError:
    sys.modules["pystray"] = unittest.mock.MagicMock()

from src.config_manager import ConfigManager
from src.bridge_core import TelegramBridgeCore, BridgeStatus
from src.app_main import TelegramMostApplication
import aiohttp


class TestSprint3Integration(unittest.TestCase):
    """Test suite for Sprint 3 integration."""

    def setUp(self):
        self.test_dir = tempfile.mkdtemp()
        self.config_dir = Path(self.test_dir) / "config"
        self.config_dir.mkdir(parents=True, exist_ok=True)

        self.config = ConfigManager(custom_base_dir=self.test_dir)
        self.config.set("allowed_user_id", 11223344, auto_save=True)
        self.config.set("bot_token", "123456789:ABCDEF_mock_token_for_sprint_3", auto_save=True)
        # Use test port
        self.config.set("gateway_port", 48250, auto_save=True)

    def tearDown(self):
        shutil.rmtree(self.test_dir, ignore_errors=True)

    def test_gateway_configuration_and_token_generation(self):
        """ConfigManager provides gateway properties and auto-generates secure token."""
        self.assertTrue(self.config.gateway_enabled)
        self.assertEqual(self.config.gateway_port, 48250)
        token = self.config.gateway_token
        self.assertGreaterEqual(len(token), 32)
        # Re-fetching returns identical token
        self.assertEqual(self.config.gateway_token, token)

    def test_agent_env_receives_gateway_credentials(self):
        """_update_agent_env injects GATEWAY_PORT and GATEWAY_TOKEN into agent_env_{bid}.json."""
        bridge = TelegramBridgeCore(self.config)
        test_conv_id = "00000000-0000-0000-0000-111122223333"
        bridge._update_agent_env(test_conv_id)

        env_file = getattr(self.config, "get_agent_env_path", lambda bid: self.config.base_dir / f"agent_env_{bid}.json")(bridge.bridge_id)
        self.assertTrue(env_file.exists())
        with open(env_file, "r", encoding="utf-8") as f:
            data = json.load(f)

        self.assertEqual(data.get("CONVERSATION_ID"), test_conv_id)
        self.assertEqual(data.get("GATEWAY_PORT"), 48250)
        self.assertEqual(data.get("GATEWAY_TOKEN"), self.config.gateway_token)


class TestSprint3AsyncAppIntegration(unittest.IsolatedAsyncioTestCase):
    """Async Integration tests for TelegramMostApplication with LocalGatewayServer."""

    async def asyncSetUp(self):
        self.test_dir = tempfile.mkdtemp()
        test_cm = ConfigManager(custom_base_dir=self.test_dir)
        self.app = TelegramMostApplication(config_manager=test_cm, enable_file_logging=False)
        self.app.config_manager.set("allowed_user_id", 99887766, auto_save=True)
        self.app.config_manager.set("bot_token", "987654321:MOCK_TOKEN_INTEGRATION_TEST_S3", auto_save=True)
        # Unique port for this test run
        self.test_port = 48300
        self.app.config_manager.set("gateway_port", self.test_port, auto_save=True)

        self.sent_messages = []
        self.edited_messages = []
        self.msg_id_counter = 500

    async def asyncTearDown(self):
        self.app.trigger_shutdown()
        self.app._stop_gateway_server()
        shutil.rmtree(self.test_dir, ignore_errors=True)

    async def test_gateway_server_lifecycle_and_bridge_rest_outbox(self):
        """Gateway server starts with app, registers bridge, and handles outbox dispatch."""
        self.app._start_gateway_server()
        self.assertIsNotNone(self.app.gateway_server)
        self.assertIsNotNone(self.app.gateway_port)

        token = self.app.config_manager.gateway_token
        port = self.app.gateway_port
        headers = {
            "Host": f"127.0.0.1:{port}",
            "Authorization": f"Bearer {token}",
        }

        # Create bridge and mock its sending functions
        bridge_cfg = {
            "id": "jarvis_main",
            "name": "Jarvis Test Bridge",
            "bot_token": "987654321:MOCK_TOKEN_INTEGRATION_TEST_S3",
            "enabled": True,
        }
        bridge = TelegramBridgeCore(self.app.config_manager, bridge_config=bridge_cfg)

        async def mock_send(chat_id, text, *args, **kwargs):
            self.sent_messages.append((chat_id, text))
            return True

        bridge.send_telegram_message = mock_send

        # Register bridge with gateway
        current_loop = asyncio.get_running_loop()
        self.app.gateway_server.register_bridge_handler(
            bridge_id="jarvis_main",
            outbox_handler=bridge.dispatch_gateway_outbox,
            stream_handler=bridge.dispatch_gateway_stream,
            loop=current_loop,
            allowed_chat_ids_provider=lambda: {99887766},
        )

        base_url = f"http://127.0.0.1:{port}"

        # 1. Check health endpoint lists the active bridge
        async with aiohttp.ClientSession() as session:
            async with session.get(f"{base_url}/health", headers=headers) as h_resp:
                self.assertEqual(h_resp.status, 200)
                h_data = await h_resp.json()
                self.assertEqual(h_data["status"], "ok")
                self.assertIn("jarvis_main", h_data["active_bridges"])

            # 2. Dispatch message via REST API
            outbox_payload = {
                "chat_id": 99887766,
                "text": "Hello from external AI agent via REST!",
            }
            async with session.post(
                f"{base_url}/api/v1/bridges/jarvis_main/outbox",
                json=outbox_payload,
                headers=headers,
            ) as o_resp:
                self.assertEqual(o_resp.status, 200)
                o_data = await o_resp.json()
                self.assertEqual(o_data["status"], "dispatched")

        self.assertEqual(len(self.sent_messages), 1)
        self.assertEqual(self.sent_messages[0][0], 99887766)
        self.assertIn("Hello from external AI agent", self.sent_messages[0][1])

    async def test_gateway_server_token_streaming_delivery(self):
        """Tokens pushed to /stream are buffered and edited via TelegramStreamSession."""
        self.app._start_gateway_server()
        token = self.app.config_manager.gateway_token
        port = self.app.gateway_port
        headers = {
            "Host": f"127.0.0.1:{port}",
            "Authorization": f"Bearer {token}",
        }

        bridge_cfg = {
            "id": "stream_bridge",
            "name": "Stream Bridge",
            "bot_token": "987654321:MOCK_TOKEN_INTEGRATION_TEST_S3",
            "enabled": True,
        }
        bridge = TelegramBridgeCore(self.app.config_manager, bridge_config=bridge_cfg)

        async def mock_send_return_id(chat_id, text):
            self.msg_id_counter += 1
            self.sent_messages.append((chat_id, text))
            return self.msg_id_counter

        async def mock_edit(chat_id, msg_id, text):
            self.edited_messages.append((chat_id, msg_id, text))
            return True, None

        bridge.send_telegram_message_return_id = mock_send_return_id
        bridge.edit_telegram_message = mock_edit

        current_loop = asyncio.get_running_loop()
        self.app.gateway_server.register_bridge_handler(
            bridge_id="stream_bridge",
            outbox_handler=bridge.dispatch_gateway_outbox,
            stream_handler=bridge.dispatch_gateway_stream,
            loop=current_loop,
            allowed_chat_ids_provider=lambda: {99887766},
        )

        base_url = f"http://127.0.0.1:{port}"

        async with aiohttp.ClientSession() as session:
            # 1. Push first token chunk
            p1 = {"chat_id": 99887766, "chunk": "Token chunk 1 " * 12, "is_final": False}
            async with session.post(f"{base_url}/api/v1/bridges/stream_bridge/stream", json=p1, headers=headers) as r1:
                self.assertEqual(r1.status, 200)

            # Must have created initial frame
            self.assertEqual(len(self.sent_messages), 1)
            self.assertIn(" ▍", self.sent_messages[0][1])

            # 2. Push final chunk
            p2 = {"chat_id": 99887766, "chunk": "final complete.", "is_final": True}
            async with session.post(f"{base_url}/api/v1/bridges/stream_bridge/stream", json=p2, headers=headers) as r2:
                self.assertEqual(r2.status, 200)

            # Final frame was edited, cursor removed
            self.assertEqual(len(self.edited_messages), 1)
            self.assertFalse(self.edited_messages[0][2].endswith(" ▍"))
            self.assertIn("final complete.", self.edited_messages[0][2])


if __name__ == "__main__":
    unittest.main()
