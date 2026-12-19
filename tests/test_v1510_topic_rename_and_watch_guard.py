"""
Unit & Integration Tests for v1.5.10:
- Dynamic Telegram topic auto-renaming via editForumTopic (h_sw, c_sw, h_new, hp_sw, tp_bind, forward_to_agent)
- Deduplication and 128-char truncation in _sync_topic_name / _build_topic_name
- /watch and /watch add guard inside Hermes topics (allowed in Antigravity topic)
- i18n parity for tg.watch_antigravity_only and plain-text status templates across all 6 languages
"""

import importlib
import sqlite3
import tempfile
import unittest
from pathlib import Path
from unittest.mock import AsyncMock, MagicMock

from src.bridge_core import TelegramBridgeCore
from src.config_manager import ConfigManager
from src.i18n import DEFAULT_LANGUAGE, set_language, t
from src.services.hermes_backend import HermesBackend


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


class TestV1510I18nCleanStatus(unittest.TestCase):
    def test_watch_guard_and_clean_status_in_all_six_languages(self):
        for code in ("ru", "en", "de", "uk", "zh", "es"):
            mod = importlib.import_module(f"src.i18n.{code}")
            s = mod.STRINGS
            self.assertIn("tg.watch_antigravity_only", s)
            self.assertTrue(s["tg.watch_antigravity_only"].strip())
            for k in ("tg.status_text", "tg.status_agent_hermes", "tg.status_model_line"):
                self.assertNotIn("**", s[k], f"Unexpected ** in {code}.{k}")
                self.assertNotIn("`", s[k], f"Unexpected backtick in {code}.{k}")


