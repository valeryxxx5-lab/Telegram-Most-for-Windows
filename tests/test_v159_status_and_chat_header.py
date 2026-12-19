"""
Unit & Integration Tests for v1.5.9:
- /status displays active topic agent, profile, active chat title, and model (without static bridge_name mismatch)
- /chat displays scoped agent/profile header in Hermes and Antigravity topics
- hp_sw: callback updates the /chat header to the newly selected Hermes profile
- i18n key and placeholder parity across all 6 languages (ru, en, de, uk, zh, es)
"""

import importlib
import re
import sqlite3
import tempfile
import unittest
from pathlib import Path
from unittest.mock import AsyncMock, MagicMock, patch

from src.bridge_core import TelegramBridgeCore
from src.config_manager import ConfigManager
from src.i18n import DEFAULT_LANGUAGE, set_language
from src.services.hermes_backend import HermesBackend

_PLACEHOLDER_RE = re.compile(r"\{([A-Za-z_][A-Za-z0-9_]*)\}")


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


class TestV159I18nParity(unittest.TestCase):
    def test_six_language_keys_and_placeholders_match(self):
        langs = ["ru", "en", "de", "uk", "zh", "es"]
        dicts = {}
        for code in langs:
            mod = importlib.import_module(f"src.i18n.{code}")
            dicts[code] = mod.STRINGS

        base_keys = set(dicts["en"].keys())
        required_new = {
            "tg.status_agent_hermes",
            "tg.status_agent_antigravity",
            "tg.status_model_line",
            "tg.chat_choose_scoped",
            "tg.status_text",
        }
        self.assertTrue(required_new.issubset(base_keys))

        for code in langs:
            cur_keys = set(dicts[code].keys())
            self.assertEqual(cur_keys, base_keys, f"Key mismatch in {code}")
            for key in base_keys:
                en_ph = set(_PLACEHOLDER_RE.findall(str(dicts["en"][key])))
                cur_ph = set(_PLACEHOLDER_RE.findall(str(dicts[code][key])))
                self.assertEqual(cur_ph, en_ph, f"Placeholder mismatch in {code}.{key}: {cur_ph} != {en_ph}")


