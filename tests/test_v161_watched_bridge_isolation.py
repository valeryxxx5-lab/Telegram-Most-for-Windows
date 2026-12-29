"""
Tests for v1.6.1: per-bridge conversation isolation in watched-chat routing
and Antigravity topic creation/binding.
"""

import tempfile
import unittest
from unittest.mock import AsyncMock

from src.bridge_core import TelegramBridgeCore
from src.config_manager import ConfigManager


class TestV161WatchedBridgeIsolation(unittest.IsolatedAsyncioTestCase):
    def setUp(self):
        self._tmp = tempfile.TemporaryDirectory()
        self.cfg = ConfigManager(custom_base_dir=self._tmp.name)
        self.cfg._config["allowed_user_id"] = 100200300
        self.cfg._config["active_conversation_id"] = "global-tmost-uuid"
        self.cfg._config["conversation_id"] = "global-tmost-uuid"
        self.cfg._config["bridges"] = [
            {
                "id": "jarvis",
                "name": "Jarvis",
                "enabled": True,
                "bot_token": "123456:TEST_JARVIS",
                "backend_type": "antigravity",
                "conversation_id": "jarvis-proj-uuid",
                "outbox_dir": f"{self._tmp.name}/out_jarvis",
            },
            {
                "id": "empty_ag",
                "name": "EmptyAG",
                "enabled": True,
                "bot_token": "123456:TEST_EMPTY_AG",
                "backend_type": "antigravity",
                "conversation_id": "",
                "outbox_dir": f"{self._tmp.name}/out_empty",
            },
            {
                "id": "nexus",
                "name": "AI Nexus",
                "enabled": True,
                "bot_token": "123456:TEST_NEXUS",
                "backend_type": "hermes",
                "conversation_id": "local-hermes-session-123",
                "outbox_dir": f"{self._tmp.name}/out_nexus",
                "thread_routes": {},
            },
        ]

    def tearDown(self):
        self._tmp.cleanup()

    def _make_bridge(self, bid: str) -> TelegramBridgeCore:
        bc = next(b for b in self.cfg._config["bridges"] if b["id"] == bid)
        br = TelegramBridgeCore(self.cfg, bridge_config=bc)
        br.send_telegram_message = AsyncMock(return_value=True)
        br.forward_to_agent = AsyncMock(return_value=True)
        br.answer_callback_query = AsyncMock(return_value=True)
        return br

    async def test_antigravity_bridge_uses_own_conversation_id_for_watched_message(self):
        br = self._make_bridge("jarvis")
        self.assertEqual(br.active_conversation_id, "jarvis-proj-uuid")
        self.assertEqual(self.cfg.active_conversation_id, "global-tmost-uuid")

        await br.on_watched_message_received(
            sender_name="Partner",
            sender_username="partner_user",
            sender_id=200001,
            text="Привет",
            chat_id=200001,
            last_msg_id=101,
        )

        br.forward_to_agent.assert_awaited_once()
        kwargs = br.forward_to_agent.await_args.kwargs
        self.assertEqual(kwargs["conversation_id"], "jarvis-proj-uuid")
        self.assertEqual(kwargs["backend_type"], "antigravity")

    async def test_antigravity_bridge_empty_conv_falls_back_to_global(self):
        br = self._make_bridge("empty_ag")
        br.conversation_id = ""
        br.active_conversation_id = ""

        await br.on_watched_message_received(
            sender_name="Partner",
            sender_username="partner",
            sender_id=555,
            text="Ping",
            chat_id=555,
        )

        br.forward_to_agent.assert_awaited_once()
        self.assertEqual(br.forward_to_agent.await_args.kwargs["conversation_id"], "global-tmost-uuid")

    async def test_hermes_bridge_never_sends_hermes_session_id_as_antigravity_conv(self):
        br = self._make_bridge("nexus")

        await br.on_watched_message_received(
            sender_name="Partner",
            sender_username="partner",
            sender_id=555,
            text="Hi",
            chat_id=555,
        )
        self.assertEqual(br.forward_to_agent.await_args.kwargs["conversation_id"], "global-tmost-uuid")

        # When an Antigravity topic route is bound, prefer that topic's conversation_id
        br._thread_routes["50025"] = {
            "backend": "antigravity",
            "hermes_profile": "",
            "conversation_id": "topic-ag-uuid",
        }
        br._last_antigravity_thread_id = 50025
        br.forward_to_agent.reset_mock()

        await br.on_watched_message_received(
            sender_name="Partner",
            sender_username="partner",
            sender_id=555,
            text="Hi again",
            chat_id=555,
        )
        self.assertEqual(br.forward_to_agent.await_args.kwargs["conversation_id"], "topic-ag-uuid")
        self.assertEqual(br.forward_to_agent.await_args.kwargs["message_thread_id"], 50025)

    async def test_tp_bind_and_tp_auto_prefer_bridge_conv_for_antigravity_bridge(self):
        br = self._make_bridge("jarvis")
        br.create_forum_topic = AsyncMock(side_effect=[(777, ""), (778, "")])
        br.edit_forum_topic = AsyncMock(return_value=(True, ""))
        br._register_telegram_menu = AsyncMock()
        br._schedule_topic_name_sync = lambda *a, **kw: None
        br._hermes_backend.list_profiles = lambda: ["default"]

        await br.handle_callback_query(
            {
                "id": "cb_bind",
                "from": {"id": 100200300},
                "message": {"message_id": 10, "chat": {"id": 100200300}, "message_thread_id": 500},
                "data": "tp_bind:antigravity",
            }
        )
        self.assertEqual(br._thread_routes["500"]["conversation_id"], "jarvis-proj-uuid")

        # Reset routes so tp_auto creates the Antigravity topic fresh
        br._thread_routes.clear()
        await br.handle_callback_query(
            {
                "id": "cb_auto",
                "from": {"id": 100200300},
                "message": {"message_id": 11, "chat": {"id": 100200300}},
                "data": "tp_auto",
            }
        )
        self.assertEqual(br._thread_routes["777"]["backend"], "antigravity")
        self.assertEqual(br._thread_routes["777"]["conversation_id"], "jarvis-proj-uuid")


if __name__ == "__main__":
    unittest.main()
