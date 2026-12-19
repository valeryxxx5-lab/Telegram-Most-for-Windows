"""
Regression & Concurrency Tests for Telegram Most for Windows v1.5.8
Covers Spark (Neon) v1.5.7 re-audit findings:
- Single _mark_thinking_done decrement (no premature typing reset with 2 messages in 1 topic)
- Parallel dispatch_gateway_stream isolated by (chat_id, thread_id)
- Unbound topic new-chat serialization on a Hermes-default bridge
- tp_bind unknown prefix rejection
- Session ID regex guard on raw_stdout parsing
- message_thread_id forwarding on upd_check
- Profile-scoped model callback tokens
"""

import asyncio
import sqlite3
import tempfile
import time
import unittest
from pathlib import Path
from unittest.mock import AsyncMock, MagicMock, patch

from src.bridge_core import TelegramBridgeCore, APP_VERSION
from src.config_manager import ConfigManager
from src.i18n import DEFAULT_LANGUAGE, set_language, t
from src.services.hermes_backend import HermesBackend


def _create_db(db_path: Path, sessions: list) -> None:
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
    conn.execute(
        """
        CREATE TABLE messages (
            id INTEGER PRIMARY KEY,
            session_id TEXT NOT NULL,
            role TEXT NOT NULL,
            content TEXT,
            timestamp REAL
        )
        """
    )
    conn.executemany(
        "INSERT INTO sessions (id, source, title, started_at, ended_at, message_count, archived, hidden, last_activity_at) VALUES (?, ?, ?, ?, ?, ?, ?, ?, ?)",
        sessions,
    )
    conn.commit()
    conn.close()


