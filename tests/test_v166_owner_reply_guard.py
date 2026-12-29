"""Tests for v1.6.6 owner-reply guard, live-chat 90s debounce, catch-up stop, and live history append."""

import asyncio
import datetime as dt
import json
import sys
import tempfile
import time
import unittest
from pathlib import Path
from types import SimpleNamespace
from unittest.mock import AsyncMock

sys.path.insert(0, str(Path(__file__).resolve().parent.parent))

from src.bridge_core import TelegramBridgeCore
from src.config_manager import ConfigManager
from src.i18n import t
from src.services.userbot_watcher import MessageBatcher, UserbotWatcher


class _AsyncIter:
    def __init__(self, items):
        self._items = list(items)
        self._idx = 0

    def __aiter__(self):
        return self

    async def __anext__(self):
        if self._idx >= len(self._items):
            raise StopAsyncIteration
        item = self._items[self._idx]
        self._idx += 1
        return item


class TestV166OwnerReplyGuard(unittest.IsolatedAsyncioTestCase):
    def _make_cm_and_bridge(self, tmp_dir: Path):
        cm = ConfigManager(custom_base_dir=str(tmp_dir))
        cm._config["allowed_user_id"] = 111222333
        cm._config["active_conversation_id"] = "global-conv"
        cm._config["conversation_id"] = "global-conv"
        cm._config["watcher"] = {
            "enabled": True,
            "targets": [
                {
                    "id": "contact_a",
                    "name": "ContactA",
                    "username": "contact_a",
                    "chat_id": 555666777,
                    "chat_type": "private",
                    "keywords": [],
                    "is_active": True,
                    "bridges": ["hybrid_1"],
                    "active_bridges": ["hybrid_1"],
                }
            ],
        }
        bridge_cfg = {
            "id": "hybrid_1",
            "name": "Hybrid",
            "enabled": True,
            "bot_token": "123456:TESTTOKEN",
            "backend_type": "antigravity",
            "conversation_id": "conv-1",
            "outbox_dir": str(tmp_dir / "outbox"),
        }
        cm._config["bridges"] = [bridge_cfg]
        cm.save()
        br = TelegramBridgeCore(cm, bridge_cfg)
        return cm, br

    async def test_batcher_cancel_chat_respects_msg_id(self):
        flushed = []

        async def _cb(*args):
            flushed.append(args)

        batcher = MessageBatcher(
            callback=_cb,
            batch_debounce_sec=0.5,
            batch_max_wait_sec=2.0,
            typing_extension_sec=0.1,
            loop=asyncio.get_running_loop(),
        )
        batcher.add_message(100, {"text": "old", "name": "A"}, msg_id=10)
        # Owner replied to msg 10 -> cancels pending batch
        self.assertTrue(batcher.cancel_chat(100, up_to_msg_id=10))
        self.assertNotIn(100, batcher.batches)

        # Newer incoming msg 20 arrived after owner's msg 15 -> must NOT cancel
        batcher.add_message(100, {"text": "new", "name": "A"}, msg_id=20)
        self.assertFalse(batcher.cancel_chat(100, up_to_msg_id=15))
        self.assertIn(100, batcher.batches)

        # Clean up pending task
        self.assertTrue(batcher.cancel_chat(100, up_to_msg_id=20))
        await asyncio.sleep(0.05)
        self.assertEqual(len(flushed), 0)

    async def test_batcher_live_chat_mode_extends_debounce_and_max_wait(self):
        flushed_at = []

        async def _cb(*args):
            flushed_at.append(time.monotonic())

        batcher = MessageBatcher(
            callback=_cb,
            batch_debounce_sec=0.05,
            batch_max_wait_sec=0.10,
            typing_extension_sec=0.02,
            loop=asyncio.get_running_loop(),
            live_chat_debounce_sec=0.30,
            live_chat_window_sec=2.0,
        )
        batcher.mark_owner_manual_reply(200)
        t0 = time.monotonic()
        batcher.add_message(200, {"text": "follow-up", "name": "B"}, msg_id=50)

        # Should NOT flush at normal max_wait (0.10s)
        await asyncio.sleep(0.18)
        self.assertEqual(len(flushed_at), 0)

        # Should flush after live_chat_debounce_sec (~0.30s)
        await asyncio.sleep(0.25)
        self.assertEqual(len(flushed_at), 1)
        self.assertGreaterEqual(flushed_at[0] - t0, 0.27)

    async def test_outbox_skips_and_deletes_stale_draft_but_sends_newer(self):
        with tempfile.TemporaryDirectory() as tmp:
            tmp_p = Path(tmp)
            cm, br = self._make_cm_and_bridge(tmp_p)
            watcher = UserbotWatcher(cm)
            watcher._record_outgoing_msg_id(555666777, 100)
            br.userbot_watcher = watcher
            br.send_telegram_message = AsyncMock(return_value=True)
            br._running = True

            outbox = Path(br.outbox_dir)
            outbox.mkdir(parents=True, exist_ok=True)
            stale_file = outbox / "reply_stale.json"
            stale_file.write_text(
                json.dumps({
                    "target": "userbot",
                    "bot": "hybrid_1",
                    "chat_id": 555666777,
                    "target_user": "ContactA",
                    "reply_to_message_id": 99,
                    "options": ["Вариант 1", "Вариант 2"],
                }),
                encoding="utf-8",
            )
            fresh_file = outbox / "reply_fresh.json"
            fresh_file.write_text(
                json.dumps({
                    "target": "userbot",
                    "bot": "hybrid_1",
                    "chat_id": 555666777,
                    "target_user": "ContactA",
                    "reply_to_message_id": 101,
                    "options": ["Новый вариант"],
                }),
                encoding="utf-8",
            )

            task = asyncio.create_task(br.outbox_watcher_loop())
            for _ in range(30):
                if not stale_file.exists() and not fresh_file.exists():
                    break
                await asyncio.sleep(0.1)
            br._running = False
            task.cancel()
            try:
                await task
            except asyncio.CancelledError:
                pass

            self.assertFalse(stale_file.exists())
            self.assertFalse(fresh_file.exists())
            br.send_telegram_message.assert_awaited_once()
            sent_text = br.send_telegram_message.call_args.args[1]
            self.assertIn("Новый вариант", sent_text)

    async def test_on_owner_replied_in_chat_dismisses_and_edits_manual_only(self):
        with tempfile.TemporaryDirectory() as tmp:
            _cm, br = self._make_cm_and_bridge(Path(tmp))
            br.edit_telegram_message = AsyncMock(return_value=(True, None))
            br._pending_drafts["d_1"] = {
                "target_user": "ContactA",
                "target_chat_id": 555666777,
                "target_chat_id_int": 555666777,
                "reply_to_message_id": 40,
                "bot_chat_id": 111222333,
                "bot_message_id": 9001,
                "bot_message_text": "Черновик ответа",
                "options": ["Ок"],
            }

            # Bridge-sent reply (is_manual=False) must NOT dismiss the draft card
            count_auto = await br.on_owner_replied_in_chat(555666777, 41, is_manual=False)
            self.assertEqual(count_auto, 0)
            self.assertIn("d_1", br._pending_drafts)
            br.edit_telegram_message.assert_not_awaited()

            # Manual owner reply (is_manual=True) dismisses and edits the card
            count_manual = await br.on_owner_replied_in_chat(555666777, 42, is_manual=True)
            self.assertEqual(count_manual, 1)
            self.assertNotIn("d_1", br._pending_drafts)
            br.edit_telegram_message.assert_awaited_once()
            args = br.edit_telegram_message.call_args.args
            kwargs = br.edit_telegram_message.call_args.kwargs
            self.assertEqual(args[0], 111222333)
            self.assertEqual(args[1], 9001)
            self.assertIn(t("tg.draft_already_replied"), args[2])
            self.assertEqual(kwargs.get("reply_markup"), {"inline_keyboard": []})

    async def test_catch_up_stops_at_outgoing_message(self):
        with tempfile.TemporaryDirectory() as tmp:
            cm, _br = self._make_cm_and_bridge(Path(tmp))
            watcher = UserbotWatcher(cm)
            now_dt = dt.datetime.now()
            # Newest to oldest: incoming 105, outgoing 104, incoming 103
            msgs = [
                SimpleNamespace(id=105, outgoing=False, date=now_dt, text="after reply"),
                SimpleNamespace(id=104, outgoing=True, date=now_dt, text="my reply"),
                SimpleNamespace(id=103, outgoing=False, date=now_dt, text="already answered"),
            ]
            fake_client = SimpleNamespace(get_chat_history=lambda cid, limit=50: _AsyncIter(msgs))
            watcher.client = fake_client

            handled_ids = []

            async def _handler(_client, m):
                handled_ids.append(m.id)

            await watcher._catch_up_missed_messages(_handler, time.time() - 600, max_per_chat=20)
            self.assertEqual(handled_ids, [105])
            self.assertEqual(watcher.get_last_outgoing_msg_id(555666777), 104)

    def test_live_history_append_dedups_and_ignores_unknown_chats(self):
        with tempfile.TemporaryDirectory() as tmp:
            tmp_p = Path(tmp)
            contacts_dir = tmp_p / "contacts"
            known_dir = contacts_dir / "555666777_ContactA"
            known_dir.mkdir(parents=True)
            hist_file = known_dir / "history.txt"
            hist_file.write_text("# Header\n", encoding="utf-8")

            cm, _br = self._make_cm_and_bridge(tmp_p)
            cm._config["watcher"]["secretary_history_dir"] = str(contacts_dir)
            watcher = UserbotWatcher(cm)

            ts = time.time()
            watcher._append_secretary_history(555666777, 10, False, "Привет", ts)
            watcher._append_secretary_history(555666777, 10, False, "Привет", ts)  # dup
            watcher._append_secretary_history(555666777, 11, True, "Привет, всё хорошо\nВторая строка", ts)
            watcher._append_secretary_history(999888777, 12, False, "Неизвестный", ts)  # no folder

            lines = hist_file.read_text(encoding="utf-8").splitlines()
            self.assertEqual(lines[0], "# Header")
            self.assertEqual(len(lines), 4)
            self.assertTrue(lines[1].endswith("ContactA: Привет"))
            self.assertTrue(lines[2].endswith("Я: Привет, всё хорошо"))
            self.assertEqual(lines[3], "    Вторая строка")
            self.assertFalse((contacts_dir / "999888777_Unknown").exists())


if __name__ == "__main__":
    unittest.main()
