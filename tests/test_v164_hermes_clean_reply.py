"""Tests for v1.6.4 clean Hermes reply extraction (prefer state.db & strip leading CLI diff blocks)."""

import sqlite3
import sys
import tempfile
import time
import unittest
from pathlib import Path
from unittest.mock import patch

sys.path.insert(0, str(Path(__file__).resolve().parent.parent / "src"))

from services.hermes_backend import HermesBackend, _strip_leading_cli_diff_lines


def _init_db(db_path: Path) -> sqlite3.Connection:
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
    def __init__(self, stdout: bytes = b"", stderr: bytes = b"", returncode: int = 0):
        self._stdout = stdout
        self._stderr = stderr
        self.returncode = returncode
        self.pid = 99999

    async def communicate(self, input=None):
        return self._stdout, self._stderr

    def kill(self):
        pass

    async def wait(self):
        return self.returncode


class TestV164HermesCleanReply(unittest.IsolatedAsyncioTestCase):
    def test_strip_leading_cli_diff_keeps_markdown_tables(self):
        lines = [
            "",
            "│ cache\\scratch\\y74_probe.py",
            "│ @@ -0,0 +1,48 @@",
            "│ +import json, re, sys",
            "│ +print('ok')",
            "",
            "Собрал полную картину по Huawei:",
            "| Модель | Цена |",
            "|---|---|",
            "| nova Y74 | 562 |",
        ]
        cleaned = _strip_leading_cli_diff_lines(lines)
        self.assertEqual(cleaned[0], "Собрал полную картину по Huawei:")
        self.assertIn("| Модель | Цена |", cleaned)
        self.assertIn("| nova Y74 | 562 |", cleaned)

    async def test_send_prompt_prefers_clean_state_db_reply_over_noisy_stdout(self):
        with tempfile.TemporaryDirectory() as tmp:
            home = Path(tmp)
            fake_bin = home / "bin" / "hermes.cmd"
            fake_bin.parent.mkdir(parents=True)
            fake_bin.write_text("@echo off\r\n", encoding="utf-8")
            db = home / "state.db"
            conn = _init_db(db)
            t0 = time.time()
            conn.execute(
                "INSERT INTO sessions (id, source, title, started_at, message_count) VALUES ('s1', 'local', 'Phones', ?, 1)",
                (t0 - 10,),
            )
            conn.execute(
                "INSERT INTO messages (session_id, role, content, timestamp) VALUES ('s1', 'user', 'check y74', ?)",
                (t0 - 5,),
            )
            conn.commit()
            conn.close()

            hb = HermesBackend(hermes_home=home, hermes_bin=fake_bin)
            noisy_stdout = (
                "↩️ restored workspace dir: D:\\work\n"
                "│ cache\\scratch\\y74_probe.py\n"
                "│ @@ -0,0 +1,2 @@\n"
                "│ +print(1)\n"
                "Шумный stdout с diff"
            )
            clean_db_text = "Чистый ответ из state.db\n| Модель | Цена |\n| nova Y74 | 562 |"

            async def _fake_exec(*args, **kwargs):
                c = sqlite3.connect(str(db))
                c.execute(
                    "INSERT INTO messages (session_id, role, content, timestamp) VALUES ('s1', 'assistant', ?, ?)",
                    (clean_db_text, time.time() + 1.0),
                )
                c.commit()
                c.close()
                return _FakeProc(stdout=noisy_stdout.encode("utf-8"), stderr=b"", returncode=0)

            with patch("services.hermes_backend.asyncio.create_subprocess_exec", side_effect=_fake_exec):
                ok, reply, sid = await hb.send_prompt("check y74", session_id="s1")

            self.assertTrue(ok)
            self.assertEqual(sid, "s1")
            self.assertEqual(reply, clean_db_text)

    async def test_send_prompt_fallback_strips_leading_cli_diff_when_db_empty(self):
        with tempfile.TemporaryDirectory() as tmp:
            home = Path(tmp)
            fake_bin = home / "bin" / "hermes.cmd"
            fake_bin.parent.mkdir(parents=True)
            fake_bin.write_text("@echo off\r\n", encoding="utf-8")
            hb = HermesBackend(hermes_home=home, hermes_bin=fake_bin)
            noisy_stdout = (
                "│ cache\\scratch\\y74_probe.py\n"
                "│ @@ -0,0 +1,1 @@\n"
                "│ +print('hi')\n"
                "Собрал полную картину.\n"
                "| Модель | Цена |\n"
                "| nova Y74 | 562 |"
            )

            async def _fake_exec(*args, **kwargs):
                return _FakeProc(stdout=noisy_stdout.encode("utf-8"), stderr=b"", returncode=0)

            with patch("services.hermes_backend.asyncio.create_subprocess_exec", side_effect=_fake_exec):
                ok, reply, _sid = await hb.send_prompt("check y74")

            self.assertTrue(ok)
            self.assertTrue(reply.startswith("Собрал полную картину."))
            self.assertNotIn("y74_probe.py", reply)
            self.assertIn("| Модель | Цена |", reply)


if __name__ == "__main__":
    unittest.main()
