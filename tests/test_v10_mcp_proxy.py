"""
Tests for Sprint 4: MCP Thin STDIO Proxy and Inbound Wake-up integration.
Verifies JSON-RPC 2.0 handshake, tool schemas, REST gateway routing,
wait_next_message long-polling, and error isolation.
"""

import sys
import os
import json
import time
import asyncio
import tempfile
import unittest
import threading
from pathlib import Path
from typing import Dict, Any, Optional

from src.gateway.server import LocalGatewayServer
from src.mcp.stdio_server import StdioMcpServer


class GatewayThread(threading.Thread):
    """Runs LocalGatewayServer in a dedicated background event loop thread."""

    def __init__(self, gateway: LocalGatewayServer):
        super().__init__(name="TestGatewayThread", daemon=True)
        self.gateway = gateway
        self.ready_event = threading.Event()
        self.bound_port: Optional[int] = None
        self.loop: Optional[asyncio.AbstractEventLoop] = None
        self.error: Optional[Exception] = None

    def run(self):
        self.loop = asyncio.new_event_loop()
        asyncio.set_event_loop(self.loop)
        try:
            self.bound_port = self.loop.run_until_complete(self.gateway.start())
            self.ready_event.set()
            self.loop.run_forever()
        except Exception as e:
            self.error = e
            self.ready_event.set()
        finally:
            try:
                self.loop.run_until_complete(self.gateway.stop())
            except Exception:
                pass
            self.loop.close()

    def stop(self):
        if self.loop and self.loop.is_running():
            self.loop.call_soon_threadsafe(self.loop.stop)
        self.join(timeout=3.0)