class TestV1510TopicRenameAndWatchGuard(unittest.IsolatedAsyncioTestCase):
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
            [
                ("local-weather-123", "local", "Погода в Новополоцке", "1797600000.0", None, 4, 0, 0, 1797600100.0),
                ("local-new-789", "local", "Новости дня", "1797600400.0", None, 2, 0, 0, 1797600500.0),
            ],
        )
        _create_db(
            self.hermes_home / "profiles" / "work" / "state.db",
            [
                ("local-work-456", "local", "Аудит релиза", "1797600200.0", None, 6, 0, 0, 1797600300.0),
            ],
        )

        self.cfg = ConfigManager(custom_base_dir=str(self.cfg_dir))
        self.cfg.set("allowed_user_id", 1105081236, auto_save=False)
        self.cfg.get_chat_title = MagicMock(
            side_effect=lambda cid: "Telegram Most for Windows" if cid == "ag-conv-1" else "Автоопределение"
        )
        b_id = self.cfg.add_bridge_config(
            {
                "name": "AI Nexus",
                "bot_token": "123456:TESTTOKEN",
                "backend_type": "hermes",
                "hermes_profile": "",
                "conversation_id": "",
                "thread_routes": {
                    "101": {"backend": "antigravity", "hermes_profile": "", "conversation_id": "ag-conv-1"},
                    "102": {"backend": "hermes", "hermes_profile": "", "conversation_id": ""},
                    "103": {"backend": "hermes", "hermes_profile": "work", "conversation_id": "local-work-456"},
                },
            }
        )
        b_cfg = self.cfg.get_bridge_config(b_id)
        self.bridge = TelegramBridgeCore(self.cfg, bridge_config=b_cfg)
        self.bridge._hermes_backend = HermesBackend(hermes_home=self.hermes_home, hermes_bin=self.hermes_bin)
        self.bridge.send_telegram_message = AsyncMock(return_value=True)
        self.bridge.edit_telegram_message = AsyncMock(return_value=True)
        self.bridge.edit_message_reply_markup = AsyncMock(return_value=True)
        self.bridge.answer_callback_query = AsyncMock(return_value=True)
        self.bridge.edit_forum_topic = AsyncMock(return_value=(True, ""))
        self.bridge._register_telegram_menu = AsyncMock()
        self.bridge._add_and_autoresolve_watch_target = AsyncMock()

    def tearDown(self):
        set_language(self._prev_lang)
        self.tmp.cleanup()

    def _msg(self, text: str, thread_id: int = None) -> dict:
        msg = {
            "chat": {"id": 1105081236, "type": "private"},
            "from": {"id": 1105081236},
            "text": text,
        }
        if thread_id is not None:
            msg["message_thread_id"] = thread_id
        return {"message": msg}

    async def test_h_sw_renames_hermes_default_topic(self):
        tok = self.bridge._hermes_backend.session_token("local-weather-123")
        self.bridge._hermes_cb_map[tok] = ("", "local-weather-123")
        await self.bridge.handle_callback_query(
            {
                "id": "cb_h_sw",
                "from": {"id": 1105081236},
                "message": {"message_id": 10, "message_thread_id": 102, "chat": {"id": 1105081236, "type": "private"}},
                "data": f"h_sw:{tok}",
            }
        )
        await self.bridge._drain_topic_rename_tasks()
        self.bridge.edit_forum_topic.assert_awaited_once_with(
            1105081236, 102, "🤖 Hermes · default — Погода в Новополоцке"
        )

        # Deduplication: repeating same sync should NOT call edit_forum_topic again
        await self.bridge._sync_topic_name(1105081236, 102, chat_title="Погода в Новополоцке")
        self.bridge.edit_forum_topic.assert_awaited_once()

    async def test_c_sw_renames_antigravity_topic(self):
        await self.bridge.handle_callback_query(
            {
                "id": "cb_c_sw",
                "from": {"id": 1105081236},
                "message": {"message_id": 11, "message_thread_id": 101, "chat": {"id": 1105081236, "type": "private"}},
                "data": "c_sw:ag-conv-1",
            }
        )
        await self.bridge._drain_topic_rename_tasks()
        self.bridge.edit_forum_topic.assert_awaited_once_with(
            1105081236, 101, "⚡ Antigravity — Telegram Most for Windows"
        )

    async def test_h_new_hp_sw_tp_bind_and_forward_rename_topic(self):
        # h_new on work topic
        await self.bridge.handle_callback_query(
            {
                "id": "cb_h_new",
                "from": {"id": 1105081236},
                "message": {"message_id": 12, "message_thread_id": 103, "chat": {"id": 1105081236, "type": "private"}},
                "data": "h_new",
            }
        )
        await self.bridge._drain_topic_rename_tasks()
        self.bridge.edit_forum_topic.assert_awaited_with(
            1105081236, 103, f"💼 Hermes · work — {t('tg.hermes_new_chat')}"
        )

        # hp_sw to work on topic 102
        self.bridge.edit_forum_topic.reset_mock()
        await self.bridge.handle_callback_query(
            {
                "id": "cb_hp_sw",
                "from": {"id": 1105081236},
                "message": {"message_id": 13, "message_thread_id": 102, "chat": {"id": 1105081236, "type": "private"}},
                "data": "hp_sw:work",
            }
        )
        await self.bridge._drain_topic_rename_tasks()
        self.bridge.edit_forum_topic.assert_awaited_with(
            1105081236, 102, f"💼 Hermes · work — {t('tg.hermes_new_chat')}"
        )

        # tp_bind to antigravity on topic 102
        self.bridge.edit_forum_topic.reset_mock()
        await self.bridge.handle_callback_query(
            {
                "id": "cb_tp_bind",
                "from": {"id": 1105081236},
                "message": {"message_id": 14, "message_thread_id": 102, "chat": {"id": 1105081236, "type": "private"}},
                "data": "tp_bind:antigravity",
            }
        )
        await self.bridge._drain_topic_rename_tasks()
        self.bridge.edit_forum_topic.assert_awaited_with(
            1105081236, 102, "⚡ Antigravity — Автоопределение"
        )

        # forward_to_agent resolves new session ID on default topic 102
        self.bridge._thread_routes["102"] = {"backend": "hermes", "hermes_profile": "", "conversation_id": ""}
        self.bridge._hermes_backend.send_prompt = AsyncMock(return_value=(True, "Готово", "local-new-789"))
        self.bridge.edit_forum_topic.reset_mock()
        await self.bridge.forward_to_agent(
            1105081236,
            "Новости?",
            "",
            message_thread_id=102,
            backend_type="hermes",
            hermes_profile="",
            manage_thinking=False,
        )
        await self.bridge._drain_topic_rename_tasks()
        self.bridge.edit_forum_topic.assert_awaited_with(
            1105081236, 102, "🤖 Hermes · default — Новости дня"
        )

    async def test_topic_name_truncation_and_none_thread_noop(self):
        long_title = "Очень длинное название диалога " * 10
        built = self.bridge._build_topic_name(102, long_title)
        self.assertEqual(len(built), 128)
        self.assertTrue(built.endswith("…"))
        await self.bridge._sync_topic_name(1105081236, None, chat_title="Ignorable")
        self.bridge.edit_forum_topic.assert_not_awaited()

    async def test_watch_blocked_in_hermes_topic_and_allowed_in_antigravity(self):
        # /watch in Hermes topic
        await self.bridge.process_update(self._msg("/watch", thread_id=102))
        self.assertEqual(self.bridge.send_telegram_message.call_args.args[1], t("tg.watch_antigravity_only"))

        # /watch add @someone in Hermes topic
        self.bridge.send_telegram_message.reset_mock()
        await self.bridge.process_update(self._msg("/watch add @someone", thread_id=103))
        self.assertEqual(self.bridge.send_telegram_message.call_args.args[1], t("tg.watch_antigravity_only"))
        self.bridge._add_and_autoresolve_watch_target.assert_not_awaited()

        # /watch in Antigravity topic opens watch menu normally
        self.bridge.send_telegram_message.reset_mock()
        await self.bridge.process_update(self._msg("/watch", thread_id=101))
        self.assertEqual(self.bridge.send_telegram_message.call_args.args[1], t("tg.watch_menu_title"))

    async def test_untitled_session_falls_back_to_first_user_message(self):
        untitled_sid = "local-untitled-999"
        db_path = self.hermes_home / "state.db"
        conn = sqlite3.connect(str(db_path))
        conn.execute(
            "CREATE TABLE messages (id INTEGER PRIMARY KEY, session_id TEXT NOT NULL, role TEXT NOT NULL, content TEXT, timestamp REAL)"
        )
        conn.execute(
            "INSERT INTO sessions (id, source, title, started_at, ended_at, message_count, archived, hidden, last_activity_at) "
            "VALUES (?, 'local', NULL, '1797600800.0', NULL, 2, 0, 0, 1797600900.0)",
            (untitled_sid,),
        )
        conn.execute(
            "INSERT INTO messages (id, session_id, role, content, timestamp) VALUES (1, ?, 'user', ?, 1797600800.0)",
            (untitled_sid, "Погода в Новополоцке на воскресенье"),
        )
        conn.commit()
        conn.close()

        self.assertEqual(
            self.bridge._hermes_backend.get_session_title(untitled_sid, ""),
            "Погода в Новополоцке на воскресенье",
        )
        listed = self.bridge._hermes_backend.list_sessions(profile="", limit=10)
        matched = [s for s in listed if s["session_id"] == untitled_sid]
        self.assertEqual(len(matched), 1)
        self.assertEqual(matched[0]["title"], "Погода в Новополоцке на воскресенье")

    async def test_status_chat_and_same_sid_forward_sync_topic_name_once(self):
        self.bridge._thread_routes["102"] = {
            "backend": "hermes",
            "hermes_profile": "",
            "conversation_id": "local-weather-123",
        }
        # /status triggers rename once
        await self.bridge.process_update(self._msg("/status", thread_id=102))
        await self.bridge._drain_topic_rename_tasks()
        self.bridge.edit_forum_topic.assert_awaited_once_with(
            1105081236, 102, "🤖 Hermes · default — Погода в Новополоцке"
        )
        # /chat on same session is deduplicated
        await self.bridge.process_update(self._msg("/chat", thread_id=102))
        await self.bridge._drain_topic_rename_tasks()
        self.bridge.edit_forum_topic.assert_awaited_once()

        # forward_to_agent with same resolved_sid still ensures sync (deduplicated if cached, fires if cache cleared)
        self.bridge._topic_name_cache.clear()
        self.bridge._hermes_backend.send_prompt = AsyncMock(return_value=(True, "Ок", "local-weather-123"))
        await self.bridge.forward_to_agent(
            1105081236,
            "Ещё раз",
            "local-weather-123",
            message_thread_id=102,
            backend_type="hermes",
            hermes_profile="",
            manage_thinking=False,
        )
        await self.bridge._drain_topic_rename_tasks()
        self.assertEqual(self.bridge.edit_forum_topic.await_count, 2)

    async def test_send_prompt_restores_preserved_title_after_resume(self):
        sid = "local-weather-123"
        hb = self.bridge._hermes_backend

        class _FakeProc:
            returncode = 0
            stdin = MagicMock()
            stdin.write = MagicMock()
            stdin.drain = AsyncMock()
            stdin.close = MagicMock()
            stdout = MagicMock()
            stderr = MagicMock()

            async def communicate(self, input=None):
                return (b"Reply text\nSession ID: " + sid.encode(), b"")

        from unittest.mock import patch
        with (
            patch("asyncio.create_subprocess_exec", new=AsyncMock(return_value=_FakeProc())),
            patch.object(hb, "_ensure_session_title", new=AsyncMock()) as ensure_mock,
        ):
            ok, reply, out_sid = await hb.send_prompt("Как погода сейчас?", profile="", session_id=sid)

        self.assertTrue(ok)
        self.assertEqual(out_sid, sid)
        ensure_mock.assert_awaited_once_with(sid, "Погода в Новополоцке", profile="")


if __name__ == "__main__":
    unittest.main()