class TestV159StatusAndChatHeader(unittest.IsolatedAsyncioTestCase):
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
            ],
        )
        _create_db(
            self.hermes_home / "profiles" / "work" / "state.db",
            [
                ("local-work-456", "local", "Аудит релиза", "1797600200.0", None, 6, 0, 0, 1797600300.0),
            ],
        )

        (self.hermes_home / "config.yaml").write_text(
            "model:\n  provider: nvidia\n  default: thinkingmachines/inkling-2-small\n",
            encoding="utf-8",
        )
        work_cfg = self.hermes_home / "profiles" / "work" / "config.yaml"
        work_cfg.parent.mkdir(parents=True, exist_ok=True)
        work_cfg.write_text(
            "model:\n  provider: openrouter\n  default: google/gemini-test\n",
            encoding="utf-8",
        )

        self.cfg = ConfigManager(custom_base_dir=str(self.cfg_dir))
        self.cfg.set("allowed_user_id", 1105081236, auto_save=False)
        self.cfg.get_chat_title = MagicMock(side_effect=lambda cid: "Telegram Most for Windows" if cid == "ag-conv-1" else "Автоопределение")
        b_id = self.cfg.add_bridge_config(
            {
                "name": "StaticBridgeName",
                "bot_token": "123456:TESTTOKEN",
                "backend_type": "hermes",
                "hermes_profile": "",
                "conversation_id": "local-weather-123",
                "thread_routes": {
                    "101": {"backend": "antigravity", "hermes_profile": "", "conversation_id": "ag-conv-1"},
                    "102": {"backend": "hermes", "hermes_profile": "", "conversation_id": "local-weather-123"},
                    "103": {"backend": "hermes", "hermes_profile": "work", "conversation_id": "local-work-456"},
                },
            }
        )
        b_cfg = self.cfg.get_bridge_config(b_id)
        self.bridge = TelegramBridgeCore(self.cfg, bridge_config=b_cfg)
        self.bridge._hermes_backend = HermesBackend(
            hermes_home=self.hermes_home,
            hermes_bin=self.hermes_bin,
        )
        self.bridge.send_telegram_message = AsyncMock(return_value=True)
        self.bridge.edit_telegram_message = AsyncMock(return_value=True)
        self.bridge.edit_message_reply_markup = AsyncMock(return_value=True)
        self.bridge.answer_callback_query = AsyncMock(return_value=True)
        self.bridge.edit_forum_topic = AsyncMock(return_value=(True, ""))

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

    async def test_status_in_hermes_default_and_work_topics(self):
        # default profile topic
        await self.bridge.process_update(self._msg("/status", thread_id=102))
        txt_default = self.bridge.send_telegram_message.call_args.args[1]
        self.assertIn("🤖 Hermes (профиль: default)", txt_default)
        self.assertIn("Погода в Новополоцке", txt_default)
        self.assertIn("thinkingmachines/inkling-2-small", txt_default)
        self.assertIn("nvidia", txt_default)
        self.assertIn("local-weather-123", txt_default)
        self.assertNotIn("StaticBridgeName", txt_default)
        self.assertNotIn("**", txt_default)
        self.assertNotIn("`", txt_default)

        # work profile topic
        self.bridge.send_telegram_message.reset_mock()
        await self.bridge.process_update(self._msg("/status", thread_id=103))
        txt_work = self.bridge.send_telegram_message.call_args.args[1]
        self.assertIn("🤖 Hermes (профиль: work)", txt_work)
        self.assertIn("Аудит релиза", txt_work)
        self.assertIn("google/gemini-test", txt_work)
        self.assertIn("openrouter", txt_work)
        self.assertIn("local-work-456", txt_work)
        self.assertNotIn("StaticBridgeName", txt_work)
        self.assertNotIn("**", txt_work)
        self.assertNotIn("`", txt_work)

    async def test_status_in_antigravity_topic_on_hermes_bridge(self):
        await self.bridge.process_update(self._msg("/status", thread_id=101))
        txt_ag = self.bridge.send_telegram_message.call_args.args[1]
        self.assertIn("⚡ Antigravity", txt_ag)
        self.assertIn("Telegram Most for Windows", txt_ag)
        self.assertIn("ag-conv-1", txt_ag)
        self.assertNotIn("StaticBridgeName", txt_ag)
        self.assertNotIn("профиль:", txt_ag)
        self.assertNotIn("Модель:", txt_ag)
        self.assertNotIn("**", txt_ag)
        self.assertNotIn("`", txt_ag)

    async def test_chat_headers_scoped_to_agent_and_profile(self):
        # Hermes default topic
        await self.bridge.process_update(self._msg("/chat", thread_id=102))
        hdr_h_def = self.bridge.send_telegram_message.call_args.args[1]
        self.assertIn("🤖 Hermes (профиль: default)", hdr_h_def)
        self.assertIn("выберите активный чат:", hdr_h_def)
        self.assertNotIn("`", hdr_h_def)

        # Antigravity topic
        self.bridge.send_telegram_message.reset_mock()
        await self.bridge.process_update(self._msg("/chat", thread_id=101))
        hdr_ag = self.bridge.send_telegram_message.call_args.args[1]
        self.assertIn("⚡ Antigravity", hdr_ag)
        self.assertIn("выберите активный чат:", hdr_ag)

    async def test_hp_sw_updates_chat_menu_header_to_new_profile(self):
        await self.bridge.handle_callback_query(
            {
                "id": "cb_hp_sw",
                "from": {"id": 1105081236},
                "message": {
                    "message_id": 55,
                    "message_thread_id": 102,
                    "chat": {"id": 1105081236, "type": "private"},
                },
                "data": "hp_sw:work",
            }
        )
        edited_text = self.bridge.edit_telegram_message.call_args.args[2]
        self.assertIn("🤖 Hermes (профиль: work)", edited_text)
        self.assertIn("выберите активный чат:", edited_text)
        self.assertNotIn("`", edited_text)

    async def test_h_ref_keeps_scoped_hermes_header(self):
        await self.bridge.handle_callback_query(
            {
                "id": "cb_h_ref",
                "from": {"id": 1105081236},
                "message": {
                    "message_id": 56,
                    "message_thread_id": 103,
                    "chat": {"id": 1105081236, "type": "private"},
                },
                "data": "h_ref",
            }
        )
        edited_text = self.bridge.edit_telegram_message.call_args.args[2]
        self.assertIn("🤖 Hermes (профиль: work)", edited_text)
        self.assertIn("выберите активный чат:", edited_text)
        self.assertNotIn("`", edited_text)


if __name__ == "__main__":
    unittest.main()
