"""Tests for v1.6.3 Smart Watchdog (zero-token turn health probing & auto-extension)."""

import asyncio
import json
import os
import sqlite3
import sys
import tempfile
import time
import unittest
from pathlib import Path
from unittest.mock import patch

sys.path.insert(0, str(Path(__file__).resolve().parent.parent / "src"))

from services.hermes_backend import HermesBackend


def _init_db(db_path: Path) -> sqlite3.Connection:
    db_path.parent.mkdir(parents=True, exist_ok=True)
    conn = sqlite3.connect(str(db_path))
    conn.execute(
        """
        CREATE TABLE sessions (
            id TEXT PRIMARY KEY,
            source TEXT,
            title TEXT,
            parent_session_id TEXT,
            end_reason TEXT,
            started_at REAL,
            last_activity_at REAL,
            ended_at REAL,
            message_count INTEGER DEFAULT 0,
            archived INTEGER DEFAULT 0,
            hidden INTEGER DEFAULT 0
        )
        """
    )
    conn.execute(
        """
        CREATE TABLE messages (
            id INTEGER PRIMARY KEY AUTOINCREMENT,
            session_id TEXT,
            role TEXT,
            content TEXT,
            timestamp REAL
        )
        """
    )
    conn.execute(
        """
        CREATE TABLE gateway_heartbeats (
            backend_id TEXT,
            pid INTEGER,
            started_at REAL,
            last_heartbeat REAL,
            profile TEXT,
            host TEXT
        )
        """
    )
    conn.execute(
        """
        CREATE TABLE gateway_routing (
            scope TEXT,
            session_key TEXT,
            entry_json TEXT,
            updated_at REAL
        )
        """
    )
    conn.execute(
        """
        CREATE TABLE session_admissions (
            seq INTEGER PRIMARY KEY AUTOINCREMENT,
            target_session_id TEXT,
            lineage_json TEXT,
            payload_json TEXT,
            status TEXT,
            outcome TEXT,
            transcript_mark INTEGER
        )
        """
    )
    conn.execute(
        """
        CREATE TABLE session_turn_leases (
            conversation_id TEXT,
            holder TEXT,
            acquired_at REAL,
            expires_at REAL
        )
        """
    )
    conn.commit()
    return conn


class _FakeProc:
    def __init__(self, stdout: bytes = b"", stderr: bytes = b"", returncode: int = 0, delay: float = 0.0):
        self._stdout = stdout
        self._stderr = stderr
        self.returncode = returncode
        self._delay = delay
        self.pid = os.getpid()

    async def communicate(self, input=None):
        if self._delay:
            await asyncio.sleep(self._delay)
        return self._stdout, self._stderr

    def kill(self):
        pass

    async def wait(self):
        return self.returncode


