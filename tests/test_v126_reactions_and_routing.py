import asyncio
import sys
from pathlib import Path
import unittest
from unittest.mock import AsyncMock, MagicMock, patch

ROOT_DIR = Path(__file__).resolve().parent.parent
if str(ROOT_DIR) not in sys.path:
    sys.path.insert(0, str(ROOT_DIR))

from src.bridge_core import REACTION_EMOJIS, TelegramBridgeCore
from src.services.userbot_watcher import UserbotWatcher


class TestReactionsAndRoutingV126(unittest.TestCase):
    def test_reaction_emojis_set(self):
        self.assertIn("👍", REACTION_EMOJIS)
        self.assertIn("❤️", REACTION_EMOJIS)
        self.assertIn("❤", REACTION_EMOJIS)
        self.assertIn("🔥", REACTION_EMOJIS)
        self.assertNotIn("Привет", REACTION_EMOJIS)

    def test_userbot_send_reaction_async(self):
        async def _test():
            mock_config = MagicMock()
            mock_config.get_watched_targets.return_value = [
                {"name": "Алексей Маркетинг", "chat_id": 222222222, "username": "alex_partner"}
            ]
            mock_config.is_encryption_available = False

            watcher = UserbotWatcher(mock_config)
            watcher._running = True
            watcher.status = "ACTIVE"
            watcher.client = MagicMock()
            watcher.client.is_connected = True
            watcher.client.send_reaction = AsyncMock(return_value=True)

            # 1. Send reaction to matched contact name
            ok = await watcher._send_reaction_async("Алексей Маркетинг", 12345, "👍")
            self.assertTrue(ok)
            watcher.client.send_reaction.assert_awaited_once_with(
                chat_id=222222222, message_id=12345, emoji="👍"
            )

            # 2. Send reaction with explicit chat_id
            watcher.client.send_reaction.reset_mock()
            ok = await watcher._send_reaction_async(222222222, 12346, "❤️")
            self.assertTrue(ok)
            watcher.client.send_reaction.assert_awaited_once_with(
                chat_id=222222222, message_id=12346, emoji="❤️"
            )

        asyncio.run(_test())

    def test_anti_self_target_outbox_draft_and_callback(self):
        async def _test():
            mock_config = MagicMock()
            mock_config.allowed_user_id = 111111111
            mock_config.allowed_user_ids = {111111111}
            mock_config.get_watched_targets.return_value = [
                {"name": "Алексей Маркетинг", "chat_id": 222222222}
            ]

            bridge_cfg = {
                "id": "jarvis",
                "name": "Jarvis",
                "bot_token": "TEST:TOKEN",
                "conversation_id": "test_conv",
                "outbox_dir": str(ROOT_DIR / "outbox_test")
            }
            bridge = TelegramBridgeCore(
                config_manager=mock_config,
                bridge_config=bridge_cfg
            )

            mock_watcher = MagicMock()
            mock_watcher.send_reaction_threadsafe = MagicMock()
            mock_watcher.send_user_message_threadsafe = MagicMock()
            bridge.userbot_watcher = mock_watcher

            # Store last watched msg id for partner
            bridge._last_watched_msg_id[222222222] = 999
            bridge._last_watched_msg_id["Алексей Маркетинг"] = 999

            # Simulate Outbox JSON where chat_id is Admin ID (as string "111111111")
            outbox_json = {
                "chat_id": "111111111",  # Admin chat id in Jarvis outbox!
                "target": "userbot",
                "target_user": "Алексей Маркетинг",
                "recipient_chat_id": 222222222,
                "options": ["👍", "Как ответит — сразу дам знать."]
            }

            # Verify target resolution logic with string chat_id
            target_chat_id = (
                outbox_json.get("recipient_chat_id")
                or outbox_json.get("target_chat_id")
                or outbox_json.get("peer_id")
            )
            raw_cid = outbox_json.get("chat_id")
            if not target_chat_id and raw_cid:
                owner_ids_str = {
                    str(uid).strip()
                    for uid in ([mock_config.allowed_user_id] + list(getattr(mock_config, "allowed_user_ids", None) or []))
                    if uid is not None and str(uid).strip()
                }
                if str(raw_cid).strip() not in owner_ids_str:
                    target_chat_id = raw_cid

            self.assertEqual(target_chat_id, 222222222)

            draft_id = "test_draft_1"
            async with bridge._drafts_lock:
                bridge._pending_drafts[draft_id] = {
                    "target_user": "Алексей Маркетинг",
                    "target_chat_id": target_chat_id,
                    "recipient_chat_id": target_chat_id,
                    "chat_id": target_chat_id,
                    "reply_to_message_id": 999,
                    "options": ["👍", "Как ответит — сразу дам знать."],
                    "text": "👍"
                }

            bridge.answer_callback_query = AsyncMock()
            bridge.send_telegram_message = AsyncMock()
            bridge.edit_message_reply_markup = AsyncMock()

            # User clicks Option 1: "👍" (reaction)
            await bridge.handle_callback_query({
                "id": "cb_1",
                "from": {"id": 111111111},
                "message": {"message_id": 501, "chat": {"id": 111111111}},
                "data": f"w_opt:{draft_id}:0"
            })

            # Must call send_reaction_threadsafe with recipient=222222222, reply_to=999, emoji="👍"
            mock_watcher.send_reaction_threadsafe.assert_called_once_with(222222222, 999, "👍")
            # Must NOT call send_user_message_threadsafe
            mock_watcher.send_user_message_threadsafe.assert_not_called()

            # User confirmation must mention reaction
            bridge.send_telegram_message.assert_awaited()
            sent_text = bridge.send_telegram_message.call_args[0][1]
            self.assertIn("Реакция 👍 установлена", sent_text)

        asyncio.run(_test())

    def test_anti_self_target_fallback_to_target_user(self):
        """Even if recipient_chat_id is missing or string admin ID, it falls back to target_user."""
        async def _test():
            mock_config = MagicMock()
            mock_config.allowed_user_id = 111111111
            mock_config.allowed_user_ids = {111111111}

            bridge_cfg = {
                "id": "jarvis",
                "name": "Jarvis",
                "bot_token": "TEST:TOKEN",
                "conversation_id": "test_conv",
                "outbox_dir": str(ROOT_DIR / "outbox_test")
            }
            bridge = TelegramBridgeCore(
                config_manager=mock_config,
                bridge_config=bridge_cfg
            )

            mock_watcher = MagicMock()
            mock_watcher.send_user_message_threadsafe = MagicMock()
            bridge.userbot_watcher = mock_watcher

            draft_id = "test_draft_2"
            async with bridge._drafts_lock:
                bridge._pending_drafts[draft_id] = {
                    "target_user": "Алексей Маркетинг",
                    "target_chat_id": "111111111",  # corrupted string admin id
                    "recipient_chat_id": "111111111",  # corrupted string admin id
                    "chat_id": "111111111",
                    "reply_to_message_id": None,
                    "options": ["Ок, на связи!"],
                    "text": "Ок, на связи!"
                }

            bridge.answer_callback_query = AsyncMock()
            bridge.send_telegram_message = AsyncMock()
            bridge.edit_message_reply_markup = AsyncMock()

            # Click option 0
            await bridge.handle_callback_query({
                "id": "cb_2",
                "from": {"id": 111111111},
                "message": {"message_id": 502, "chat": {"id": 111111111}},
                "data": f"w_opt:{draft_id}:0"
            })

            # Guard must protect from sending to admin: recipient must be "Алексей Маркетинг"
            mock_watcher.send_user_message_threadsafe.assert_called_once_with(
                "Алексей Маркетинг", "Ок, на связи!"
            )

        asyncio.run(_test())


if __name__ == "__main__":
    unittest.main()