class TestV158PolishAndStreams(unittest.IsolatedAsyncioTestCase):
    def setUp(self):
        set_language(DEFAULT_LANGUAGE)
        self.tmp = tempfile.TemporaryDirectory()
        self.base_dir = Path(self.tmp.name) / "app_data"
        self.cfg = ConfigManager(custom_base_dir=str(self.base_dir))
        self.cfg.set("allowed_user_id", 1105081236, auto_save=False)
        self.cfg.set("active_conversation_id", "ag-uuid-158", auto_save=False)

        self.hermes_home = Path(self.tmp.name) / "hermes"
        self.hermes_bin = self.hermes_home / "bin" / "hermes.cmd"
        self.hermes_bin.parent.mkdir(parents=True, exist_ok=True)
        self.hermes_bin.write_text("@echo off\r\n", encoding="utf-8")
        _create_db(
            self.hermes_home / "state.db",
            [("def-s1", "gui", "Default 1", str(time.time()), None, 2, 0, 0, time.time())],
        )
        _create_db(
            self.hermes_home / "profiles" / "work" / "state.db",
            [("work-s1", "desktop", "Work 1", str(time.time()), None, 2, 0, 0, time.time())],
        )

        b_id = self.cfg.add_bridge_config(
            {
                "name": "Hermes v158",
                "bot_token": "99999:V158_TOKEN",
                "backend_type": "hermes",
                "hermes_profile": "",
                "conversation_id": "",
            }
        )
        self.bridge = TelegramBridgeCore(
            config_manager=self.cfg,
            bridge_config=self.cfg.get_bridge_config(b_id),
        )
        self.bridge._hermes_backend = HermesBackend(hermes_home=self.hermes_home, hermes_bin=self.hermes_bin)
        self.bridge.send_telegram_message = AsyncMock(return_value=True)
        self.bridge.send_telegram_message_return_id = AsyncMock(return_value=901)
        self.bridge.edit_telegram_message = AsyncMock(return_value=(True, None))
        self.bridge.edit_message_reply_markup = AsyncMock(return_value=True)
        self.bridge.delete_telegram_message = AsyncMock(return_value=True)
        self.bridge.answer_callback_query = AsyncMock(return_value=True)
        self.bridge.send_chat_action = AsyncMock(return_value=True)

    def tearDown(self):
        self.tmp.cleanup()

    def test_version_158_and_readme_lf(self):
        self.assertGreaterEqual(tuple(int(x) for x in APP_VERSION.split(".")), (1, 5, 8))
        root = Path(__file__).resolve().parent.parent
        for p in root.glob("README*.md"):
            raw = p.read_bytes()
            self.assertNotIn(b"\r\n", raw, f"{p.name} should use LF line endings")

    async def test_two_messages_same_topic_keep_typing_alive_until_second_finishes(self):
        self.bridge._thread_routes = {
            "301": {"backend": "hermes", "hermes_profile": "", "conversation_id": "def-s1"}
        }
        g1 = asyncio.Event()
        g2 = asyncio.Event()
        started_1 = asyncio.Event()
        started_2 = asyncio.Event()
        call_idx = 0

        async def _fake_send(prompt, profile="", session_id="", **kwargs):
            nonlocal call_idx
            call_idx += 1
            if call_idx == 1:
                started_1.set()
                await g1.wait()
                return True, "R1", "def-s1"
            started_2.set()
            await g2.wait()
            return True, "R2", "def-s1"

        with patch.object(self.bridge._hermes_backend, "send_prompt", side_effect=_fake_send):
            await self.bridge.process_update(
                {"message": {"chat": {"id": 1105081236, "type": "private"}, "from": {"id": 1105081236}, "message_thread_id": 301, "text": "M1"}}
            )
            await self.bridge.process_update(
                {"message": {"chat": {"id": 1105081236, "type": "private"}, "from": {"id": 1105081236}, "message_thread_id": 301, "text": "M2"}}
            )
            await started_1.wait()
            self.assertEqual(self.bridge._thinking_topic_tasks[(1105081236, 301)]["count"], 2)

            # Finish M1 -> count must drop to 1 and typing MUST remain active while M2 runs!
            g1.set()
            await started_2.wait()
            self.assertIn(1105081236, self.bridge._thinking_chats)
            self.assertEqual(self.bridge._thinking_topic_tasks[(1105081236, 301)]["count"], 1)

            g2.set()
            await asyncio.gather(*list(self.bridge.background_tasks), return_exceptions=True)

        self.assertNotIn(1105081236, self.bridge._thinking_chats)
        self.assertEqual(self.bridge._thinking_topic_tasks, {})

    async def test_parallel_gateway_streams_isolated_by_thread_id(self):
        sent = []

        async def _send_ret(cid, txt, **kwargs):
            sent.append((cid, txt, kwargs.get("message_thread_id")))
            return 100 + len(sent)

        self.bridge.send_telegram_message_return_id = _send_ret

        await self.bridge.dispatch_gateway_stream({"chat_id": 1105081236, "message_thread_id": 10, "chunk": "Alpha", "is_final": False})
        await self.bridge.dispatch_gateway_stream({"chat_id": 1105081236, "message_thread_id": 20, "chunk": "Beta", "is_final": False})
        self.assertEqual(len(self.bridge._stream_sessions), 2)
        self.assertIn((1105081236, 10), self.bridge._stream_sessions)
        self.assertIn((1105081236, 20), self.bridge._stream_sessions)

        await self.bridge.dispatch_gateway_stream({"chat_id": 1105081236, "message_thread_id": 10, "chunk": " done", "is_final": True})
        await self.bridge.dispatch_gateway_stream({"chat_id": 1105081236, "message_thread_id": 20, "chunk": " done", "is_final": True})
        self.assertEqual(len(self.bridge._stream_sessions), 0)

        t10_texts = [t for _, t, tid in sent if tid == 10]
        t20_texts = [t for _, t, tid in sent if tid == 20]
        self.assertTrue(any("Alpha" in x and "Beta" not in x for x in t10_texts))
        self.assertTrue(any("Beta" in x and "Alpha" not in x for x in t20_texts))

    async def test_unbound_topic_rapid_fire_serializes_and_reuses_sid(self):
        seen = []

        async def _fake_send(prompt, profile="", session_id="", **kwargs):
            seen.append((prompt, session_id))
            await asyncio.sleep(0.05)
            return True, f"Ok {prompt}", (session_id or "unbound-sid-1")

        with patch.object(self.bridge._hermes_backend, "send_prompt", side_effect=_fake_send):
            await self.bridge.process_update(
                {"message": {"chat": {"id": 1105081236, "type": "private"}, "from": {"id": 1105081236}, "message_thread_id": 555, "text": "U1"}}
            )
            await self.bridge.process_update(
                {"message": {"chat": {"id": 1105081236, "type": "private"}, "from": {"id": 1105081236}, "message_thread_id": 555, "text": "U2"}}
            )
            await asyncio.gather(*list(self.bridge.background_tasks), return_exceptions=True)

        self.assertEqual(seen, [("U1", ""), ("U2", "unbound-sid-1")])

    async def test_tp_bind_rejects_unknown_prefix_and_upd_check_keeps_thread_id(self):
        await self.bridge.handle_callback_query(
            {
                "id": "cb_bad",
                "from": {"id": 1105081236},
                "message": {"message_id": 1, "chat": {"id": 1105081236}, "message_thread_id": 888},
                "data": "tp_bind:bogus",
            }
        )
        self.assertNotIn("888", self.bridge._thread_routes)
        self.assertEqual(self.bridge.answer_callback_query.call_args.args[1], t("tg.watch_choice_expired"))

        self.bridge.send_telegram_message.reset_mock()
        await self.bridge.handle_callback_query(
            {
                "id": "cb_upd",
                "from": {"id": 1105081236},
                "message": {"message_id": 2, "chat": {"id": 1105081236}, "message_thread_id": 404},
                "data": "upd_check",
            }
        )
        self.assertEqual(self.bridge.send_telegram_message.call_args.kwargs.get("message_thread_id"), 404)

    async def test_raw_stdout_invalid_session_id_rejected(self):
        proc = MagicMock()
        proc.returncode = 0
        proc.pid = None
        proc.communicate = AsyncMock(return_value=(b"Answer text\nSession ID: --bad-flag\n", b""))
        with patch("src.services.hermes_backend.asyncio.create_subprocess_exec", new=AsyncMock(return_value=proc)):
            ok, reply, sid = await self.bridge._hermes_backend.send_prompt("hi", profile="", session_id="")
        self.assertTrue(ok)
        self.assertEqual(reply, "Answer text")
        self.assertNotEqual(sid, "--bad-flag")

    def test_model_menu_tokens_are_profile_scoped(self):
        cat = {
            "ok": True,
            "current_provider": "nvidia",
            "current_model": "m1",
            "providers": [{"slug": "nvidia", "name": "NVIDIA", "is_current": True, "models": ["m1"]}],
        }
        _, kb_def = self.bridge._get_hermes_model_menu(cat, prov_idx=0, page=0, current_profile="")
        _, kb_work = self.bridge._get_hermes_model_menu(cat, prov_idx=0, page=0, current_profile="work")
        cb_def = kb_def["inline_keyboard"][0][0]["callback_data"]
        cb_work = kb_work["inline_keyboard"][0][0]["callback_data"]
        self.assertNotEqual(cb_def, cb_work)


if __name__ == "__main__":
    unittest.main()
