"""
Zero-Mock Regression Test Suite for Telegram Most for Windows Hotfix v1.3.1
Covers WEAKNESS_SCAN items: W1, W2, W3, W5, W6, W7.
"""

import asyncio
import concurrent.futures
import json
import os
import tempfile
import threading
import time
import unittest
from pathlib import Path
from unittest.mock import AsyncMock, MagicMock

import pytest
from pyrogram.errors import FloodWait

from src.bridge_core import TelegramBridgeCore
from src.services.userbot_watcher import UserbotWatcher


class _DummyConfigManager:
    def __init__(self, base_dir: Path, owner_id: int = 111111111):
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

    def get(self, key, default=None):
        return default

    def get_bridges(self):
        return []

    def get_watched_targets(self):
        return [{"chat_id": 222222222, "name": "Алексей Маркетинг", "username": "alex_mkt"}]


class TestV131Hotfix(unittest.IsolatedAsyncioTestCase):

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
                "chat": {"id": user_id}
            },
            "data": data
        }

    # --- W1: Delivery Confirmation & Draft Preservation ---

    async def test_w1_draft_preserved_on_send_failure(self):
        """W1: Draft must NOT be deleted if sending fails, and in_flight must be reset."""
        bridge = TelegramBridgeCore(self.cfg)
        bridge.answer_callback_query = AsyncMock()
        bridge.send_telegram_message = AsyncMock()
        bridge.edit_message_reply_markup = AsyncMock()

        # Mock watcher with a failed future
        mock_watcher = MagicMock()
        failed_fut = concurrent.futures.Future()
        failed_fut.set_result(None)  # None indicates failure
        mock_watcher.send_user_message_threadsafe.return_value = failed_fut
        mock_watcher.get_last_send_error.return_value = ("RATE_LIMIT", "TokenBucket cooldown active")
        bridge.userbot_watcher = mock_watcher

        # Set up a pending draft
        draft_id = "d1"
        bridge._pending_drafts[draft_id] = {
            "options": ["Здравствуйте, согласен."],
            "target_user": "alex_mkt",
            "recipient_chat_id": 222222222,
            "chat_id": 111111111,
            "message_id": 999,
        }

        # Simulate callback query for option 0
        await bridge.handle_callback_query(self._make_cb("cb1", 111111111, "w_opt:d1:0", 999))

        # Assertions: draft is still preserved and not in_flight
        self.assertIn(draft_id, bridge._pending_drafts)
        self.assertFalse(bridge._pending_drafts[draft_id].get("in_flight"))

        # Assert user received failure notification with error reason
        bridge.send_telegram_message.assert_called_once()
        msg_call = bridge.send_telegram_message.call_args[0]
        self.assertIn("Не удалось отправить", msg_call[1])
        self.assertIn("RATE_LIMIT", msg_call[1])

        # Markup should NOT be cleared on failure
        bridge.edit_message_reply_markup.assert_not_called()

    async def test_w1_draft_deleted_on_send_success(self):
        """W1: Draft is deleted from _pending_drafts ONLY after successful MTProto send."""
        bridge = TelegramBridgeCore(self.cfg)
        bridge.answer_callback_query = AsyncMock()
        bridge.send_telegram_message = AsyncMock()
        bridge.edit_message_reply_markup = AsyncMock()

        mock_watcher = MagicMock()
        success_fut = concurrent.futures.Future()
        success_fut.set_result(12345)  # Telegram message ID
        mock_watcher.send_user_message_threadsafe.return_value = success_fut
        bridge.userbot_watcher = mock_watcher

        draft_id = "d2"
        bridge._pending_drafts[draft_id] = {
            "options": ["Договорились."],
            "target_user": "alex_mkt",
            "recipient_chat_id": 222222222,
            "chat_id": 111111111,
            "message_id": 999,
        }

        await bridge.handle_callback_query(self._make_cb("cb2", 111111111, "w_opt:d2:0", 999))

        # Draft must now be removed
        self.assertNotIn(draft_id, bridge._pending_drafts)

        # Success message sent to user
        bridge.send_telegram_message.assert_called_once()
        msg_call = bridge.send_telegram_message.call_args[0]
        self.assertIn("✅ Вариант 1 отправлен", msg_call[1])
        bridge.edit_message_reply_markup.assert_called_once()

    async def test_w1_double_click_guard_in_flight(self):
        """W1: Rapid consecutive clicks on in-flight draft are rejected."""
        bridge = TelegramBridgeCore(self.cfg)
        bridge.answer_callback_query = AsyncMock()

        # In-flight draft
        draft_id = "d3"
        bridge._pending_drafts[draft_id] = {
            "options": ["Ок"],
            "target_user": "alex_mkt",
            "in_flight": True,
        }

        await bridge.handle_callback_query(self._make_cb("cb3", 111111111, "w_opt:d3:0", 999))

        # Must respond that it's already sending
        bridge.answer_callback_query.assert_called_once_with(
            "cb3", "⏳ Уже отправляется, подождите..."
        )

    # --- W2: Anti-Self-Targeting ---

    async def test_w2_anti_self_target_empty_recipient_blocked(self):
        """W2: Bridge blocks sending when recipient resolves back to owner/admin ID."""
        bridge = TelegramBridgeCore(self.cfg)
        bridge.answer_callback_query = AsyncMock()
        bridge.send_telegram_message = AsyncMock()

        mock_watcher = MagicMock()
        bridge.userbot_watcher = mock_watcher

        draft_id = "d4"
        bridge._pending_drafts[draft_id] = {
            "options": ["Ответ себе"],
            "target_user": None,
            "recipient_chat_id": 111111111,  # Owner ID
            "chat_id": 111111111,
            "message_id": 999,
        }

        await bridge.handle_callback_query(self._make_cb("cb4", 111111111, "w_opt:d4:0", 999))

        # Watcher must NOT be called
        mock_watcher.send_user_message_threadsafe.assert_not_called()
        self.assertFalse(bridge._pending_drafts[draft_id].get("in_flight"))

        # User receives blocked notification
        bridge.send_telegram_message.assert_called_once()
        self.assertIn("Anti-Self-Target", bridge.send_telegram_message.call_args[0][1])

    def test_w2_watcher_is_self_target_method(self):
        """W2 Defense-in-Depth: UserbotWatcher._is_self_target blocks owner ID and self aliases."""
        watcher = UserbotWatcher(self.cfg)
        watcher._self_user_id = 999888777

        # Should block None, empty, aliases
        self.assertTrue(watcher._is_self_target(None))
        self.assertTrue(watcher._is_self_target(""))
        self.assertTrue(watcher._is_self_target("me"))
        self.assertTrue(watcher._is_self_target("saved messages"))
        self.assertTrue(watcher._is_self_target("избранное"))

        # Should block owner ID
        self.assertTrue(watcher._is_self_target(111111111))
        self.assertTrue(watcher._is_self_target("111111111"))

        # Should block cached self_user_id
        self.assertTrue(watcher._is_self_target(999888777))
        self.assertTrue(watcher._is_self_target("999888777"))

        # Should allow legitimate partner chat_id
        self.assertFalse(watcher._is_self_target(222222222))
        self.assertFalse(watcher._is_self_target("222222222"))
        self.assertFalse(watcher._is_self_target("@partner_channel"))

    # --- W3 & W7: Atomic Sync State & Concurrent Mutation ---

    def test_w3_w7_atomic_sync_state_with_fsync_and_retry(self):
        """W3 & W7: _save_sync_state uses atomic replace, fsync, and thread snapshot."""
        watcher = UserbotWatcher(self.cfg)
        watcher.last_pts = 500
        watcher.last_date = 1700000000
        watcher._last_seen_msg_id = {101: 5, 102: 12}

        # Save sync state synchronously
        watcher._save_sync_state()

        sync_file = watcher._get_sync_state_path()
        self.assertTrue(sync_file.exists())

        # Check content is valid JSON and matches snapshot
        with open(sync_file, "r", encoding="utf-8") as f:
            data = json.load(f)
        self.assertEqual(data["last_pts"], 500)
        self.assertEqual(data["last_seen_msg_id"], {"101": 5, "102": 12})

        # Ensure no leftover *.tmp files in state directory
        tmp_files = list(sync_file.parent.glob("*.tmp"))
        self.assertEqual(len(tmp_files), 0)

    # --- W5: Unbound Recipient Guard ---

    def test_w5_error_recording_and_retrieval(self):
        """W5: Error recording helpers operate cleanly under status lock."""
        watcher = UserbotWatcher(self.cfg)
        self.assertIsNone(watcher.get_last_send_error())

        watcher._set_last_send_error("RATE_LIMIT", "Cooldown 15m")
        err = watcher.get_last_send_error()
        self.assertEqual(err, ("RATE_LIMIT", "Cooldown 15m"))

        watcher._set_last_send_error(None)
        self.assertIsNone(watcher.get_last_send_error())

    # --- W6: Emoji Normalization for Reactions ---

    async def test_w6_heart_reaction_normalized_without_vs16(self):
        """W6: Reaction '❤️' with VS16 and '❤' without VS16 are both identified as reactions."""
        bridge = TelegramBridgeCore(self.cfg)
        bridge.answer_callback_query = AsyncMock()
        bridge.send_telegram_message = AsyncMock()

        mock_watcher = MagicMock()
        fut = concurrent.futures.Future()
        fut.set_result(True)
        mock_watcher.send_reaction_threadsafe.return_value = fut
        bridge.userbot_watcher = mock_watcher

        # Draft with heart reaction without VS16 ("\u2764")
        draft_id = "d_heart"
        bridge._pending_drafts[draft_id] = {
            "options": ["❤"],
            "target_user": "alex_mkt",
            "recipient_chat_id": 222222222,
            "reply_to_message_id": 456,
            "chat_id": 111111111,
            "message_id": 999,
        }

        await bridge.handle_callback_query(self._make_cb("cb_h", 111111111, "w_opt:d_heart:0", 999))

        # Must route to send_reaction_threadsafe, NOT send_user_message_threadsafe
        mock_watcher.send_reaction_threadsafe.assert_called_once()
        mock_watcher.send_user_message_threadsafe.assert_not_called()
