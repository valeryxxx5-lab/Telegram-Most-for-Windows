"""Tests for v1.6.5 persistent Antigravity topic & dedicated watcher_thread_id/watcher_conversation_id routing."""

import sys
import tempfile
import unittest
from pathlib import Path
from unittest.mock import AsyncMock

sys.path.insert(0, str(Path(__file__).resolve().parent.parent / "src"))

from bridge_core import TelegramBridgeCore
from config_manager import ConfigManager


class TestV165WatcherDestination(unittest.IsolatedAsyncioTestCase):
    def _make_bridge(self, tmp_dir: Path, bridge_extra: dict):
        cm = ConfigManager(custom_base_dir=str(tmp_dir))
        cm._config["allowed_user_id"] = 111222333
        cm._config["active_conversation_id"] = "global-conv"
        cm._config["conversation_id"] = "global-conv"
        base_cfg = {
            "id": "hybrid_1",
            "name": "Hermes",
            "enabled": True,
            "bot_token": "123456:TESTTOKEN",
            "backend_type": "hermes",
            "conversation_id": "hermes-sid-1",
            "outbox_dir": str(tmp_dir / "outbox"),
            "thread_routes": {
                "50010": {
                    "backend": "antigravity",
                    "hermes_profile": "",
                    "conversation_id": "jarvis-conv",
                },
                "50020": {
                    "backend": "antigravity",
                    "hermes_profile": "",
                    "conversation_id": "secretary-conv",
                },
                "50030": {
                    "backend": "hermes",
                    "hermes_profile": "",
                    "conversation_id": "hermes-sid-1",
                },
            },
        }
        base_cfg.update(bridge_extra)
        cm._config["bridges"] = [base_cfg]
        cm.save()
        br = TelegramBridgeCore(cm, base_cfg)
        return cm, br

    def test_watcher_pin_overrides_topic_order_and_last_ag_thread(self):
        with tempfile.TemporaryDirectory() as tmp:
            _cm, br = self._make_bridge(
                Path(tmp),
                {
                    "last_antigravity_thread_id": 50010,
                    "watcher_thread_id": 50020,
                    "watcher_conversation_id": "secretary-conv",
                },
            )
            tid, conv = br._resolve_watched_destination()
            self.assertEqual(tid, 50020)
            self.assertEqual(conv, "secretary-conv")

    def test_watcher_conv_id_resolves_matching_thread_id(self):
        with tempfile.TemporaryDirectory() as tmp:
            _cm, br = self._make_bridge(
                Path(tmp),
                {"watcher_conversation_id": "secretary-conv"},
            )
            tid, conv = br._resolve_watched_destination()
            self.assertEqual(tid, 50020)
            self.assertEqual(conv, "secretary-conv")

    def test_last_antigravity_thread_id_persists_across_restart(self):
        with tempfile.TemporaryDirectory() as tmp:
            cm, br = self._make_bridge(Path(tmp), {})
            br._set_last_antigravity_thread_id(50020)
            saved = cm.get_bridge_config("hybrid_1")
            self.assertEqual(saved.get("last_antigravity_thread_id"), 50020)

            # Simulate restart
            br2 = TelegramBridgeCore(cm, saved)
            self.assertEqual(br2._get_antigravity_thread_id(), 50020)
            tid, conv = br2._resolve_watched_destination()
            self.assertEqual(tid, 50020)
            self.assertEqual(conv, "secretary-conv")

    def test_watcher_thread_id_rebound_to_hermes_falls_back_safely(self):
        with tempfile.TemporaryDirectory() as tmp:
            _cm, br = self._make_bridge(
                Path(tmp),
                {
                    "watcher_thread_id": 50030,  # hermes topic!
                    "watcher_conversation_id": "secretary-conv",
                },
            )
            tid, conv = br._resolve_watched_destination()
            self.assertEqual(tid, 50020)
            self.assertEqual(conv, "secretary-conv")

    async def test_on_watched_message_routes_to_pinned_secretary_and_includes_thread_id(self):
        with tempfile.TemporaryDirectory() as tmp:
            _cm, br = self._make_bridge(
                Path(tmp),
                {
                    "watcher_thread_id": 50020,
                    "watcher_conversation_id": "secretary-conv",
                },
            )
            br.send_telegram_message = AsyncMock(return_value=True)
            br.forward_to_agent = AsyncMock(return_value=True)

            await br.on_watched_message_received(
                sender_name="Partner",
                sender_username="partner_user",
                sender_id=200001,
                text="Привет",
                chat_title="Partner",
                chat_id=200001,
            )

            br.send_telegram_message.assert_awaited_once()
            self.assertEqual(br.send_telegram_message.call_args.kwargs.get("message_thread_id"), 50020)
            br.forward_to_agent.assert_awaited_once()
            fwd_kwargs = br.forward_to_agent.call_args.kwargs
            fwd_prompt = br.forward_to_agent.call_args.args[1]
            self.assertEqual(fwd_kwargs.get("conversation_id"), "secretary-conv")
            self.assertEqual(fwd_kwargs.get("message_thread_id"), 50020)
            self.assertEqual(fwd_kwargs.get("backend_type"), "antigravity")
            self.assertIn('"message_thread_id": 50020', fwd_prompt)


if __name__ == "__main__":
    unittest.main()
