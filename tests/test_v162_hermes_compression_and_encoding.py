"""Regression tests for v1.6.2 Hermes compression-chain tracking and Windows encoding fallback."""

import asyncio
import sqlite3
import sys
import tempfile
import unittest
from pathlib import Path
from unittest.mock import AsyncMock, patch

sys.path.insert(0, str(Path(__file__).resolve().parent.parent / "src"))

from services.hermes_backend import (
    HermesBackend,
    _decode_subprocess_output,
    _resolve_latest_descendant,
)


def _create_sessions_db(db_path: Path) -> sqlite3.Connection:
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
    conn.commit()
    return conn


class _FakeProc:
    def __init__(self, stdout: bytes = b"", stderr: bytes = b"", returncode: int = 0, delay: float = 0.0):
        self._stdout = stdout
        self._stderr = stderr
        self.returncode = returncode
        self._delay = delay
        self.pid = 99999

    async def communicate(self, input=None):
        if self._delay:
            await asyncio.sleep(self._delay)
        return self._stdout, self._stderr

    def kill(self):
        pass

    async def wait(self):
        return self.returncode


class TestV162HermesCompressionAndEncoding(unittest.IsolatedAsyncioTestCase):
    def test_decode_utf8_passthrough(self):
        msg = "Привет, мир! 你好 🌍"
        self.assertEqual(_decode_subprocess_output(msg.encode("utf-8")), msg)

    def test_decode_cp866_windows_error_448(self):
        msg = "Невозможно пройти путь, поскольку он содержит недоверенную точку подключения."
        decoded = _decode_subprocess_output(msg.encode("cp866"))
        if sys.platform == "win32":
            self.assertEqual(decoded, msg)
        else:
            self.assertIsInstance(decoded, str)

    def test_decode_cp1251_russian_error(self):
        msg = "Ошибка запуска процесса: отказано в доступе."
        decoded = _decode_subprocess_output(msg.encode("cp1251"))
        if sys.platform == "win32":
            self.assertEqual(decoded, msg)
        else:
            self.assertIsInstance(decoded, str)

    def test_resolve_descendant_follows_compression_and_ignores_subagents(self):
        with tempfile.TemporaryDirectory() as tmp:
            db = Path(tmp) / "state.db"
            conn = _create_sessions_db(db)
            conn.executemany(
                "INSERT INTO sessions (id, source, title, parent_session_id, end_reason, started_at, message_count) "
                "VALUES (?, ?, ?, ?, ?, ?, ?)",
                [
                    ("root", "desktop", "Root chat", None, "compression", 100.0, 10),
                    ("sub1", "subagent", "Subagent helper", "root", "agent_close", 200.0, 5),
                    ("mid", "gui", None, "root", "compression", 150.0, 8),
                    ("leaf", "local", "Live leaf", "mid", None, 180.0, 12),
                    # Live session with a subagent child must NOT jump to subagent
                    ("sub2", "subagent", "Subagent of leaf", "leaf", "agent_close", 300.0, 3),
                    # Orphan compressed session with no child stays itself
                    ("orphan_comp", "local", "Orphan", None, "compression", 400.0, 4),
                    # Cycle guard
                    ("cyc_a", "local", "A", "cyc_b", "compression", 500.0, 1),
                    ("cyc_b", "local", "B", "cyc_a", "compression", 501.0, 1),
                ],
            )
            conn.commit()

            self.assertEqual(_resolve_latest_descendant(conn, "root"), "leaf")
            self.assertEqual(_resolve_latest_descendant(conn, "mid"), "leaf")
            self.assertEqual(_resolve_latest_descendant(conn, "leaf"), "leaf")
            self.assertEqual(_resolve_latest_descendant(conn, "orphan_comp"), "orphan_comp")
            self.assertIn(_resolve_latest_descendant(conn, "cyc_a"), ("cyc_a", "cyc_b"))
            conn.close()

    def test_list_sessions_hides_superseded_compression_parents(self):
        with tempfile.TemporaryDirectory() as tmp:
            home = Path(tmp)
            db = home / "state.db"
            conn = _create_sessions_db(db)
            conn.executemany(
                "INSERT INTO sessions (id, source, title, parent_session_id, end_reason, started_at, message_count) "
                "VALUES (?, ?, ?, ?, ?, ?, ?)",
                [
                    ("old_comp", "desktop", "Old Snapshot", None, "compression", 100.0, 20),
                    ("mid_comp", "gui", None, "old_comp", "compression", 150.0, 10),
                    ("live_leaf", "local", "Active Chat", "mid_comp", None, 200.0, 12),
                    ("orphan_comp", "local", "Orphan Comp", None, "compression", 190.0, 4),
                    ("standalone", "desktop", "Standalone", None, "cli_close", 180.0, 6),
                ],
            )
            conn.commit()
            conn.close()

            hb = HermesBackend(hermes_home=home)
            ids = [s["session_id"] for s in hb.list_sessions(limit=20)]
            self.assertEqual(ids, ["live_leaf", "orphan_comp", "standalone"])

    async def test_send_prompt_resolves_compression_chain_and_returns_leaf_sid(self):
        with tempfile.TemporaryDirectory() as tmp:
            home = Path(tmp)
            fake_bin = home / "bin" / "hermes.cmd"
            fake_bin.parent.mkdir(parents=True)
            fake_bin.write_text("@echo off\r\n", encoding="utf-8")
            db = home / "state.db"
            conn = _create_sessions_db(db)
            conn.executemany(
                "INSERT INTO sessions (id, source, title, parent_session_id, end_reason, started_at, message_count) "
                "VALUES (?, ?, ?, ?, ?, ?, ?)",
                [
                    ("s_old", "desktop", "Old Title", None, "compression", 100.0, 1),
                    ("s_leaf", "local", "Live Title", "s_old", None, 200.0, 1),
                ],
            )
            conn.execute(
                "INSERT INTO messages (session_id, role, content, timestamp) VALUES (?, ?, ?, ?)",
                ("s_leaf", "user", "hi", 200.0),
            )
            conn.commit()
            conn.close()

            hb = HermesBackend(hermes_home=home, hermes_bin=fake_bin)
            captured_cmds = []

            async def _fake_exec(*args, **kwargs):
                captured_cmds.append(list(args))
                return _FakeProc(stdout="Готово".encode("utf-8"), stderr=b"", returncode=0)

            with patch("services.hermes_backend.asyncio.create_subprocess_exec", side_effect=_fake_exec):
                ok, reply, resolved_sid = await hb.send_prompt("hello", session_id="s_old")

            self.assertTrue(ok)
            self.assertEqual(reply, "Готово")
            self.assertEqual(resolved_sid, "s_leaf")
            self.assertIn("s_leaf", captured_cmds[0])
            self.assertNotIn("s_old", captured_cmds[0])

    async def test_send_prompt_mid_turn_compression_keeps_watchdog_alive_and_recovers(self):
        with tempfile.TemporaryDirectory() as tmp:
            home = Path(tmp)
            fake_bin = home / "bin" / "hermes.cmd"
            fake_bin.parent.mkdir(parents=True)
            fake_bin.write_text("@echo off\r\n", encoding="utf-8")
            db = home / "state.db"
            conn = _create_sessions_db(db)
            conn.execute(
                "INSERT INTO sessions (id, source, title, parent_session_id, end_reason, started_at, message_count) "
                "VALUES (?, ?, ?, ?, ?, ?, ?)",
                ("s_start", "local", "Start", None, None, 1000.0, 1),
            )
            conn.execute(
                "INSERT INTO messages (session_id, role, content, timestamp) VALUES (?, ?, ?, ?)",
                ("s_start", "user", "search", 1000.0),
            )
            conn.commit()
            conn.close()

            hb = HermesBackend(hermes_home=home, hermes_bin=fake_bin)

            async def _compress_later():
                await asyncio.sleep(0.05)
                c = sqlite3.connect(str(db))
                c.execute("UPDATE sessions SET end_reason = 'compression' WHERE id = 's_start'")
                c.execute(
                    "INSERT INTO sessions (id, source, title, parent_session_id, end_reason, started_at, message_count) "
                    "VALUES ('s_child', 'local', 'Start', 's_start', NULL, 2000.0, 1)"
                )
                c.execute(
                    "INSERT INTO messages (session_id, role, content, timestamp) "
                    "VALUES ('s_child', 'assistant', 'Recovered from child', strftime('%s','now') + 5)"
                )
                c.commit()
                c.close()

            async def _slow_exec(*args, **kwargs):
                asyncio.create_task(_compress_later())
                return _FakeProc(delay=10.0)

            with patch("services.hermes_backend.asyncio.create_subprocess_exec", side_effect=_slow_exec):
                ok, reply, resolved_sid = await hb.send_prompt(
                    "search",
                    session_id="s_start",
                    timeout=0.35,
                    idle_timeout=10.0,
                    poll_interval=0.05,
                )

            self.assertTrue(ok)
            self.assertEqual(reply, "Recovered from child")
            self.assertEqual(resolved_sid, "s_child")

    async def test_send_prompt_decodes_cp866_stderr_on_error(self):
        if sys.platform != "win32":
            self.skipTest("Windows CP866 fallback only")
        with tempfile.TemporaryDirectory() as tmp:
            home = Path(tmp)
            fake_bin = home / "bin" / "hermes.cmd"
            fake_bin.parent.mkdir(parents=True)
            fake_bin.write_text("@echo off\r\n", encoding="utf-8")
            hb = HermesBackend(hermes_home=home, hermes_bin=fake_bin)
            err_text = "Невозможно пройти путь, поскольку он содержит недоверенную точку подключения."

            async def _err_exec(*args, **kwargs):
                return _FakeProc(stdout=b"", stderr=err_text.encode("cp866"), returncode=1)

            with patch("services.hermes_backend.asyncio.create_subprocess_exec", side_effect=_err_exec):
                ok, reply, _sid = await hb.send_prompt("test")

            self.assertFalse(ok)
            self.assertEqual(reply, err_text)


if __name__ == "__main__":
    unittest.main()
