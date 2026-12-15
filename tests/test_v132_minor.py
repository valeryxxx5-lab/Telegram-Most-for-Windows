"""
Regression Test Suite for Telegram Most for Windows v1.3.2
Covers WEAKNESS_SCAN items: W4 (DifferenceTooLong & PERSISTENT_TIMESTAMP_INVALID catch-up),
W8 (adaptive typing delay), R4 (@-prefixed self-target aliases), and W5 (FloodWait inside _resolve_recipient).
"""

import asyncio
import datetime
import tempfile
import unittest
from pathlib import Path
from unittest.mock import AsyncMock, MagicMock, patch

from pyrogram.errors import FloodWait
from pyrogram.raw import types as raw_types

from src.bridge_core import TelegramBridgeCore
from src.services.userbot_watcher import UserbotWatcher


class _DummyConfigManager:
    def __init__(self, base_dir: Path, owner_id: int = 111111111, userbot_cfg=None):
        self.base_dir = base_dir
        self.allowed_user_id = owner_id
        self.allowed_user_ids = [owner_id]
        self.outbox_dir = base_dir / "outbox"
        self.outbox_dir.mkdir(parents=True, exist_ok=True)
        self.logs_dir = base_dir / "logs"
        self.logs_dir.mkdir(parents=True, exist_ok=True)
        self.active_conversation_id = "conv-1"
        self.bot_token = "123456:TESTTOKEN"
        self.gateway_port = 41782
        self._userbot_cfg = userbot_cfg if userbot_cfg is not None else {}

    def get(self, key, default=None):
        if key == "userbot":
            return self._userbot_cfg
        return default

    def get_bridges(self):
        return []

    def get_watched_targets(self):
        return [{"chat_id": 222222222, "name": "Алексей Маркетинг", "username": "alex_mkt"}]


def _make_hist_msg(msg_id: int, ts_epoch: float, outgoing: bool = False, text: str = "Привет"):
    msg = MagicMock()
    msg.id = msg_id
    msg.message_id = msg_id
    msg.outgoing = outgoing
    msg.text = text
    msg.date = datetime.datetime.fromtimestamp(ts_epoch)
    return msg


