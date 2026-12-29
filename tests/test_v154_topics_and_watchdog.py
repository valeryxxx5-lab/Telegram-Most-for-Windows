"""
Regression & Integration Tests for Telegram Most for Windows v1.5.4:
- Version single source of truth (__version__ == 1.5.4 across code & installer)
- Hermes sliding activity watchdog & compaction-safe state.db reply guard
- Close (hm_close) button on /chat (Antigravity & Hermes), /status, /lang, /topics
- Unified multi-agent bot via Telegram Topics (message_thread_id, /topics, tp_auto, tp_bind, outbox, non-blocking dispatch)
"""

import asyncio
import json
import sqlite3
import tempfile
import time
import unittest
from pathlib import Path
from unittest.mock import AsyncMock, MagicMock, patch

from src.bridge_core import TelegramBridgeCore
from src.config_manager import ConfigManager
from src.i18n import DEFAULT_LANGUAGE, set_language
from src.services.hermes_backend import HermesBackend
from src.services.updater import __version__ as APP_VERSION


def _init_hermes_db(db_path: Path, sessions: list, messages: list = None) -> None:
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
    if messages:
        conn.executemany(
            "INSERT INTO messages (id, session_id, role, content, timestamp) VALUES (?, ?, ?, ?, ?)",
            messages,
        )
    conn.commit()
    conn.close()


