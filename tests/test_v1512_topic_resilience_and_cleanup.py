"""
Unit & Integration Tests for v1.5.12 (Spark v1.5.11 audit fixes + restored workspace line fix):
- _WORKSPACE_RESTORED_RE strips '↩️ restored workspace dir: ...' including U+FE0F
- Deleted topic recovery in send_telegram_message (purges dead route + retries in main chat)
- Deleted topic detection and automatic recreation in tp_auto
- Non-blocking background _schedule_topic_name_sync + 429 cooldown + terminal error purge
- _thread_routes compaction under 550 topic churn cycles
- w_* inline watch callbacks blocked inside Hermes topics
- Defense-in-depth fail-closed auth check at top of handle_callback_query
"""

import asyncio
import sqlite3
import tempfile
import time
import unittest
from pathlib import Path
from unittest.mock import AsyncMock, MagicMock, patch

from src.bridge_core import TelegramBridgeCore
from src.config_manager import ConfigManager
from src.i18n import DEFAULT_LANGUAGE, set_language, t
from src.services.hermes_backend import HermesBackend, _WORKSPACE_RESTORED_RE


def _create_db(db_path: Path, rows: list) -> None:
    db_path.parent.mkdir(parents=True, exist_ok=True)
    conn = sqlite3.connect(str(db_path))
    conn.execute(
        """
        CREATE TABLE sessions (
            id TEXT PRIMARY KEY,
            source TEXT NOT NULL,
            title TEXT,
            started_at TEXT NOT NULL,
            ended_at REAL,
            message_count INTEGER DEFAULT 0,
            archived INTEGER NOT NULL DEFAULT 0,
            hidden INTEGER NOT NULL DEFAULT 0,
            last_activity_at REAL
        )
        """
    )
    conn.executemany(
        """
        INSERT INTO sessions (id, source, title, started_at, ended_at, message_count, archived, hidden, last_activity_at)
        VALUES (?, ?, ?, ?, ?, ?, ?, ?, ?)
        """,
        rows,
    )
    conn.commit()
    conn.close()


class _FakeResp:
    def __init__(self, status_code: int, payload: dict):
        self.status_code = status_code
        self._payload = payload
        self.text = str(payload)

    def json(self):
        return self._payload