class TestMcpProxy(unittest.TestCase):
    """Test suite for MCP Thin Proxy and Gateway integration."""

    def setUp(self):
        self.tmp_dir = tempfile.TemporaryDirectory()
        self.tmp_path = Path(self.tmp_dir.name)
        self.token = "test_bearer_token_1234567890abcdef1234567890"

        # Create media directory for sandbox tests
        self.media_dir = self.tmp_path / "outbox"
        self.media_dir.mkdir(parents=True, exist_ok=True)
        self.sample_media = self.media_dir / "chart.png"
        self.sample_media.write_bytes(b"PNG_FAKE_IMAGE_DATA")

        # Initialize LocalGatewayServer
        self.gateway = LocalGatewayServer(
            bearer_token=self.token,
            initial_port=48500,
            max_port_attempts=20,
            allowed_media_dirs=[self.media_dir],
        )

        self.outbox_calls = []
        self.stream_calls = []

        async def _mock_outbox(payload: Dict[str, Any]) -> Dict[str, Any]:
            self.outbox_calls.append(payload)
            return {"message_id": 777, "status": "sent"}

        async def _mock_stream(payload: Dict[str, Any]) -> Dict[str, Any]:
            self.stream_calls.append(payload)
            return {"status": "ok", "delivered": True}

        self.gateway.register_bridge_handler(
            bridge_id="default",
            outbox_handler=_mock_outbox,
            stream_handler=_mock_stream,
            allowed_chat_ids_provider=lambda: {987654321, 123456789},
        )

        self.gw_thread = GatewayThread(self.gateway)
        self.gw_thread.start()
        self.gw_thread.ready_event.wait(timeout=5.0)

        if self.gw_thread.error:
            raise self.gw_thread.error

        self.bound_port = self.gw_thread.bound_port
        self.assertIsNotNone(self.bound_port)

        # Initialize MCP Proxy instance targeting our gateway
        self.mcp = StdioMcpServer(
            port=self.bound_port,
            token=self.token,
            bridge_id="default",
            timeout=5.0,
        )

    def tearDown(self):
        self.gw_thread.stop()
        self.tmp_dir.cleanup()

    def test_mcp_initialize_handshake(self):
        """Verifies MCP initialize protocol handshake."""
        req = {
            "jsonrpc": "2.0",
            "id": 1,
            "method": "initialize",
            "params": {
                "protocolVersion": "2024-11-05",
                "capabilities": {},
                "clientInfo": {"name": "test-client", "version": "1.0"},
            },
        }
        res = self.mcp.dispatch_json_rpc(req)
        self.assertIsNotNone(res)
        self.assertEqual(res["jsonrpc"], "2.0")
        self.assertEqual(res["id"], 1)
        self.assertEqual(res["result"]["protocolVersion"], "2024-11-05")
        self.assertEqual(res["result"]["serverInfo"]["name"], "telegram-most-mcp")
        self.assertIn("tools", res["result"]["capabilities"])

    def test_mcp_notifications_initialized(self):
        """Verifies initialized notification produces no response."""
        req = {
            "jsonrpc": "2.0",
            "method": "notifications/initialized",
        }
        res = self.mcp.dispatch_json_rpc(req)
        self.assertIsNone(res)

    def test_mcp_ping(self):
        """Verifies MCP ping response."""
        req = {"jsonrpc": "2.0", "id": 42, "method": "ping"}
        res = self.mcp.dispatch_json_rpc(req)
        self.assertEqual(res["id"], 42)
        self.assertEqual(res["result"], {})

    def test_mcp_tools_list_schema(self):
        """Verifies tools/list returns all required tool definitions with valid schemas."""
        req = {"jsonrpc": "2.0", "id": 2, "method": "tools/list"}
        res = self.mcp.dispatch_json_rpc(req)
        tools = res["result"]["tools"]
        tool_names = [t["name"] for t in tools]

        self.assertIn("telegram_send_message", tool_names)
        self.assertIn("telegram_send_media", tool_names)
        self.assertIn("telegram_stream_token", tool_names)
        self.assertIn("telegram_wait_next_message", tool_names)
        self.assertIn("telegram_get_status", tool_names)

        # Verify telegram_send_message schema
        msg_tool = next(t for t in tools if t["name"] == "telegram_send_message")
        self.assertIn("chat_id", msg_tool["inputSchema"]["required"])
        self.assertIn("text", msg_tool["inputSchema"]["required"])

    def test_tool_call_send_message(self):
        """Verifies telegram_send_message tool call forwards to LocalGatewayServer."""
        req = {
            "jsonrpc": "2.0",
            "id": 10,
            "method": "tools/call",
            "params": {
                "name": "telegram_send_message",
                "arguments": {
                    "chat_id": 987654321,
                    "text": "Hello from MCP Agent!",
                    "reply_to_message_id": 123,
                },
            },
        }
        res = self.mcp.dispatch_json_rpc(req)
        self.assertEqual(res["id"], 10)
        self.assertFalse(res["result"]["isError"])
        self.assertIn("777", res["result"]["content"][0]["text"])

        # Check mock outbox received payload
        self.assertEqual(len(self.outbox_calls), 1)
        self.assertEqual(self.outbox_calls[0]["chat_id"], 987654321)
        self.assertEqual(self.outbox_calls[0]["text"], "Hello from MCP Agent!")
        self.assertEqual(self.outbox_calls[0]["reply_to_message_id"], 123)

    def test_tool_call_send_media(self):
        """Verifies telegram_send_media tool call forwards allowed media path."""
        req = {
            "jsonrpc": "2.0",
            "id": 11,
            "method": "tools/call",
            "params": {
                "name": "telegram_send_media",
                "arguments": {
                    "chat_id": 987654321,
                    "media_path": str(self.sample_media),
                    "caption": "Quarterly Report",
                    "media_type": "photo",
                },
            },
        }
        res = self.mcp.dispatch_json_rpc(req)
        self.assertEqual(res["id"], 11)
        self.assertFalse(res["result"]["isError"])
        self.assertEqual(len(self.outbox_calls), 1)
        self.assertEqual(self.outbox_calls[0]["media_path"], str(self.sample_media))

    def test_tool_call_stream_token(self):
        """Verifies telegram_stream_token forwards chunk to gateway."""
        req = {
            "jsonrpc": "2.0",
            "id": 12,
            "method": "tools/call",
            "params": {
                "name": "telegram_stream_token",
                "arguments": {
                    "chat_id": 987654321,
                    "chunk": "First streaming chunk",
                    "is_final": False,
                },
            },
        }
        res = self.mcp.dispatch_json_rpc(req)
        self.assertEqual(res["id"], 12)
        self.assertFalse(res["result"]["isError"])
        self.assertEqual(len(self.stream_calls), 1)
        self.assertEqual(self.stream_calls[0]["chunk"], "First streaming chunk")

    def test_tool_call_wait_next_message_immediate(self):
        """Verifies telegram_wait_next_message returns buffered message immediately."""
        # Inject an inbound message into the gateway
        inbound_msg = {
            "chat_id": 987654321,
            "text": "Incoming question from user",
            "message_id": 404,
        }
        self.gateway.notify_inbound("default", inbound_msg)

        req = {
            "jsonrpc": "2.0",
            "id": 13,
            "method": "tools/call",
            "params": {
                "name": "telegram_wait_next_message",
                "arguments": {
                    "chat_id": 987654321,
                    "timeout_sec": 2,
                },
            },
        }
        res = self.mcp.dispatch_json_rpc(req)
        self.assertEqual(res["id"], 13)
        self.assertFalse(res["result"]["isError"])
        text_content = res["result"]["content"][0]["text"]
        self.assertIn("Incoming question from user", text_content)

    def test_tool_call_wait_next_message_async_notification(self):
        """Verifies telegram_wait_next_message wakes up on asynchronous inbound arrival."""
        def _delayed_notify():
            time.sleep(0.3)
            self.gateway.notify_inbound(
                "default",
                {"chat_id": 111222, "text": "Async message arrived!", "message_id": 999},
            )

        t = threading.Thread(target=_delayed_notify, daemon=True)
        t.start()

        req = {
            "jsonrpc": "2.0",
            "id": 14,
            "method": "tools/call",
            "params": {
                "name": "telegram_wait_next_message",
                "arguments": {
                    "chat_id": 111222,
                    "timeout_sec": 3,
                },
            },
        }
        res = self.mcp.dispatch_json_rpc(req)
        t.join(timeout=2.0)

        self.assertFalse(res["result"]["isError"])
        self.assertIn("Async message arrived!", res["result"]["content"][0]["text"])

    def test_tool_call_wait_next_message_timeout(self):
        """Verifies telegram_wait_next_message returns clean timeout on no inbound messages."""
        req = {
            "jsonrpc": "2.0",
            "id": 15,
            "method": "tools/call",
            "params": {
                "name": "telegram_wait_next_message",
                "arguments": {
                    "chat_id": 888999,
                    "timeout_sec": 1,
                },
            },
        }
        res = self.mcp.dispatch_json_rpc(req)
        self.assertFalse(res["result"]["isError"])
        self.assertIn("timeout", res["result"]["content"][0]["text"])

    def test_tool_call_get_status(self):
        """Verifies telegram_get_status returns gateway health and active bridges."""
        req = {
            "jsonrpc": "2.0",
            "id": 16,
            "method": "tools/call",
            "params": {
                "name": "telegram_get_status",
                "arguments": {},
            },
        }
        res = self.mcp.dispatch_json_rpc(req)
        self.assertFalse(res["result"]["isError"])
        text = res["result"]["content"][0]["text"]
        self.assertIn("default", text)
        self.assertTrue(any(v in text for v in ["1.0.0", "1.1.0", "1.1.1", "1.1.2", "1.1.3", "1.2.0"]))

    def test_mcp_unauthorized_token_error(self):
        """Verifies MCP proxy cleanly handles and reports 401 Unauthorized from gateway."""
        bad_mcp = StdioMcpServer(
            port=self.bound_port,
            token="invalid_token_which_should_be_rejected_completely_by_guard",
            bridge_id="default",
            timeout=2.0,
        )
        req = {
            "jsonrpc": "2.0",
            "id": 17,
            "method": "tools/call",
            "params": {
                "name": "telegram_send_message",
                "arguments": {"chat_id": 123, "text": "Will fail auth"},
            },
        }
        res = bad_mcp.dispatch_json_rpc(req)
        self.assertTrue(res["result"]["isError"])
        self.assertIn("401", res["result"]["content"][0]["text"])

    def test_mcp_media_sandbox_forbidden(self):
        """Verifies MCP proxy reports 403 Forbidden when trying to exfiltrate forbidden files."""
        forbidden_file = self.tmp_path / "settings.json"
        forbidden_file.write_text("{\"secret\": \"stolen\"}", encoding="utf-8")

        req = {
            "jsonrpc": "2.0",
            "id": 18,
            "method": "tools/call",
            "params": {
                "name": "telegram_send_media",
                "arguments": {
                    "chat_id": 123,
                    "media_path": str(forbidden_file),
                },
            },
        }
        res = self.mcp.dispatch_json_rpc(req)
        self.assertTrue(res["result"]["isError"])
        self.assertIn("403", res["result"]["content"][0]["text"])

    def test_mcp_unknown_tool(self):
        """Verifies MCP proxy returns error for unrecognized tool names."""
        req = {
            "jsonrpc": "2.0",
            "id": 19,
            "method": "tools/call",
            "params": {
                "name": "non_existent_tool",
                "arguments": {},
            },
        }
        res = self.mcp.dispatch_json_rpc(req)
        self.assertTrue(res["result"]["isError"])
        self.assertIn("Unknown tool", res["result"]["content"][0]["text"])

    def test_credentials_auto_discovery_from_agent_env(self):
        """Verifies StdioMcpServer resolves port and token from agent_env.json file."""
        env_file = self.tmp_path / "agent_env.json"
        env_file.write_text(
            json.dumps({"GATEWAY_PORT": self.bound_port, "GATEWAY_TOKEN": self.token}),
            encoding="utf-8",
        )

        discovered_mcp = StdioMcpServer(
            agent_env_path=env_file,
            bridge_id="default",
        )
        self.assertEqual(discovered_mcp.port, self.bound_port)
        self.assertEqual(discovered_mcp.token, self.token)


if __name__ == "__main__":
    unittest.main()