class TestV154VersionAndWatchdog(unittest.TestCase):
    def setUp(self):
        self.tmp = tempfile.TemporaryDirectory()
        self.hermes_home = Path(self.tmp.name) / "hermes"
        self.hermes_bin = self.hermes_home / "bin" / "hermes.cmd"
        self.hermes_bin.parent.mkdir(parents=True, exist_ok=True)
        self.hermes_bin.write_text("@echo off\r\n", encoding="utf-8")
        self.backend = HermesBackend(hermes_home=self.hermes_home, hermes_bin=self.hermes_bin)

    def tearDown(self):
        self.tmp.cleanup()

    def test_single_source_of_truth_version_156(self):
        self.assertRegex(APP_VERSION, r"^\d+\.\d+\.\d+$")
        ver_tuple = tuple(int(p) for p in APP_VERSION.split("."))
        self.assertGreaterEqual(ver_tuple, (1, 5, 6))
        root = Path(__file__).resolve().parent.parent
        iss_txt = (root / "installer_build" / "TelegramMost.iss").read_text(encoding="utf-8")
        self.assertIn(f'#define AppVersion "{APP_VERSION}"', iss_txt)
        for rel in ("src/ui/settings_window.py", "src/bridge_core.py", "src/app_main.py"):
            content = (root / rel).read_text(encoding="utf-8")
            self.assertNotIn('"1.5.3"', content, f"Hardcoded 1.5.3 remains in {rel}")
            self.assertNotIn("'1.5.3'", content, f"Hardcoded 1.5.3 remains in {rel}")

    def test_compaction_guard_rejects_old_reindexed_assistant_reply(self):
        sid = "compaction-sess-1"
        now_ts = time.time()
        yesterday_ts = now_ts - 86400.0
        db_path = self.hermes_home / "profiles" / "work" / "state.db"
        _init_hermes_db(
            db_path,
            [(sid, "desktop", "Audit", str(yesterday_ts), None, 4, 0, 0, now_ts)],
            messages=[
                (100, sid, "assistant", "Old v1.5.0 report pre-compact", yesterday_ts),
                (200, sid, "assistant", "Stale compacted v1.5.0 report (higher id, old ts)", yesterday_ts),
                (201, sid, "user", "Audit v1.5.3 now", now_ts),
                (202, sid, "tool", '{"output": "working"}', now_ts + 5),
            ],
        )
        # Even when prev_msg_id was 100 (smaller than 200!), _get_latest_assistant_reply MUST reject id=200
        # because id <= last_user_id (201) AND timestamp is from yesterday.
        recovered = self.backend._get_latest_assistant_reply(
            sid, after_msg_id=100, profile="work", min_timestamp=now_ts
        )
        self.assertEqual(recovered, "")

        # Now add a real assistant answer strictly after user prompt 201
        conn = sqlite3.connect(str(db_path))
        conn.execute(
            "INSERT INTO messages (id, session_id, role, content, timestamp) VALUES (203, ?, 'assistant', 'Fresh v1.5.3 Audit Report', ?)",
            (sid, now_ts + 10),
        )
        conn.commit()
        conn.close()

        recovered2 = self.backend._get_latest_assistant_reply(
            sid, after_msg_id=100, profile="work", min_timestamp=now_ts
        )
        self.assertEqual(recovered2, "Fresh v1.5.3 Audit Report")

    def test_sliding_watchdog_extends_while_active_and_stops_when_idle(self):
        sid = "sliding-sess-1"
        db_path = self.hermes_home / "state.db"
        t0 = time.time()
        _init_hermes_db(
            db_path,
            [(sid, "gui", "Long Audit", str(t0), None, 1, 0, 0, t0)],
            messages=[(1, sid, "user", "Run long audit", t0)],
        )

        async def _run():
            progress_events = []

            async def _slow_active_communicate(input=None):
                # Emit 3 DB updates spaced ~0.12s apart, then finish cleanly at ~0.42s
                # idle_timeout=0.22s would have killed a non-sliding timer, but DB writes keep resetting it!
                for idx in range(2, 5):
                    await asyncio.sleep(0.11)
                    c = sqlite3.connect(str(db_path))
                    c.execute(
                        "INSERT INTO messages (id, session_id, role, content, timestamp) VALUES (?, ?, 'tool', 'step', ?)",
                        (idx, sid, time.time()),
                    )
                    c.commit()
                    c.close()
                await asyncio.sleep(0.08)
                return b"Completed long task successfully!\n", b""

            proc1 = MagicMock()
            proc1.returncode = 0
            proc1.pid = None
            proc1.communicate = _slow_active_communicate

            async def _on_prog(steps, elapsed):
                progress_events.append((steps, elapsed))

            with patch("src.services.hermes_backend.asyncio.create_subprocess_exec", new=AsyncMock(return_value=proc1)):
                ok, reply, out_sid = await self.backend.send_prompt(
                    "Run",
                    profile="",
                    session_id=sid,
                    timeout=5.0,
                    idle_timeout=0.22,
                    max_timeout=3.0,
                    poll_interval=0.05,
                    progress_interval=0.08,
                    on_progress=_on_prog,
                )

            self.assertTrue(ok)
            self.assertEqual(reply, "Completed long task successfully!")
            self.assertEqual(out_sid, sid)
            self.assertGreaterEqual(len(progress_events), 1)

            # Now simulate truly stuck process (no DB activity -> aborts after idle_timeout=0.18s)
            async def _hung_communicate(input=None):
                await asyncio.sleep(5.0)
                return b"", b""

            proc2 = MagicMock()
            proc2.returncode = None
            proc2.pid = None
            proc2.wait = AsyncMock(return_value=0)
            proc2.communicate = _hung_communicate

            with (
                patch("src.services.hermes_backend.asyncio.create_subprocess_exec", new=AsyncMock(return_value=proc2)),
                patch.object(self.backend, "_terminate_process_tree", new=AsyncMock()) as term_mock,
            ):
                ok2, err2, _ = await self.backend.send_prompt(
                    "Hung",
                    profile="",
                    session_id=sid,
                    timeout=5.0,
                    idle_timeout=0.18,
                    max_timeout=2.0,
                    poll_interval=0.05,
                )

            term_mock.assert_awaited_once()
            self.assertFalse(ok2)
            self.assertIn("Hermes timeout", err2)

        asyncio.run(_run())


    def test_new_chat_uses_source_local_filters_oneshot_and_discovers_sid_live(self):
        db_path = self.hermes_home / "state.db"
        t0 = time.time()
        _init_hermes_db(
            db_path,
            [
                ("oneshot-stub", "oneshot", None, str(t0 - 200), None, 0, 0, 0, None),
                ("empty-stub", "local", None, str(t0 - 150), None, 0, 0, 0, None),
                ("real-chat", "local", "Existing Chat", str(t0 - 100), None, 4, 0, 0, t0 - 100),
            ],
        )
        sessions = self.backend.list_sessions(profile="")
        self.assertEqual([s["session_id"] for s in sessions], ["real-chat"])

        async def _run():
            progress_events = []

            async def _create_and_run(input=None):
                await asyncio.sleep(0.08)
                c = sqlite3.connect(str(db_path))
                c.execute(
                    "INSERT INTO sessions (id, source, title, started_at, ended_at, message_count, archived, hidden, last_activity_at) VALUES (?, 'local', NULL, ?, NULL, 2, 0, 0, ?)",
                    ("local-live-new-99", str(time.time()), time.time()),
                )
                c.execute(
                    "INSERT INTO messages (id, session_id, role, content, timestamp) VALUES (1, 'local-live-new-99', 'user', 'Hello', ?)",
                    (time.time(),),
                )
                c.commit()
                c.close()
                await asyncio.sleep(0.14)
                return b"Fresh news digest\n", b""

            proc = MagicMock()
            proc.returncode = 0
            proc.pid = None
            proc.communicate = _create_and_run

            rename_calls = []
            async def _fake_exec(*args, **kwargs):
                if "--print-runtime-command" in args:
                    rp = MagicMock()
                    rp.returncode = 0
                    payload = json.dumps(["python.exe", "-I", "-c", "sys.path.insert(0, 'C:\\\\hermes')"]).encode("utf-8")
                    rp.communicate = AsyncMock(return_value=(payload, b""))
                    return rp
                if len(args) >= 3 and args[1] == "-I" and args[2] == "-c":
                    rename_calls.append((args, kwargs.get("env") or {}))
                    rp = MagicMock()
                    rp.returncode = 0
                    rp.communicate = AsyncMock(return_value=(b"", b""))
                    return rp
                self.assertIn("--source", args)
                idx = args.index("--source")
                self.assertEqual(args[idx + 1], "gui")
                return proc

            async def _on_prog(steps, elapsed):
                progress_events.append((steps, elapsed))

            with patch("src.services.hermes_backend.asyncio.create_subprocess_exec", side_effect=_fake_exec):
                ok, reply, out_sid = await self.backend.send_prompt(
                    "Подбери мировые новости за сегодня",
                    profile="",
                    session_id="",
                    timeout=5.0,
                    idle_timeout=0.35,
                    max_timeout=3.0,
                    poll_interval=0.05,
                    progress_interval=0.08,
                    on_progress=_on_prog,
                )

            self.assertTrue(ok)
            self.assertEqual(reply, "Fresh news digest")
            self.assertEqual(out_sid, "local-live-new-99")
            self.assertGreaterEqual(len(progress_events), 1)
            self.assertEqual(len(rename_calls), 1)
            self.assertEqual(rename_calls[0][1].get("TGMOST_HERMES_SID"), "local-live-new-99")
            self.assertIn("мировые новости", rename_calls[0][1].get("TGMOST_HERMES_TITLE", ""))

        asyncio.run(_run())