class TestV1512TopicResilienceAndCleanup(unittest.IsolatedAsyncioTestCase):
    def setUp(self):
        self._prev_lang = DEFAULT_LANGUAGE
        set_language("ru")
        self.tmp = tempfile.TemporaryDirectory()
        self.cfg_dir = Path(self.tmp.name) / "cfg"
        self.hermes_home = Path(self.tmp.name) / "hermes"
        self.hermes_bin = self.hermes_home / "bin" / "hermes.cmd"
        self.hermes_bin.parent.mkdir(parents=True, exist_ok=True)
        self.hermes_bin.write_text("@echo off\r\n", encoding="utf-8")

        _create_db(
            self.hermes_home / "state.db",
            [("local-s1", "local", "Погода", "1797600000.0", None, 2, 0, 0, 1797600100.0)],
        )
        _create_db(
            self.hermes_home / "profiles" / "work" / "state.db",
            [("local-w1", "local", "Работа", "1797600200.0", None, 2, 0, 0, 1797600300.0)],
        )

        self.cfg = ConfigManager(custom_base_dir=str(self.cfg_dir))
        self.cfg.set("allowed_user_id", 1105081236, auto_save=False)
        self.cfg.set("active_conversation_id", "ag-main-1", auto_save=False)
        self.cfg.get_chat_title = MagicMock(return_value="Main Project")

        b_id = self.cfg.add_bridge_config(
            {
                "name": "AI Nexus",
                "bot_token": "123456:TESTTOKEN",
                "backend_type": "hermes",
                "hermes_profile": "",
                "conversation_id": "local-s1",
                "thread_routes": {
                    "901": {"backend": "antigravity", "hermes_profile": "", "conversation_id": "ag-main-1"},
                    "902": {"backend": "hermes", "hermes_profile": "", "conversation_id": "local-s1"},
                },
            }
        )
        self.bridge = TelegramBridgeCore(self.cfg, bridge_config=self.cfg.get_bridge_config(b_id))
        self.bridge._hermes_backend = HermesBackend(hermes_home=self.hermes_home, hermes_bin=self.hermes_bin)
        self.bridge._last_antigravity_thread_id = 901
        self.bridge._register_telegram_menu = AsyncMock()
        self.bridge.answer_callback_query = AsyncMock(return_value=True)
        self.bridge.edit_telegram_message = AsyncMock(return_value=(True, None))
        self.bridge.edit_message_reply_markup = AsyncMock(return_value=True)

    def tearDown(self):
        set_language(self._prev_lang)
        self.tmp.cleanup()

    def test_workspace_restored_regex_strips_emoji_with_variation_selector(self):
        samples = [
            "↩️ restored workspace dir: D:\\Telegram bot for Jarvis\\Telegram Most for Windows\\dist\\TelegramMost",
            "↩ restored workspace dir: D:\\foo",
            "↪️ Restored workspace dir: C:\\bar",
            "restored workspace dir: E:\\baz",
        ]
        for s in samples:
            self.assertIsNotNone(_WORKSPACE_RESTORED_RE.match(s), f"Should match: {s!r}")
        self.assertIsNone(_WORKSPACE_RESTORED_RE.match("Лучше не сейчас: сегодня темно"))

    async def test_send_message_deleted_topic_purges_and_falls_back_to_main_chat(self):
        calls = []

        async def _fake_post(url, json=None, timeout=10.0):
            calls.append(dict(json or {}))
            if (json or {}).get("message_thread_id") == 901:
                return _FakeResp(400, {"ok": False, "description": "Bad Request: message thread not found"})
            return _FakeResp(200, {"ok": True, "result": {"message_id": 77}})

        fake_client = MagicMock()
        fake_client.is_closed = False
        fake_client.post = AsyncMock(side_effect=_fake_post)
        self.bridge._http_client = fake_client

        ok = await self.bridge.send_telegram_message(1105081236, "Hello!", message_thread_id=901)
        self.assertTrue(ok)
        self.assertEqual(len(calls), 2)
        self.assertEqual(calls[0].get("message_thread_id"), 901)
        self.assertNotIn("message_thread_id", calls[1])
        self.assertNotIn("901", self.bridge._thread_routes)
        self.assertIsNone(self.bridge._last_antigravity_thread_id)

    async def test_tp_auto_recreates_deleted_topic_and_warms_title(self):
        self.bridge.send_telegram_message = AsyncMock(return_value=True)

        async def _probe_edit(chat_id, tid, name):
            if tid == 901:
                return False, "Bad Request: TOPIC_DELETED"
            return True, ""

        self.bridge.edit_forum_topic = AsyncMock(side_effect=_probe_edit)
        created = []

        async def _fake_create(chat_id, name):
            new_tid = 950 + len(created)
            created.append((new_tid, name))
            return new_tid, ""

        self.bridge.create_forum_topic = AsyncMock(side_effect=_fake_create)

        await self.bridge.handle_callback_query(
            {
                "id": "cb_tp_auto",
                "from": {"id": 1105081236},
                "message": {"message_id": 10, "chat": {"id": 1105081236, "type": "private"}},
                "data": "tp_auto",
            }
        )
        await self.bridge._drain_topic_rename_tasks()

        # #901 purged and recreated as #950; work profile created as #951
        self.assertNotIn("901", self.bridge._thread_routes)
        self.assertEqual(self.bridge._thread_routes["950"]["backend"], "antigravity")
        self.assertEqual(self.bridge._thread_routes["951"]["hermes_profile"], "work")
        self.assertEqual(len(created), 2)
        self.assertIn("⚡ Antigravity", created[0][1])

    async def test_background_rename_is_non_blocking_and_429_sets_cooldown(self):
        self.bridge.send_telegram_message = AsyncMock(return_value=True)
        self.bridge._hermes_backend.send_prompt = AsyncMock(return_value=(True, "Fast reply", "local-s1"))

        async def _slow_429(chat_id, tid, name):
            await asyncio.sleep(0.25)
            return False, "HTTP 429 retry_after=30: Too Many Requests"

        self.bridge.edit_forum_topic = AsyncMock(side_effect=_slow_429)

        t0 = time.monotonic()
        ok = await self.bridge.forward_to_agent(
            1105081236, "Hi", "local-s1", message_thread_id=902, backend_type="hermes", manage_thinking=False
        )
        elapsed = time.monotonic() - t0
        self.assertTrue(ok)
        self.assertLess(elapsed, 0.15, f"forward_to_agent waited on editForumTopic: {elapsed:.3f}s")

        await self.bridge._drain_topic_rename_tasks()
        self.assertEqual(self.bridge.edit_forum_topic.await_count, 1)

        # Subsequent call within cooldown must NOT hit edit_forum_topic again
        await self.bridge._sync_topic_name(1105081236, 902, chat_title="Погода")
        self.assertEqual(self.bridge.edit_forum_topic.await_count, 1)

    async def test_terminal_error_in_sync_purges_route_once(self):
        self.bridge.edit_forum_topic = AsyncMock(return_value=(False, "Bad Request: message thread not found"))
        await self.bridge._sync_topic_name(1105081236, 901, chat_title="Main Project")
        self.assertNotIn("901", self.bridge._thread_routes)
        self.assertEqual(self.bridge.edit_forum_topic.await_count, 1)

    def test_thread_routes_compaction_caps_growth(self):
        for i in range(550):
            self.bridge._thread_routes[str(1000 + i)] = {
                "backend": "hermes",
                "hermes_profile": "",
                "conversation_id": f"s-{i}",
            }
            self.bridge._compact_thread_routes(max_size=100)
        self.assertLessEqual(len(self.bridge._thread_routes), 100)
        self.assertIn("1549", self.bridge._thread_routes)
        self.assertNotIn("1000", self.bridge._thread_routes)

    async def test_watch_callbacks_blocked_in_hermes_and_unauth_blocked_globally(self):
        # w_tog inside Hermes topic 902 is blocked
        await self.bridge.handle_callback_query(
            {
                "id": "cb_w",
                "from": {"id": 1105081236},
                "message": {"message_id": 20, "message_thread_id": 902, "chat": {"id": 1105081236, "type": "private"}},
                "data": "w_tog:123",
            }
        )
        self.bridge.answer_callback_query.assert_awaited_with("cb_w", t("tg.watch_antigravity_only"), show_alert=True)

        # Unauthorized user on c_sw and w_tog is blocked at top of handle_callback_query
        self.bridge.answer_callback_query.reset_mock()
        for data in ("c_sw:ag-evil", "w_tog:123"):
            await self.bridge.handle_callback_query(
                {
                    "id": "cb_bad",
                    "from": {"id": 999999999},
                    "message": {"message_id": 21, "message_thread_id": 901, "chat": {"id": 999999999, "type": "private"}},
                    "data": data,
                }
            )
        self.assertEqual(self.bridge.answer_callback_query.await_count, 2)
        for call in self.bridge.answer_callback_query.await_args_list:
            self.assertEqual(call.args[1], t("tg.unauthorized_action"))


if __name__ == "__main__":
    unittest.main()
