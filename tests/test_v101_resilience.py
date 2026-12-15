import os
import json
import time
import asyncio
import tempfile
import unittest
from pathlib import Path
from unittest.mock import AsyncMock, MagicMock, patch

from src.config_manager import ConfigManager
from src.bridge_core import TelegramBridgeCore, BridgeStatus
from src.streaming.telegram_stream import TelegramStreamSession


class TestV101Resilience(unittest.IsolatedAsyncioTestCase):
    """Unit tests for v1.0.1 resilience features:
    1. Zero-Friction Deep Link pairing when allowed_user_id == 0.
    2. Multi-Bridge independent persistent update cursors.
    3. Stream watchdog timeout (>90s inactivity) using time.monotonic().
    """

    async def asyncSetUp(self):
        self.test_dir = tempfile.mkdtemp()
        self.config_dir = Path(self.test_dir) / "config"
        self.config_dir.mkdir(parents=True, exist_ok=True)
        self.config_manager = ConfigManager(custom_base_dir=self.test_dir)
        self.config_manager.set("bot_token", "123456789:MOCK_TOKEN_TEST_RESILIENCE", auto_save=True)

    async def asyncTearDown(self):
        import shutil
        shutil.rmtree(self.test_dir, ignore_errors=True)

    def test_multibridge_independent_update_cursors(self):
        """Verifies that each bridge has independent persistent last_update_id storage."""
        cm = self.config_manager
        self.assertEqual(cm.get_last_update_id("bridge_a"), 0)
        self.assertEqual(cm.get_last_update_id("bridge_b"), 0)

        # Set cursors for two distinct bridges
        cm.set_last_update_id("bridge_a", 1054)
        cm.set_last_update_id("bridge_b", 9920)

        # Check in-memory / immediate retrieval
        self.assertEqual(cm.get_last_update_id("bridge_a"), 1054)
        self.assertEqual(cm.get_last_update_id("bridge_b"), 9920)

        # Verify physical update_cursors.json contents
        cursor_file = Path(self.test_dir) / "config" / "update_cursors.json"
        self.assertTrue(cursor_file.exists())
        data = json.loads(cursor_file.read_text(encoding="utf-8"))
        self.assertEqual(data.get("bridge_a"), 1054)
        self.assertEqual(data.get("bridge_b"), 9920)

        # Verify a new ConfigManager loading the same directory retrieves cursors cleanly
        cm_new = ConfigManager(custom_base_dir=self.test_dir)
        self.assertEqual(cm_new.get_last_update_id("bridge_a"), 1054)
        self.assertEqual(cm_new.get_last_update_id("bridge_b"), 9920)

    async def test_pairing_allows_long_polling_when_allowed_user_id_zero(self):
        """When allowed_user_id is 0, long_polling_loop must allow getUpdates if pairing is active."""
        self.config_manager.set("allowed_user_id", 0, auto_save=True)

        bridge = TelegramBridgeCore(
            config_manager=self.config_manager,
            bridge_config={"id": "pairing_test_bridge", "bot_token": "123456789:MOCK_TOKEN"},
        )

        # Setup mock pairing manager
        mock_pairing = MagicMock()
        mock_pairing.is_active.return_value = True
        bridge.pairing_manager = mock_pairing

        # Setup mock http client
        mock_resp = MagicMock()
        mock_resp.status_code = 200
        mock_resp.json.return_value = {
            "ok": True,
            "result": [
                {
                    "update_id": 401,
                    "message": {
                        "message_id": 1,
                        "from": {"id": 123456789, "username": "testuser"},
                        "chat": {"id": 123456789, "type": "private"},
                        "text": "/start pair_mocktoken123",
                    },
                }
            ],
        }

        mock_http = AsyncMock()
        async def mock_get(url, params=None, timeout=None):
            bridge._running = False
            return mock_resp
        mock_http.get = mock_get
        bridge._http_client = mock_http

        bridge._running = True
        await bridge.long_polling_loop()

        # Verify that getUpdates was called because pairing was active!
        self.assertEqual(bridge.status, BridgeStatus.ACTIVE)
        # Verify that update was queued
        self.assertFalse(bridge.inbound_queue.empty())
        item = await bridge.inbound_queue.get()
        self.assertEqual(item["update_id"], 401)
        # Verify cursor persisted
        self.assertEqual(self.config_manager.get_last_update_id("pairing_test_bridge"), 402)

    async def test_stale_streaming_watchdog_terminates_abandoned_sessions(self):
        """Verifies that typing_indicator_loop closes streams inactive for >90s with warning chunk."""
        self.config_manager.set("allowed_user_id", 12345, auto_save=True)
        bridge = TelegramBridgeCore(
            config_manager=self.config_manager,
            bridge_config={"id": "stream_test_bridge", "bot_token": "123456789:MOCK_TOKEN"},
        )

        sent_messages = []
        edited_messages = []

        async def mock_send(chat_id, text):
            msg_id = 777
            sent_messages.append((chat_id, text))
            return msg_id

        async def mock_edit(chat_id, msg_id, text):
            edited_messages.append((chat_id, msg_id, text))
            return True, None

        # Session 1: Stale session (>90s inactive)
        stale_sess = TelegramStreamSession(
            chat_id=101,
            send_fn=mock_send,
            edit_fn=mock_edit,
        )
        stale_sess._last_edit_ts = time.monotonic() - 100.0  # 100s ago
        stale_sess._current_msg_id = 777
        stale_sess._last_sent_text = "Processing..."
        stale_sess._buffer = "Processing..."

        # Session 2: Active session (<90s inactive)
        active_sess = TelegramStreamSession(
            chat_id=202,
            send_fn=mock_send,
            edit_fn=mock_edit,
        )
        active_sess._last_edit_ts = time.monotonic() - 5.0  # 5s ago
        active_sess._current_msg_id = 888

        bridge._stream_sessions[101] = stale_sess
        bridge._stream_sessions[202] = active_sess
        bridge._thinking_chats[101] = time.time()
        bridge._thinking_chats[202] = time.time()

        bridge._running = True
        bridge.send_chat_action = AsyncMock(return_value=True)

        task = asyncio.create_task(bridge.typing_indicator_loop())
        for _ in range(20):
            if 101 not in bridge._stream_sessions:
                break
            await asyncio.sleep(0.05)
        bridge._running = False
        task.cancel()
        try:
            await task
        except asyncio.CancelledError:
            pass

        # Stale session 101 must be removed from _stream_sessions
        self.assertNotIn(101, bridge._stream_sessions)
        self.assertNotIn(101, bridge._thinking_chats)

        # Active session 202 must remain
        self.assertIn(202, bridge._stream_sessions)

        # Stale session 101 must have received termination notice
        edited_texts = [text for cid, mid, text in edited_messages if cid == 101]
        self.assertTrue(any("Генерация прервана по таймауту" in t for t in edited_texts))


if __name__ == "__main__":
    unittest.main()