class TestV132Minor(unittest.IsolatedAsyncioTestCase):

    async def asyncSetUp(self):
        self.temp_dir = tempfile.TemporaryDirectory()
        self.base_path = Path(self.temp_dir.name)
        self.cfg = _DummyConfigManager(self.base_path, owner_id=111111111)

    async def asyncTearDown(self):
        self.temp_dir.cleanup()

    def _make_cb(self, cb_id: str, user_id: int, data: str, msg_id: int = 999):
        return {
            "id": cb_id,
            "from": {"id": user_id},
            "message": {
                "message_id": msg_id,
                "chat": {"id": user_id},
            },
            "data": data,
        }

    # --- W4: DifferenceTooLong & PERSISTENT_TIMESTAMP_INVALID recovery ---

    async def test_w4_difference_too_long_triggers_history_catchup(self):
        """W4: DifferenceTooLong invokes _catch_up_missed_messages(max_per_chat=100) and delivers missed msgs."""
        watcher = UserbotWatcher(self.cfg)
        watcher._sync_lock = asyncio.Lock()
        watcher.last_pts = 90000
        watcher.last_date = 1730000000
        watcher._last_seen_msg_id[222222222] = 500

        m501 = _make_hist_msg(501, 1730005000.0, text="Первое пропущенное")
        m502 = _make_hist_msg(502, 1730005010.0, text="Второе пропущенное")
        m500 = _make_hist_msg(500, 1730004900.0, text="Уже прочитано")

        async def _fake_history(chat_id, limit=20):
            self.assertEqual(chat_id, 222222222)
            self.assertEqual(limit, 100)
            for m in (m502, m501, m500):
                yield m

        client_mock = MagicMock()
        diff_too_long = raw_types.updates.DifferenceTooLong(pts=95000)
        diff_empty = raw_types.updates.DifferenceEmpty(date=1730006000, seq=25)
        client_mock.invoke = AsyncMock(side_effect=[diff_too_long, diff_empty])
        client_mock.get_chat_history = _fake_history
        watcher.client = client_mock

        delivered = []

        async def _msg_handler(cli, msg):
            delivered.append(msg.id)

        await watcher._sync_difference(_msg_handler)

        self.assertEqual(watcher.last_pts, 95000)
        self.assertEqual(watcher.last_date, 1730006000)
        self.assertEqual(delivered, [501, 502])

    async def test_w4_persistent_timestamp_invalid_resets_state_and_catches_up(self):
        """W4: PERSISTENT_TIMESTAMP_INVALID triggers GetState reset and history catch-up."""
        watcher = UserbotWatcher(self.cfg)
        watcher._sync_lock = asyncio.Lock()
        watcher.last_pts = 128547
        watcher.last_date = 1730000000
        watcher._last_seen_msg_id[222222222] = 10

        m11 = _make_hist_msg(11, 1730010000.0, text="После долгого сна")

        async def _fake_history(chat_id, limit=20):
            self.assertEqual(limit, 100)
            yield m11

        state_obj = raw_types.updates.State(pts=130000, qts=0, date=1730010500, seq=1, unread_count=0)
        client_mock = MagicMock()
        client_mock.invoke = AsyncMock(
            side_effect=[
                Exception('Telegram says: [400 PERSISTENT_TIMESTAMP_INVALID] - The persistent timestamp is invalid (caused by "updates.GetDifference")'),
                state_obj,
            ]
        )
        client_mock.get_chat_history = _fake_history
        watcher.client = client_mock

        delivered = []

        async def _msg_handler(cli, msg):
            delivered.append(msg.id)

        await watcher._sync_difference(_msg_handler)

        self.assertEqual(watcher.last_pts, 130000)
        self.assertEqual(watcher.last_date, 1730010500)
        self.assertEqual(delivered, [11])

    async def test_w4_catch_up_respects_watermark_dedup_and_floodwait(self):
        """W4: Catch-up skips seen messages, stops at watermark, and stops cleanly on FloodWait > 10s."""
        cfg = MagicMock()
        cfg.base_dir = self.base_path
        cfg.get.return_value = {}
        cfg.get_watched_targets.return_value = [
            {"chat_id": 1001, "name": "Chat 1"},
            {"chat_id": 1002, "name": "Chat 2"},
            {"chat_id": 1003, "name": "Chat 3"},
        ]
        watcher = UserbotWatcher(cfg)
        watcher._last_seen_msg_id[1001] = 50
        watcher._seen_messages.append((1001, 51))

        m52 = _make_hist_msg(52, 1730020000.0)
        m51_seen = _make_hist_msg(51, 1730019990.0)
        m50_wm = _make_hist_msg(50, 1730019980.0)

        visited_chats = []

        async def _fake_history(chat_id, limit=50):
            visited_chats.append(chat_id)
            if chat_id == 1001:
                for m in (m52, m51_seen, m50_wm):
                    yield m
            elif chat_id == 1002:
                raise FloodWait(value=30)
            else:
                yield _make_hist_msg(99, 1730020010.0)

        client_mock = MagicMock()
        client_mock.get_chat_history = _fake_history
        watcher.client = client_mock

        delivered = []

        async def _msg_handler(cli, msg):
            delivered.append((msg.id))

        await watcher._catch_up_missed_messages(_msg_handler, 1730019000.0, max_per_chat=50)

        self.assertEqual(delivered, [52])
        self.assertEqual(visited_chats, [1001, 1002])  # 1003 skipped after FloodWait(30)

    # --- W8: Adaptive typing delay ---

    async def test_w8_adaptive_typing_delay_scaling(self):
        """W8: Typing delay scales with text length and caps at max_delay (default 1.5s)."""
        watcher = UserbotWatcher(self.cfg)

        self.assertEqual(watcher._compute_typing_delay("Ок"), 0.3)
        self.assertEqual(watcher._compute_typing_delay("x" * 15), 0.3)
        self.assertEqual(watcher._compute_typing_delay("x" * 80), 0.8)
        self.assertEqual(watcher._compute_typing_delay("x" * 500), 1.5)

        cfg_disabled = _DummyConfigManager(self.base_path, userbot_cfg={"typing_delay_enabled": False})
        watcher_disabled = UserbotWatcher(cfg_disabled)
        self.assertEqual(watcher_disabled._compute_typing_delay("Длинное сообщение"), 0.0)

        watcher.set_status("ACTIVE")
        watcher.client = MagicMock()
        watcher.client.send_chat_action = AsyncMock()
        fake_msg = MagicMock()
        fake_msg.id = 777
        fake_msg.chat = MagicMock(id=222222222)
        watcher.client.send_message = AsyncMock(return_value=fake_msg)

        with patch("src.services.userbot_watcher.asyncio.sleep", new_callable=AsyncMock) as mock_sleep:
            res = await watcher._send_user_message_async(222222222, "Ок")
            self.assertEqual(res, 777)
            mock_sleep.assert_called_once_with(0.3)

    # --- R4: @-prefixed self-target aliases ---

    async def test_r4_self_target_aliases_with_at_prefix_blocked(self):
        """R4: Both UserbotWatcher and TelegramBridgeCore block '@me', '@self', '@избранное', and '@'."""
        watcher = UserbotWatcher(self.cfg)
        for bad_target in ("@me", "@self", "@Saved Messages", "@избранное", "@", "  @ME  ", "@111111111", "@ me"):
            self.assertTrue(watcher._is_self_target(bad_target), f"Expected blocked: {bad_target}")
        self.assertFalse(watcher._is_self_target("@alex_mkt"))

        bridge = TelegramBridgeCore(self.cfg)
        bridge.answer_callback_query = AsyncMock()
        bridge.send_telegram_message = AsyncMock()
        bridge.userbot_watcher = MagicMock()

        bridge._pending_drafts["d_opt"] = {
            "options": ["Тест"],
            "target_user": "@me",
            "recipient_chat_id": "@self",
            "chat_id": 111111111,
            "message_id": 500,
        }
        await bridge.handle_callback_query(self._make_cb("cb_opt", 111111111, "w_opt:d_opt:0", 500))
        self.assertIn("d_opt", bridge._pending_drafts)
        self.assertFalse(bridge._pending_drafts["d_opt"].get("in_flight"))
        bridge.userbot_watcher.send_user_message_threadsafe.assert_not_called()

        bridge._pending_drafts["d_send"] = {
            "text": "Тест w_send",
            "target_user": "@me",
            "recipient_chat_id": "@me",
            "chat_id": 111111111,
            "message_id": 501,
        }
        await bridge.handle_callback_query(self._make_cb("cb_send", 111111111, "w_send:d_send", 501))
        self.assertIn("d_send", bridge._pending_drafts)
        self.assertFalse(bridge._pending_drafts["d_send"].get("in_flight"))
        bridge.userbot_watcher.send_user_message_threadsafe.assert_not_called()

    # --- W5: FloodWait during _resolve_recipient ---

    async def test_w5_floodwait_in_resolve_recipient_no_unbound_local(self):
        """W5: FloodWait inside _resolve_recipient does not raise UnboundLocalError and records FLOOD_WAIT."""
        watcher = UserbotWatcher(self.cfg)
        watcher.set_status("ACTIVE")
        watcher.client = MagicMock()
        watcher._resolve_recipient = AsyncMock(side_effect=FloodWait(value=5))

        res_msg = await watcher._send_user_message_async("@alex_mkt", "Привет")
        self.assertIsNone(res_msg)
        self.assertEqual(watcher.get_last_send_error()[0], "FLOOD_WAIT")

        res_react = await watcher._send_reaction_async("@alex_mkt", 100, "👍")
        self.assertFalse(res_react)
        self.assertEqual(watcher.get_last_send_error()[0], "FLOOD_WAIT")


if __name__ == "__main__":
    unittest.main()