class TestV163SmartWatchdog(unittest.IsolatedAsyncioTestCase):
    def setUp(self):
        self.tmp = tempfile.TemporaryDirectory()
        self.home = Path(self.tmp.name) / "hermes"
        self.bin = self.home / "bin" / "hermes.cmd"
        self.bin.parent.mkdir(parents=True, exist_ok=True)
        self.bin.write_text("@echo off\r\n", encoding="utf-8")
        self.db = self.home / "state.db"
        self.hb = HermesBackend(hermes_home=self.home, hermes_bin=self.bin)

    def tearDown(self):
        self.tmp.cleanup()

    def test_probe_detects_alive_turn_via_admission_and_routing(self):
        now = time.time()
        conn = _init_db(self.db)
        conn.execute(
            "INSERT INTO sessions (id, source, title, started_at, message_count) VALUES ('leaf_1', 'local', 'Chat', ?, 1)",
            (now,),
        )
        conn.execute(
            "INSERT INTO gateway_heartbeats VALUES ('def@host:1:x', ?, ?, ?, 'default', 'host')",
            (os.getpid(), now - 60, now - 10),
        )
        conn.execute(
            "INSERT INTO gateway_routing VALUES ('', 'agent:main:local:dm:root_1', ?, ?)",
            (json.dumps({"session_id": "leaf_1", "active_turn_token": None}), now),
        )
        conn.execute(
            "INSERT INTO session_admissions (target_session_id, lineage_json, payload_json, status, outcome, transcript_mark) "
            "VALUES ('root_1', '[\"root_1\"]', '{\"text\":\"find phone\"}', 'running', NULL, 0)"
        )
        conn.commit()
        conn.close()

        probe = self.hb._probe_turn_health(session_id="leaf_1", profile="", start_admission_seq=0, prompt_snippet="find phone")
        self.assertEqual(probe["state"], "alive")
        self.assertTrue(probe["has_active_turn"])

    def test_probe_detects_dead_gateway_by_stale_heartbeat(self):
        now = time.time()
        conn = _init_db(self.db)
        conn.execute(
            "INSERT INTO gateway_heartbeats VALUES ('def@host:1:x', ?, ?, ?, 'default', 'host')",
            (999999, now - 2000, now - 1200),
        )
        conn.commit()
        conn.close()

        with patch("services.hermes_backend._is_pid_alive", return_value=False):
            probe = self.hb._probe_turn_health(session_id="leaf_1", profile="")
        self.assertEqual(probe["state"], "gateway_dead")
        self.assertIn("Шлюз Hermes", probe["reason"])

    def test_probe_detects_terminal_failed_admission(self):
        now = time.time()
        conn = _init_db(self.db)
        conn.execute(
            "INSERT INTO gateway_heartbeats VALUES ('def@host:1:x', ?, ?, ?, 'default', 'host')",
            (os.getpid(), now - 60, now - 5),
        )
        conn.execute(
            "INSERT INTO session_admissions (target_session_id, lineage_json, payload_json, status, outcome, transcript_mark) "
            "VALUES ('s1', '[\"s1\"]', '{\"text\":\"check weather\"}', 'terminal', 'failed', 10)"
        )
        conn.commit()
        conn.close()

        probe = self.hb._probe_turn_health(session_id="s1", profile="", start_admission_seq=0, prompt_snippet="check weather")
        self.assertEqual(probe["state"], "failed")
        self.assertIn("failed", probe["reason"])

    def test_probe_uses_root_heartbeat_for_named_profile(self):
        now = time.time()
        root_conn = _init_db(self.db)
        root_conn.execute(
            "INSERT INTO gateway_heartbeats VALUES ('def@host:1:x', ?, ?, ?, 'default', 'host')",
            (os.getpid(), now - 60, now - 5),
        )
        root_conn.commit()
        root_conn.close()

        prof_db = self.home / "profiles" / "work" / "state.db"
        p_conn = _init_db(prof_db)
        # Stale historical heartbeat inside profile DB must NOT hide fresh root heartbeat
        p_conn.execute(
            "INSERT INTO gateway_heartbeats VALUES ('work@host:9:y', 999999, ?, ?, 'work', 'host')",
            (now - 500000, now - 400000),
        )
        p_conn.execute(
            "INSERT INTO session_turn_leases VALUES ('conv_w', 'holder', ?, ?)",
            (now - 10, now + 600),
        )
        p_conn.commit()
        p_conn.close()

        probe = self.hb._probe_turn_health(session_id="conv_w", profile="work")
        self.assertEqual(probe["state"], "alive")
        self.assertEqual(probe["gateway_pid"], os.getpid())
        self.assertTrue(probe["has_lease"])

    async def test_send_prompt_extends_wait_when_probe_reports_alive(self):
        now = time.time()
        conn = _init_db(self.db)
        conn.execute(
            "INSERT INTO sessions (id, source, title, started_at, message_count) VALUES ('s_live', 'local', 'Live', ?, 1)",
            (now - 10,),
        )
        conn.execute(
            "INSERT INTO gateway_heartbeats VALUES ('def@host:1:x', ?, ?, ?, 'default', 'host')",
            (os.getpid(), now - 60, now - 2),
        )
        conn.execute(
            "INSERT INTO session_admissions (target_session_id, lineage_json, payload_json, status, outcome, transcript_mark) "
            "VALUES ('s_live', '[\"s_live\"]', '{\"text\":\"long task\"}', 'running', NULL, 0)"
        )
        conn.commit()
        conn.close()

        # First admission is BEFORE send_prompt? No, let's insert it right as subprocess starts
        conn = sqlite3.connect(str(self.db))
        conn.execute("DELETE FROM session_admissions")
        conn.commit()
        conn.close()

        extended_calls = []

        async def _on_extend(elapsed: int, reason: str):
            extended_calls.append((elapsed, reason))

        async def _fake_exec(*args, **kwargs):
            c = sqlite3.connect(str(self.db))
            c.execute(
                "INSERT INTO session_admissions (target_session_id, lineage_json, payload_json, status, outcome, transcript_mark) "
                "VALUES ('s_live', '[\"s_live\"]', '{\"text\":\"long task\"}', 'running', NULL, 0)"
            )
            c.commit()
            c.close()
            # Finish slightly AFTER idle_timeout=0.18s (so probe must fire and extend!)
            return _FakeProc(stdout="Финальный ответ".encode("utf-8"), stderr=b"", returncode=0, delay=0.35)

        with patch("services.hermes_backend.asyncio.create_subprocess_exec", side_effect=_fake_exec):
            ok, reply, sid = await self.hb.send_prompt(
                "long task",
                session_id="s_live",
                timeout=1.5,
                idle_timeout=0.18,
                extend_step=0.40,
                max_timeout=2.0,
                poll_interval=0.05,
                on_extend=_on_extend,
            )

        self.assertTrue(ok)
        self.assertEqual(reply, "Финальный ответ")
        self.assertEqual(sid, "s_live")
        self.assertGreaterEqual(len(extended_calls), 1)

    async def test_send_prompt_aborts_early_when_gateway_is_dead(self):
        now = time.time()
        conn = _init_db(self.db)
        conn.execute(
            "INSERT INTO sessions (id, source, title, started_at, message_count) VALUES ('s_dead', 'local', 'Dead', ?, 1)",
            (now - 10,),
        )
        conn.execute(
            "INSERT INTO gateway_heartbeats VALUES ('def@host:1:x', ?, ?, ?, 'default', 'host')",
            (999999, now - 2000, now - 900),
        )
        conn.commit()
        conn.close()

        async def _fake_exec(*args, **kwargs):
            return _FakeProc(delay=10.0)

        with (
            patch("services.hermes_backend.asyncio.create_subprocess_exec", side_effect=_fake_exec),
            patch("services.hermes_backend._is_pid_alive", return_value=False),
        ):
            ok, reply, _sid = await self.hb.send_prompt(
                "dead check",
                session_id="s_dead",
                timeout=5.0,
                idle_timeout=0.15,
                max_timeout=10.0,
                poll_interval=0.05,
            )

        self.assertFalse(ok)
        self.assertIn("Шлюз Hermes не отвечает", reply)


if __name__ == "__main__":
    unittest.main()