class TestV154TopicsCloseAndConcurrency(unittest.IsolatedAsyncioTestCase):
    def setUp(self):
        set_language(DEFAULT_LANGUAGE)
        self.tmp = tempfile.TemporaryDirectory()
        self.base_dir = Path(self.tmp.name) / "app_data"
        self.cfg = ConfigManager(custom_base_dir=str(self.base_dir))
        self.cfg.set("allowed_user_id", 1105081236, auto_save=False)
        self.cfg.set("active_conversation_id", "ag-uuid-1234", auto_save=False)

        self.hermes_home = Path(self.tmp.name) / "hermes"
        hermes_bin = self.hermes_home / "bin" / "hermes.cmd"
        hermes_bin.parent.mkdir(parents=True, exist_ok=True)
        hermes_bin.write_text("@echo off\r\n", encoding="utf-8")

        _init_hermes_db(
            self.hermes_home / "state.db",
            [("def-chat-1", "local", "Default Hermes Chat", "1797200000.0", None, 2, 0, 0, None)],
        )
        _init_hermes_db(
            self.hermes_home / "profiles" / "work" / "state.db",
            [("work-chat-1", "desktop", "Work Trading Audit", "1797300000.0", None, 5, 0, 0, None)],
        )

        b_id = self.cfg.add_bridge_config(
            {
                "name": "Unified Bot",
                "bot_token": "99999:UNIFIED_TOKEN",
                "backend_type": "antigravity",
                "conversation_id": "ag-uuid-1234",
            }
        )
        b_cfg = self.cfg.get_bridge_config(b_id)
        self.bridge = TelegramBridgeCore(self.cfg, bridge_config=b_cfg)
        self.bridge._hermes_backend = HermesBackend(hermes_home=self.hermes_home, hermes_bin=hermes_bin)
        self.bridge.send_telegram_message = AsyncMock(return_value=True)
        self.bridge.send_telegram_message_return_id = AsyncMock(return_value=555)
        self.bridge.edit_telegram_message = AsyncMock(return_value=(True, None))
        self.bridge.edit_message_reply_markup = AsyncMock(return_value=True)
        self.bridge.delete_telegram_message = AsyncMock(return_value=True)
        self.bridge.answer_callback_query = AsyncMock(return_value=True)
        self.bridge.send_chat_action = AsyncMock(return_value=True)
        self.bridge.edit_forum_topic = AsyncMock(return_value=(True, ""))

    def tearDown(self):
        set_language(DEFAULT_LANGUAGE)
        self.tmp.cleanup()

    async def test_hm_close_on_chat_status_lang_and_topics_menus(self):
        # 1. Antigravity /chat views (profiles, all, pin_list, unpin) all have hm_close
        for mode in ("profiles", "all", "pin_list", "unpin"):
            menu = self.bridge.get_inline_chat_menu(view_mode=mode)
            cbs = [b["callback_data"] for r in menu["inline_keyboard"] for b in r]
            self.assertIn("hm_close", cbs, f"hm_close missing in Antigravity /chat view={mode}")

        # 2. Hermes /chat menu has hm_close (and keeps h_ref first on bottom row)
        h_menu = self.bridge.get_inline_chat_menu(backend_type="hermes", hermes_profile="work")
        self.assertEqual(h_menu["inline_keyboard"][-1][0]["callback_data"], "h_ref")
        self.assertEqual(h_menu["inline_keyboard"][-1][1]["callback_data"], "hm_close")

        # 3. /lang menu has hm_close
        _, lang_kb = self.bridge.get_language_menu()
        self.assertIn("hm_close", [b["callback_data"] for r in lang_kb["inline_keyboard"] for b in r])

        # 4. /status menu has tp_menu and hm_close
        await self.bridge.process_update(
            {"message": {"chat": {"id": 1105081236, "type": "private"}, "from": {"id": 1105081236}, "text": "/status"}}
        )
        status_kb = self.bridge.send_telegram_message.call_args.kwargs["reply_markup"]
        status_cbs = [b["callback_data"] for r in status_kb["inline_keyboard"] for b in r]
        self.assertIn("tp_menu", status_cbs)
        self.assertIn("hm_close", status_cbs)

    async def test_tp_auto_creates_topics_and_routes_concurrently_without_blocking(self):
        created_topics = [("⚡ Antigravity", 101), ("🤖 Hermes · default", 102), ("💼 Hermes · work", 103)]
        create_iter = iter(created_topics)

        async def _fake_create_topic(_chat_id, name):
            expected_name, tid = next(create_iter)
            self.assertEqual(name, expected_name)
            return tid, ""

        with patch.object(self.bridge, "create_forum_topic", side_effect=_fake_create_topic):
            await self.bridge.handle_callback_query(
                {
                    "id": "cb_tp_auto",
                    "from": {"id": 1105081236},
                    "message": {"message_id": 10, "chat": {"id": 1105081236}},
                    "data": "tp_auto",
                }
            )

        persisted = self.cfg.get_bridge_config(self.bridge.bridge_id)
        routes = persisted.get("thread_routes", {})
        self.assertEqual(routes["101"]["backend"], "antigravity")
        self.assertEqual(routes["102"]["backend"], "hermes")
        self.assertEqual(routes["102"]["hermes_profile"], "")
        self.assertEqual(routes["103"]["backend"], "hermes")
        self.assertEqual(routes["103"]["hermes_profile"], "work")

        # Verify tp_auto skips creating duplicate topics when already bound
        with patch.object(self.bridge, "create_forum_topic", new=AsyncMock()) as dup_create_mock:
            await self.bridge.handle_callback_query(
                {
                    "id": "cb_tp_auto_2",
                    "from": {"id": 1105081236},
                    "message": {"message_id": 11, "chat": {"id": 1105081236}},
                    "data": "tp_auto",
                }
            )
        dup_create_mock.assert_not_awaited()

        # Verify /chat inside Hermes work topic (103) displays Work Trading Audit, not Antigravity
        self.bridge.send_telegram_message.reset_mock()
        await self.bridge.process_update(
            {
                "message": {
                    "chat": {"id": 1105081236, "type": "private"},
                    "from": {"id": 1105081236},
                    "message_thread_id": 103,
                    "text": "/chat",
                }
            }
        )
        kw = self.bridge.send_telegram_message.call_args.kwargs
        self.assertEqual(kw["message_thread_id"], 103)
        labels = [b["text"] for r in kw["reply_markup"]["inline_keyboard"] for b in r]
        self.assertTrue(any("Work Trading Audit" in lbl for lbl in labels))

        # Non-blocking concurrent routing test:
        # Send slow prompt in Hermes work topic (103), then send Antigravity prompt in topic (101) BEFORE Hermes finishes.
        hermes_gate = asyncio.Event()

        async def _blocking_hermes(prompt, profile="", session_id="", **kwargs):
            await hermes_gate.wait()
            return True, "Audit Finished", "work-chat-1"

        orig_forward = self.bridge.forward_to_agent
        ag_calls = []

        async def _tracking_forward(chat_id, text, conversation_id="", **kwargs):
            if kwargs.get("backend_type") == "hermes":
                return await orig_forward(chat_id, text, conversation_id=conversation_id, **kwargs)
            ag_calls.append((text, kwargs.get("message_thread_id")))
            return True

        self.bridge.send_telegram_message.reset_mock()
        with (
            patch.object(self.bridge._hermes_backend, "send_prompt", side_effect=_blocking_hermes),
            patch.object(self.bridge, "forward_to_agent", side_effect=_tracking_forward),
        ):
            # 1. Dispatch Hermes task in topic 103 (returns immediately)
            await self.bridge.process_update(
                {
                    "message": {
                        "chat": {"id": 1105081236, "type": "private"},
                        "from": {"id": 1105081236},
                        "message_thread_id": 103,
                        "text": "Run audit",
                    }
                }
            )
            # 2. Dispatch Antigravity prompt in topic 101 while Hermes is still blocked on hermes_gate!
            await self.bridge.process_update(
                {
                    "message": {
                        "chat": {"id": 1105081236, "type": "private"},
                        "from": {"id": 1105081236},
                        "message_thread_id": 101,
                        "text": "Ping AG",
                    }
                }
            )
            self.assertEqual(ag_calls, [("Ping AG", 101)])

            # 3. Unblock Hermes and await background task completion
            hermes_gate.set()
            await asyncio.gather(*list(self.bridge.background_tasks), return_exceptions=True)

        # Verify immediate "request accepted" progress message was sent to topic 103 and then cleaned up
        self.bridge.send_telegram_message_return_id.assert_awaited()
        req_call = self.bridge.send_telegram_message_return_id.call_args
        self.assertEqual(req_call.kwargs.get("message_thread_id"), 103)
        self.bridge.delete_telegram_message.assert_awaited_with(1105081236, 555)

        # Hermes answer must land strictly in topic 103
        hermes_reply_calls = [
            c for c in self.bridge.send_telegram_message.call_args_list
            if c.args[1] == "Audit Finished"
        ]
        self.assertEqual(len(hermes_reply_calls), 1)
        self.assertEqual(hermes_reply_calls[0].kwargs.get("message_thread_id"), 103)

    async def test_outbox_routes_antigravity_replies_to_antigravity_topic(self):
        self.bridge._thread_routes = {
            "101": {"backend": "antigravity", "hermes_profile": "", "conversation_id": "ag-uuid-1234"},
            "103": {"backend": "hermes", "hermes_profile": "work", "conversation_id": "work-chat-1"},
        }
        outbox_file = self.bridge.outbox_dir / "reply_topic_test.json"
        outbox_file.write_text(
            json.dumps({"chat_id": 1105081236, "bot": self.bridge.bridge_id, "text": "Antigravity async reply"}),
            encoding="utf-8",
        )

        self.bridge._running = True

        async def _stop_soon():
            for _ in range(40):
                if not outbox_file.exists():
                    break
                await asyncio.sleep(0.05)
            self.bridge._running = False

        await asyncio.gather(self.bridge.outbox_watcher_loop(), _stop_soon())
        self.assertFalse(outbox_file.exists())
        self.bridge.send_telegram_message.assert_awaited()
        call_kw = self.bridge.send_telegram_message.call_args.kwargs
        self.assertEqual(call_kw.get("message_thread_id"), 101)

    async def test_tp_bind_updates_current_topic_binding(self):
        await self.bridge.handle_callback_query(
            {
                "id": "cb_bind",
                "from": {"id": 1105081236},
                "message": {"message_id": 30, "chat": {"id": 1105081236}, "message_thread_id": 777},
                "data": "tp_bind:hermes:work",
            }
        )
        routes = self.cfg.get_bridge_config(self.bridge.bridge_id)["thread_routes"]
        self.assertEqual(routes["777"]["backend"], "hermes")
        self.assertEqual(routes["777"]["hermes_profile"], "work")
        self.assertEqual(self.bridge.send_telegram_message.call_args.kwargs.get("message_thread_id"), 777)


if __name__ == "__main__":
    unittest.main()
