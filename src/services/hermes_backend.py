"""
Hermes Agent CLI & SQLite Session Adapter for Telegram Most for Windows (v1.5.8).

Provides read-only discovery of Hermes profiles and human-readable chat titles
from Hermes's local SQLite state databases (`state.db`), plus async prompt
execution via `hermes chat --query-file - --oneshot -Q`.
"""

import asyncio
import hashlib
import inspect
import json
import logging
import os
import re
import shutil
import sqlite3
import subprocess
import sys
import time
from datetime import datetime
from pathlib import Path
from typing import Any, Callable, Dict, List, Optional, Tuple

logger = logging.getLogger("TelegramMost.HermesBackend")

_ANSI_ESCAPE_RE = re.compile(r"\x1b\[[0-9;]*[A-Za-z]")
_SESSION_ID_LINE_RE = re.compile(r"(?im)^\s*session(?:_id|\s+id)\s*:\s*([A-Za-z0-9._:-]+)\s*$")
_WORKSPACE_RESTORED_RE = re.compile(
    r"^\s*(?:[↩↪↳]\ufe0f?\s*)?restored workspace dir\s*:.*$",
    re.IGNORECASE,
)
_CLI_DIFF_LINE_RE = re.compile(r"^\s*\u2502")


def _strip_leading_cli_diff_lines(lines: List[str]) -> List[str]:
    """Removes leading Hermes CLI box-drawing diff blocks ('│ ...') without touching ASCII '|' tables."""
    idx = 0
    n = len(lines)
    while idx < n:
        line = lines[idx]
        if not line.strip():
            idx += 1
            continue
        if _CLI_DIFF_LINE_RE.match(line):
            idx += 1
            continue
        break
    return lines[idx:]
_PROFILE_SAFE_RE = re.compile(r"^[A-Za-z0-9][A-Za-z0-9_.-]{0,63}$")
_SESSION_ID_SAFE_RE = re.compile(r"^[A-Za-z0-9][A-Za-z0-9._:-]{0,127}$")


def _parse_ts(val: Any) -> float:
    """Normalizes Hermes SQLite float or ISO-8601 string timestamps into float seconds."""
    if val is None:
        return 0.0
    if isinstance(val, (int, float)):
        return float(val)
    if isinstance(val, str):
        s = val.strip()
        if not s:
            return 0.0
        try:
            return float(s)
        except ValueError:
            pass
        try:
            return datetime.fromisoformat(s.replace("Z", "+00:00")).timestamp()
        except Exception:
            return 0.0
    return 0.0


def _decode_subprocess_output(raw: Optional[bytes]) -> str:
    """Decodes subprocess bytes as UTF-8 first, falling back to CP866/CP1251 on Windows."""
    if not raw:
        return ""
    try:
        return raw.decode("utf-8")
    except UnicodeDecodeError:
        pass

    utf8_rep = raw.decode("utf-8", errors="replace")
    if sys.platform != "win32":
        return utf8_rep

    def _text_score(text: str) -> Tuple[int, int]:
        good = 0
        bad = 0
        for ch in text:
            o = ord(ch)
            if 0x0430 <= o <= 0x044F or o == 0x0451:  # а-я, ё
                good += 3
            elif 0x0410 <= o <= 0x042F or o == 0x0401:  # А-Я, Ё
                good += 2
            elif ch.isascii() and (ch.isprintable() or ch in "\r\n\t"):
                good += 1
            elif 0x2500 <= o <= 0x259F:  # CP866 box-drawing chars
                bad += 3
            elif o == 0xFFFD:
                bad += 5
            elif 0x4E00 <= o <= 0x9FFF:  # CJK (for valid UTF-8 with a truncated byte)
                good += 2
            else:
                bad += 1
        return (good - bad, -bad)

    best_text = utf8_rep
    best_score = _text_score(utf8_rep)
    for enc in ("cp866", "cp1251"):
        try:
            decoded = raw.decode(enc)
        except UnicodeDecodeError:
            continue
        sc = _text_score(decoded)
        if sc > best_score:
            best_score = sc
            best_text = decoded
    return best_text


def _resolve_latest_descendant(
    conn: sqlite3.Connection,
    sid: str,
    cols: Optional[set] = None,
    max_depth: int = 32,
) -> str:
    """Follows compression parent_session_id links to the live leaf session, ignoring subagent/cron/tool children."""
    cur = (sid or "").strip()
    if not cur:
        return ""
    if cols is None:
        cols = {row[1] for row in conn.execute("PRAGMA table_info(sessions)").fetchall()}
    if "parent_session_id" not in cols or "end_reason" not in cols:
        return cur

    has_source = "source" in cols
    has_started = "started_at" in cols
    visited = {cur}
    for _ in range(max_depth):
        row = conn.execute("SELECT end_reason FROM sessions WHERE id = ? LIMIT 1", (cur,)).fetchone()
        if not row or str(row[0] or "").strip() != "compression":
            break
        where = "parent_session_id = ?"
        if has_source:
            where += " AND (source IS NULL OR source NOT IN ('subagent', 'cron', 'tool'))"
        select_fields = "id, started_at, rowid" if has_started else "id, 0, rowid"
        children = conn.execute(
            f"SELECT {select_fields} FROM sessions WHERE {where} ORDER BY rowid DESC LIMIT 10",
            (cur,),
        ).fetchall()
        if not children:
            break
        best_child = max(
            children,
            key=lambda r: (_parse_ts(r[1]), int(r[2] or 0)),
        )
        next_sid = str(best_child[0] or "").strip()
        if not next_sid or next_sid in visited:
            break
        visited.add(next_sid)
        cur = next_sid
    return cur


def _is_pid_alive(pid: int) -> bool:
    """Checks whether a numeric OS PID is currently running (best-effort via psutil)."""
    if not isinstance(pid, int) or pid <= 0:
        return False
    try:
        import psutil  # type: ignore
        return bool(psutil.pid_exists(pid))
    except Exception:
        return True


def _clean_title(raw: Optional[str], fallback_sid: str = "", max_len: int = 42) -> str:
    """Normalizes a session title for compact Telegram/Tkinter labels."""
    text = re.sub(r"\s+", " ", (raw or "")).strip()
    if not text:
        return f"Chat {fallback_sid[:12]}" if fallback_sid else "New Chat"
    if len(text) > max_len:
        return text[: max_len - 1].rstrip() + "…"
    return text


def _get_first_user_message(
    conn: sqlite3.Connection,
    sid: str,
    has_messages_table: Optional[bool] = None,
) -> str:
    """Returns the first non-empty user message for sid as a fallback title, or ''."""
    if not sid:
        return ""
    try:
        if has_messages_table is None:
            has_messages_table = bool(
                conn.execute(
                    "SELECT 1 FROM sqlite_master WHERE type='table' AND name='messages' LIMIT 1"
                ).fetchone()
            )
        if not has_messages_table:
            return ""
        row = conn.execute(
            "SELECT content FROM messages "
            "WHERE session_id = ? AND role = 'user' AND content IS NOT NULL AND TRIM(content) != '' "
            "ORDER BY id ASC LIMIT 1",
            (sid,),
        ).fetchone()
        if row and row[0]:
            return re.sub(r"\s+", " ", str(row[0])).strip()
    except Exception:
        pass
    return ""


class HermesBackend:
    """Adapter for interacting with local Hermes Agent profiles, sessions, and CLI."""

    def __init__(
        self,
        hermes_home: Optional[Path] = None,
        hermes_bin: Optional[Path] = None,
    ) -> None:
        if hermes_home is not None:
            self.hermes_home = Path(hermes_home)
        else:
            env_home = os.environ.get("HERMES_HOME", "").strip()
            if env_home:
                self.hermes_home = Path(env_home)
            else:
                local_app_data = os.environ.get("LOCALAPPDATA", "").strip()
                self.hermes_home = (
                    Path(local_app_data) / "hermes"
                    if local_app_data
                    else Path.home() / ".hermes"
                )

        if hermes_bin is not None:
            self.hermes_bin: Optional[Path] = Path(hermes_bin)
        else:
            candidate = self.hermes_home / "bin" / ("hermes.cmd" if sys.platform == "win32" else "hermes")
            if candidate.exists():
                self.hermes_bin = candidate
            else:
                found = shutil.which("hermes")
                self.hermes_bin = Path(found) if found else None
        self._cached_runtime: Optional[Tuple[str, str]] = None
        self._runtime_lock: Optional[asyncio.Lock] = None

    @staticmethod
    def session_token(session_id: str) -> str:
        """Returns a deterministic 16-char hex token fitting Telegram's 64-byte callback_data."""
        return hashlib.sha1(session_id.encode("utf-8")).hexdigest()[:16]

    def get_profile_home(self, profile: str = "") -> Path:
        """Resolves HERMES_HOME directory for 'default' or a named profile."""
        p = (profile or "").strip()
        if not p or p.lower() == "default":
            return self.hermes_home
        if not _PROFILE_SAFE_RE.match(p) or ".." in p:
            raise ValueError(f"Invalid Hermes profile name: {p!r}")
        return self.hermes_home / "profiles" / p

    def get_current_model_info(self, profile: str = "") -> Tuple[str, str]:
        """Reads active (provider, model) directly from the Hermes profile's config.yaml."""
        try:
            cfg_path = self.get_profile_home(profile) / "config.yaml"
        except ValueError:
            return "", ""
        if not cfg_path.exists():
            return "", ""
        try:
            raw = cfg_path.read_text(encoding="utf-8", errors="replace")
        except Exception as e:
            logger.debug(f"Could not read Hermes config.yaml at {cfg_path}: {e}")
            return "", ""

        try:
            import yaml  # type: ignore
            data = yaml.safe_load(raw) or {}
            if isinstance(data, dict):
                mc = data.get("model")
                if isinstance(mc, dict):
                    return str(mc.get("provider") or "").strip(), str(mc.get("default") or "").strip()
        except Exception:
            pass

        # Fallback regex parse inside top-level `model:` section
        prov_m = re.search(r"(?m)^model:\s*\n(?:[ \t]+.*\n)*?[ \t]+provider:\s*['\"]?([^\r\n'\"#]+)", raw)
        mod_m = re.search(r"(?m)^model:\s*\n(?:[ \t]+.*\n)*?[ \t]+default:\s*['\"]?([^\r\n'\"#]+)", raw)
        return (
            prov_m.group(1).strip() if prov_m else "",
            mod_m.group(1).strip() if mod_m else "",
        )

    def list_profiles(self) -> List[str]:
        """Lists 'default' plus valid subdirectory names under <hermes_home>/profiles."""
        profiles = ["default"]
        profiles_dir = self.hermes_home / "profiles"
        try:
            if profiles_dir.is_dir():
                extra = sorted(
                    d.name
                    for d in profiles_dir.iterdir()
                    if d.is_dir() and not d.name.startswith(".") and _PROFILE_SAFE_RE.match(d.name)
                )
                profiles.extend(extra)
        except Exception as e:
            logger.debug(f"Could not enumerate Hermes profiles: {e}")
        return profiles

    def get_state_db_path(self, profile: str = "") -> Path:
        """Resolves state.db path safely for 'default' or a named Hermes profile."""
        return self.get_profile_home(profile) / "state.db"

    def _connect_ro(self, db_path: Path) -> sqlite3.Connection:
        raw_posix = db_path.resolve().as_posix()
        safe_uri = raw_posix.replace("%", "%25").replace("#", "%23").replace("?", "%3F")
        return sqlite3.connect(f"file:{safe_uri}?mode=ro", uri=True, timeout=3.0)

    def list_sessions(
        self,
        profile: str = "",
        limit: int = 30,
        include_cron: bool = False,
    ) -> List[Dict[str, Any]]:
        """Reads recent human-readable Hermes sessions from state.db (read-only)."""
        try:
            db_path = self.get_state_db_path(profile)
        except ValueError as e:
            logger.warning(str(e))
            return []

        if not db_path.exists():
            return []

        sessions: List[Dict[str, Any]] = []
        conn: Optional[sqlite3.Connection] = None
        try:
            conn = self._connect_ro(db_path)
            cols = {
                row[1]
                for row in conn.execute("PRAGMA table_info(sessions)").fetchall()
            }
            if not {"id", "started_at"}.issubset(cols):
                return []

            select_cols = ["id", "started_at"]
            for opt in ("source", "title", "message_count", "archived", "hidden", "last_activity_at", "ended_at"):
                if opt in cols:
                    select_cols.append(opt)

            where_clauses: List[str] = []
            if "archived" in cols:
                where_clauses.append("(archived IS NULL OR archived = 0)")
            if "hidden" in cols:
                where_clauses.append("(hidden IS NULL OR hidden = 0)")
            if not include_cron and "source" in cols:
                where_clauses.append("(source IS NULL OR source NOT IN ('cron', 'subagent', 'oneshot', 'tool'))")
            if "end_reason" in cols and "parent_session_id" in cols:
                child_src_guard = (
                    " AND (c.source IS NULL OR c.source NOT IN ('subagent', 'cron', 'tool'))"
                    if "source" in cols
                    else ""
                )
                where_clauses.append(
                    "NOT (COALESCE(end_reason, '') = 'compression' AND EXISTS ("
                    "SELECT 1 FROM sessions c WHERE c.parent_session_id = sessions.id"
                    f"{child_src_guard}))"
                )
            if "message_count" in cols:
                if "title" in cols:
                    where_clauses.append("((message_count IS NOT NULL AND message_count > 0) OR (title IS NOT NULL AND TRIM(title) != ''))")
                else:
                    where_clauses.append("(message_count IS NOT NULL AND message_count > 0)")

            where_sql = f" WHERE {' AND '.join(where_clauses)}" if where_clauses else ""
            # Fetch a generous raw window, then sort accurately across mixed float/ISO timestamps in Python
            fetch_cap = max(limit * 4, 120)
            sql = (
                f"SELECT {', '.join(select_cols)} FROM sessions{where_sql} "
                f"ORDER BY rowid DESC LIMIT ?"
            )
            cur = conn.execute(sql, (fetch_cap,))
            col_idx = {name: idx for idx, name in enumerate(select_cols)}
            has_msgs_tbl = bool(
                conn.execute(
                    "SELECT 1 FROM sqlite_master WHERE type='table' AND name='messages' LIMIT 1"
                ).fetchone()
            )

            parsed: List[Tuple[float, Dict[str, Any]]] = []
            for row in cur.fetchall():
                sid = str(row[col_idx["id"]] or "").strip()
                if not sid:
                    continue
                started_ts = _parse_ts(row[col_idx["started_at"]])
                activity_ts = (
                    _parse_ts(row[col_idx["last_activity_at"]])
                    if "last_activity_at" in col_idx
                    else 0.0
                )
                ended_ts = (
                    _parse_ts(row[col_idx["ended_at"]])
                    if "ended_at" in col_idx
                    else 0.0
                )
                sort_ts = max(started_ts, activity_ts, ended_ts)

                raw_title = row[col_idx["title"]] if "title" in col_idx else None
                if not raw_title or not str(raw_title).strip():
                    raw_title = _get_first_user_message(conn, sid, has_messages_table=has_msgs_tbl)
                title = _clean_title(raw_title, fallback_sid=sid, max_len=42)
                display_name = f"💬 {title}"
                if len(display_name) > 46:
                    display_name = display_name[:45].rstrip() + "…"

                source = (row[col_idx["source"]] if "source" in col_idx else "local") or "local"
                msg_count = int((row[col_idx["message_count"]] if "message_count" in col_idx else 0) or 0)

                parsed.append((
                    sort_ts,
                    {
                        "session_id": sid,
                        "title": title,
                        "display_name": display_name,
                        "source": str(source),
                        "started_at": sort_ts,
                        "message_count": msg_count,
                    },
                ))

            parsed.sort(key=lambda item: item[0], reverse=True)
            sessions = [item[1] for item in parsed[:limit]]
        except Exception as e:
            logger.warning(f"Failed to read Hermes sessions from {db_path}: {e}")
        finally:
            if conn is not None:
                try:
                    conn.close()
                except Exception:
                    pass
        return sessions

    def _get_stored_session_title(self, session_id: str, profile: str = "") -> str:
        """Returns raw sessions.title or first user message from state.db (read-only), or ''."""
        sid = (session_id or "").strip()
        if not sid:
            return ""
        try:
            db_path = self.get_state_db_path(profile)
        except ValueError:
            return ""
        if not db_path.exists():
            return ""
        conn: Optional[sqlite3.Connection] = None
        try:
            conn = self._connect_ro(db_path)
            row = conn.execute("SELECT title FROM sessions WHERE id = ? LIMIT 1", (sid,)).fetchone()
            if row and row[0] and str(row[0]).strip():
                return re.sub(r"\s+", " ", str(row[0])).strip()
            return _get_first_user_message(conn, sid)
        except Exception as e:
            logger.debug(f"Could not read stored Hermes title for {sid}: {e}")
            return ""
        finally:
            if conn is not None:
                try:
                    conn.close()
                except Exception:
                    pass

    def get_session_title(self, session_id: str, profile: str = "") -> str:
        """Returns a compact title (<=36 chars) for the given session_id, falling back to first user message."""
        sid = (session_id or "").strip()
        if not sid:
            return ""
        try:
            db_path = self.get_state_db_path(profile)
        except ValueError:
            return sid[:16]
        if not db_path.exists():
            return sid[:16]

        conn: Optional[sqlite3.Connection] = None
        try:
            conn = self._connect_ro(db_path)
            row = conn.execute("SELECT title FROM sessions WHERE id = ? LIMIT 1", (sid,)).fetchone()
            raw_title = str(row[0]).strip() if (row and row[0]) else ""
            if not raw_title:
                raw_title = _get_first_user_message(conn, sid)
            if raw_title:
                return _clean_title(raw_title, fallback_sid=sid, max_len=36)
        except Exception as e:
            logger.debug(f"Could not resolve Hermes session title for {sid}: {e}")
        finally:
            if conn is not None:
                try:
                    conn.close()
                except Exception:
                    pass
        return sid[:16]

    def _get_latest_message_id(self, session_id: str, profile: str = "") -> int:
        """Returns the highest messages.id recorded for session_id in state.db (read-only)."""
        sid = (session_id or "").strip()
        if not sid:
            return 0
        try:
            db_path = self.get_state_db_path(profile)
        except ValueError:
            return 0
        if not db_path.exists():
            return 0

        conn: Optional[sqlite3.Connection] = None
        try:
            conn = self._connect_ro(db_path)
            row = conn.execute(
                "SELECT COALESCE(MAX(id), 0) FROM messages WHERE session_id = ?",
                (sid,),
            ).fetchone()
            return int(row[0] or 0) if row else 0
        except Exception as e:
            logger.debug(f"Could not query latest message id for {sid}: {e}")
            return 0
        finally:
            if conn is not None:
                try:
                    conn.close()
                except Exception:
                    pass

    def resolve_active_session_id(self, session_id: str, profile: str = "") -> str:
        """Resolves a session_id to its latest non-superseded compression descendant (read-only)."""
        sid = (session_id or "").strip()
        if not sid:
            return ""
        try:
            db_path = self.get_state_db_path(profile)
        except ValueError:
            return sid
        if not db_path.exists():
            return sid
        conn: Optional[sqlite3.Connection] = None
        try:
            conn = self._connect_ro(db_path)
            return _resolve_latest_descendant(conn, sid)
        except Exception as e:
            logger.debug(f"Could not resolve active descendant for {sid}: {e}")
            return sid
        finally:
            if conn is not None:
                try:
                    conn.close()
                except Exception:
                    pass

    def _get_active_session_snapshot(self, session_id: str, profile: str = "") -> Tuple[str, int, float, int]:
        """Resolves compression descendants and returns (active_sid, max_msg_id, latest_msg_ts, msg_count) in one read."""
        sid = (session_id or "").strip()
        if not sid:
            return "", 0, 0.0, 0
        try:
            db_path = self.get_state_db_path(profile)
        except ValueError:
            return sid, 0, 0.0, 0
        if not db_path.exists():
            return sid, 0, 0.0, 0

        conn: Optional[sqlite3.Connection] = None
        try:
            conn = self._connect_ro(db_path)
            active_sid = _resolve_latest_descendant(conn, sid)
            agg = conn.execute(
                "SELECT COALESCE(MAX(id), 0), COUNT(*) FROM messages WHERE session_id = ?",
                (active_sid,),
            ).fetchone()
            max_id = int(agg[0] or 0) if agg else 0
            count = int(agg[1] or 0) if agg else 0
            latest_ts = 0.0
            if max_id > 0:
                ts_row = conn.execute(
                    "SELECT timestamp FROM messages WHERE session_id = ? ORDER BY id DESC LIMIT 1",
                    (active_sid,),
                ).fetchone()
                if ts_row:
                    latest_ts = _parse_ts(ts_row[0])
            return active_sid, max_id, latest_ts, count
        except Exception as e:
            logger.debug(f"Could not query activity snapshot for {sid}: {e}")
            return sid, 0, 0.0, 0
        finally:
            if conn is not None:
                try:
                    conn.close()
                except Exception:
                    pass

    def _get_session_activity_snapshot(self, session_id: str, profile: str = "") -> Tuple[int, float, int]:
        """Returns (max_msg_id, latest_msg_ts, msg_count) for the active session (following compression links)."""
        _active_sid, max_id, latest_ts, count = self._get_active_session_snapshot(session_id, profile=profile)
        return max_id, latest_ts, count

    def _get_latest_assistant_reply(
        self,
        session_id: str,
        after_msg_id: int = 0,
        profile: str = "",
        min_timestamp: float = 0.0,
        prev_max_ts: float = 0.0,
    ) -> str:
        """Recovers the latest non-empty assistant reply written strictly after the latest user prompt."""
        sid = (session_id or "").strip()
        if not sid:
            return ""
        try:
            db_path = self.get_state_db_path(profile)
        except ValueError:
            return ""
        if not db_path.exists():
            return ""

        conn: Optional[sqlite3.Connection] = None
        try:
            conn = self._connect_ro(db_path)
            active_sid = _resolve_latest_descendant(conn, sid)
            last_user_row = conn.execute(
                "SELECT id, timestamp FROM messages WHERE session_id = ? AND role = 'user' ORDER BY id DESC LIMIT 1",
                (active_sid,),
            ).fetchone()
            last_user_id = int(last_user_row[0] or 0) if last_user_row else 0
            last_user_ts = _parse_ts(last_user_row[1]) if last_user_row else 0.0
            min_id = max(int(after_msg_id or 0), last_user_id)

            rows = conn.execute(
                """
                SELECT id, content, timestamp FROM messages
                WHERE session_id = ? AND id > ? AND role = 'assistant'
                  AND content IS NOT NULL AND TRIM(content) != ''
                ORDER BY id DESC LIMIT 5
                """,
                (active_sid, min_id),
            ).fetchall()
            for row in rows:
                if not row or not row[1]:
                    continue
                ts_val = _parse_ts(row[2])
                if ts_val > 0.0:
                    if prev_max_ts > 0.0 and ts_val < prev_max_ts:
                        continue
                    if last_user_ts > 0.0 and ts_val < (last_user_ts - 2.0):
                        continue
                    if min_timestamp > 0.0 and ts_val >= 1_000_000_000.0 and ts_val < (min_timestamp - 2.0):
                        continue
                return str(row[1]).strip()
        except Exception as e:
            logger.debug(f"Could not read assistant reply from state.db for {sid}: {e}")
        finally:
            if conn is not None:
                try:
                    conn.close()
                except Exception:
                    pass
        return ""

    async def _terminate_process_tree(self, proc: Any) -> None:
        """Terminates Hermes CLI and any child processes without hanging on inherited pipes."""
        pid = getattr(proc, "pid", None)
        returncode = getattr(proc, "returncode", None)
        if sys.platform == "win32" and isinstance(pid, int) and pid > 0 and returncode is None:
            try:
                tk = await asyncio.create_subprocess_exec(
                    "taskkill",
                    "/F",
                    "/T",
                    "/PID",
                    str(pid),
                    stdout=asyncio.subprocess.DEVNULL,
                    stderr=asyncio.subprocess.DEVNULL,
                    creationflags=subprocess.CREATE_NO_WINDOW,
                )
                await asyncio.wait_for(tk.wait(), timeout=5.0)
            except Exception:
                pass
        try:
            proc.kill()
        except Exception:
            pass
        for pipe_attr in ("stdin", "stdout", "stderr"):
            pipe = getattr(proc, pipe_attr, None)
            if pipe is not None:
                try:
                    pipe.close()
                except Exception:
                    pass
        try:
            wait_res = proc.wait()
            if inspect.isawaitable(wait_res):
                await asyncio.wait_for(wait_res, timeout=3.0)
        except Exception:
            pass

    def _discover_new_session_id(
        self,
        profile: str = "",
        started_ts: float = 0.0,
        prev_latest_sid: Optional[str] = None,
    ) -> str:
        """Discovers a newly created Hermes session_id in state.db while a new-chat turn is running."""
        try:
            db_path = self.get_state_db_path(profile)
        except ValueError:
            return ""
        if not db_path.exists():
            return ""

        conn: Optional[sqlite3.Connection] = None
        try:
            conn = self._connect_ro(db_path)
            cols = {row[1] for row in conn.execute("PRAGMA table_info(sessions)").fetchall()}
            if not {"id", "started_at"}.issubset(cols):
                return ""
            where_clauses: List[str] = []
            if "archived" in cols:
                where_clauses.append("(archived IS NULL OR archived = 0)")
            if "hidden" in cols:
                where_clauses.append("(hidden IS NULL OR hidden = 0)")
            if "source" in cols:
                where_clauses.append("(source IS NULL OR source NOT IN ('cron', 'subagent', 'oneshot', 'tool'))")
            where_sql = f" WHERE {' AND '.join(where_clauses)}" if where_clauses else ""
            rows = conn.execute(
                f"SELECT id, started_at FROM sessions{where_sql} ORDER BY rowid DESC LIMIT 5"
            ).fetchall()
            for r in rows:
                cand_id = str(r[0] or "").strip()
                if not cand_id or cand_id == prev_latest_sid:
                    continue
                s_ts = _parse_ts(r[1])
                if started_ts > 0.0 and s_ts >= 1_000_000_000.0 and s_ts < (started_ts - 5.0):
                    continue
                return cand_id
        except Exception as e:
            logger.debug(f"Could not discover new Hermes session_id: {e}")
        finally:
            if conn is not None:
                try:
                    conn.close()
                except Exception:
                    pass
        return ""

    async def _ensure_session_title(self, session_id: str, prompt: str, profile: str = "") -> None:
        """Assigns a clean human-readable title to a newly created untitled session in state.db."""
        sid = (session_id or "").strip()
        if not sid or not _SESSION_ID_SAFE_RE.match(sid) or not self.hermes_bin or not self.hermes_bin.exists():
            return
        try:
            profile_home = self.get_profile_home(profile)
            db_path = profile_home / "state.db"
        except ValueError:
            return
        if not db_path.exists():
            return

        needs_title = False
        def _check_needs_title() -> bool:
            conn: Optional[sqlite3.Connection] = None
            try:
                conn = self._connect_ro(db_path)
                row = conn.execute("SELECT title FROM sessions WHERE id = ? LIMIT 1", (sid,)).fetchone()
                return bool(row is not None and (not row[0] or not str(row[0]).strip()))
            except Exception:
                return False
            finally:
                if conn is not None:
                    try:
                        conn.close()
                    except Exception:
                        pass

        needs_title = await asyncio.to_thread(_check_needs_title)

        if not needs_title:
            return

        clean_title = " ".join((prompt or "").replace("\r", " ").replace("\n", " ").split()).strip()
        if not clean_title:
            return
        if len(clean_title) > 48:
            clean_title = clean_title[:47].rstrip() + "…"

        runtime = await self._resolve_runtime()
        if runtime:
            py_exe, agent_dir = runtime
            script = (
                "import os, sqlite3, sys\n"
                f"sys.path.insert(0, {agent_dir!r})\n"
                "sid = os.environ['TGMOST_HERMES_SID']\n"
                "title = os.environ['TGMOST_HERMES_TITLE']\n"
                "try:\n"
                "    from hermes_state import SessionDB\n"
                "    db = SessionDB()\n"
                "    db.set_session_title(sid, title)\n"
                "except Exception:\n"
                "    dbp = os.path.join(os.environ['HERMES_HOME'], 'state.db')\n"
                "    conn = sqlite3.connect(dbp, timeout=5.0)\n"
                "    conn.execute(\"UPDATE sessions SET title = ? WHERE id = ? AND (title IS NULL OR TRIM(title) = '')\", (title, sid))\n"
                "    conn.commit()\n"
                "    conn.close()\n"
            )
            env = os.environ.copy()
            env["HERMES_HOME"] = str(profile_home)
            env["TGMOST_HERMES_SID"] = sid
            env["TGMOST_HERMES_TITLE"] = clean_title
            creationflags = subprocess.CREATE_NO_WINDOW if sys.platform == "win32" else 0
            proc: Optional[Any] = None
            try:
                proc = await asyncio.create_subprocess_exec(
                    py_exe, "-I", "-c", script,
                    env=env,
                    stdout=asyncio.subprocess.DEVNULL,
                    stderr=asyncio.subprocess.DEVNULL,
                    creationflags=creationflags,
                )
                await asyncio.wait_for(proc.communicate(), timeout=8.0)
                return
            except asyncio.CancelledError:
                if proc is not None:
                    await self._terminate_process_tree(proc)
                raise
            except FileNotFoundError:
                self._cached_runtime = None
                if proc is not None:
                    await self._terminate_process_tree(proc)
                logger.debug(f"Hermes runtime missing while renaming session {sid}; falling back to SQLite")
            except Exception as e:
                if proc is not None:
                    await self._terminate_process_tree(proc)
                logger.debug(f"Could not auto-rename Hermes session {sid} via runtime: {e}; falling back to SQLite")

        def _sqlite_fallback_rename() -> None:
            w_conn: Optional[sqlite3.Connection] = None
            try:
                w_conn = sqlite3.connect(str(db_path), timeout=5.0)
                w_conn.execute(
                    "UPDATE sessions SET title = ? WHERE id = ? AND (title IS NULL OR TRIM(title) = '')",
                    (clean_title, sid),
                )
                w_conn.commit()
            finally:
                if w_conn is not None:
                    w_conn.close()

        try:
            await asyncio.to_thread(_sqlite_fallback_rename)
        except Exception as e:
            logger.debug(f"Could not auto-rename Hermes session {sid}: {e}")

    def _get_latest_admission_seq(self, profile: str = "") -> int:
        """Returns MAX(seq) from session_admissions in state.db (read-only), or 0 if unavailable."""
        try:
            db_path = self.get_state_db_path(profile)
        except ValueError:
            return 0
        if not db_path.exists():
            return 0
        conn: Optional[sqlite3.Connection] = None
        try:
            conn = self._connect_ro(db_path)
            has_tbl = conn.execute(
                "SELECT 1 FROM sqlite_master WHERE type='table' AND name='session_admissions' LIMIT 1"
            ).fetchone()
            if not has_tbl:
                return 0
            row = conn.execute("SELECT COALESCE(MAX(seq), 0) FROM session_admissions").fetchone()
            return int(row[0] or 0) if row else 0
        except Exception as e:
            logger.debug(f"Could not query latest admission seq: {e}")
            return 0
        finally:
            if conn is not None:
                try:
                    conn.close()
                except Exception:
                    pass

    def _probe_turn_health(
        self,
        session_id: str = "",
        profile: str = "",
        start_admission_seq: int = 0,
        prompt_snippet: str = "",
        heartbeat_stale_seconds: float = 300.0,
    ) -> Dict[str, Any]:
        """Read-only liveness probe against Hermes state.db (0 tokens, no LLM call).

        Returns dict with state in: 'alive', 'completed', 'failed', 'gateway_dead', 'unknown'.
        """
        result: Dict[str, Any] = {
            "state": "unknown",
            "reason": "",
            "gateway_pid": None,
            "gateway_age_s": None,
            "admission_status": "",
            "admission_outcome": "",
            "has_lease": False,
            "has_active_turn": False,
        }
        now = time.time()
        prof_name = (profile or "").strip() or "default"
        sid = (session_id or "").strip()
        snippet = re.sub(r"\s+", " ", (prompt_snippet or "")).strip()[:28]

        try:
            db_path = self.get_state_db_path(profile)
        except ValueError:
            return result
        root_db_path = self.hermes_home / "state.db"

        # 1. Check gateway heartbeat across profile DB and root default DB, choosing the freshest entry
        gateway_alive: Optional[bool] = None
        hb_pid: Optional[int] = None
        hb_age: Optional[float] = None
        best_hb_ts: float = -1.0
        checked_hb_paths: List[Path] = []
        for cand in (db_path, root_db_path):
            if cand.exists() and cand not in checked_hb_paths:
                checked_hb_paths.append(cand)
        for cand in checked_hb_paths:
            conn_hb: Optional[sqlite3.Connection] = None
            try:
                conn_hb = self._connect_ro(cand)
                has_hb = conn_hb.execute(
                    "SELECT 1 FROM sqlite_master WHERE type='table' AND name='gateway_heartbeats' LIMIT 1"
                ).fetchone()
                if not has_hb:
                    continue
                row = conn_hb.execute(
                    "SELECT pid, last_heartbeat, profile FROM gateway_heartbeats "
                    "ORDER BY last_heartbeat DESC LIMIT 1"
                ).fetchone()
                if row:
                    cand_ts = _parse_ts(row[1])
                    if cand_ts > best_hb_ts:
                        best_hb_ts = cand_ts
                        hb_pid = int(row[0]) if row[0] is not None else None
                        hb_age = max(0.0, now - cand_ts) if cand_ts > 0.0 else 999999.0
                        pid_ok = _is_pid_alive(hb_pid) if hb_pid else True
                        gateway_alive = bool(pid_ok and hb_age <= float(heartbeat_stale_seconds))
                        result["gateway_pid"] = hb_pid
                        result["gateway_age_s"] = round(hb_age, 1)
                        if gateway_alive:
                            break
            except Exception as e:
                logger.debug(f"Could not read gateway_heartbeats from {cand}: {e}")
            finally:
                if conn_hb is not None:
                    try:
                        conn_hb.close()
                    except Exception:
                        pass

        if gateway_alive is False:
            pid_part = f"PID {hb_pid}, " if hb_pid else ""
            age_part = f"пульс {int(hb_age)}s назад" if hb_age is not None else "пульс отсутствует"
            result["state"] = "gateway_dead"
            result["reason"] = f"Шлюз Hermes не отвечает ({pid_part}{age_part})"
            return result

        if not db_path.exists():
            return result

        # 2. Check routing, admissions, and active turn leases in profile DB
        conn: Optional[sqlite3.Connection] = None
        try:
            conn = self._connect_ro(db_path)
            tables = {
                r[0]
                for r in conn.execute("SELECT name FROM sqlite_master WHERE type='table'").fetchall()
            }
            active_sid = _resolve_latest_descendant(conn, sid) if sid else ""
            match_ids = {x for x in (sid, active_sid) if x}

            if "gateway_routing" in tables and match_ids:
                for mid in list(match_ids):
                    like_pat = f"%{mid}%"
                    try:
                        r_rows = conn.execute(
                            "SELECT session_key, entry_json FROM gateway_routing "
                            "WHERE session_key LIKE ? OR entry_json LIKE ? LIMIT 10",
                            (like_pat, like_pat),
                        ).fetchall()
                    except Exception:
                        r_rows = []
                    for skey, entry_raw in r_rows:
                        if skey:
                            skey_s = str(skey).strip()
                            match_ids.add(skey_s)
                            if ":" in skey_s:
                                match_ids.add(skey_s.rsplit(":", 1)[-1])
                        if entry_raw:
                            try:
                                entry = json.loads(str(entry_raw))
                                if isinstance(entry, dict):
                                    if entry.get("active_turn_token") or entry.get("active_turn_started_at"):
                                        result["has_active_turn"] = True
                                    esid = str(entry.get("session_id") or "").strip()
                                    if esid:
                                        match_ids.add(esid)
                            except Exception:
                                pass

            if "session_admissions" in tables:
                try:
                    adm_rows = conn.execute(
                        "SELECT target_session_id, lineage_json, payload_json, status, outcome "
                        "FROM session_admissions WHERE seq > ? ORDER BY seq DESC LIMIT 25",
                        (int(start_admission_seq or 0),),
                    ).fetchall()
                except Exception:
                    adm_rows = []
                for t_sid, lin_raw, pay_raw, adm_status, adm_outcome in adm_rows:
                    t_sid_s = str(t_sid or "").strip()
                    lin_s = str(lin_raw or "")
                    pay_s = str(pay_raw or "")
                    matched = False
                    if match_ids:
                        if t_sid_s in match_ids or any(m in lin_s for m in match_ids):
                            matched = True
                    if not matched and len(snippet) >= 6 and snippet in pay_s:
                        matched = True
                    if not matched:
                        continue
                    st = str(adm_status or "").strip().lower()
                    oc = str(adm_outcome or "").strip().lower()
                    result["admission_status"] = st
                    result["admission_outcome"] = oc
                    if st == "terminal":
                        if oc == "completed":
                            result["state"] = "completed"
                            result["reason"] = "ход Hermes завершён"
                            return result
                        result["state"] = "failed"
                        result["reason"] = f"Ход Hermes завершился со статусом: {oc or st}"
                        return result
                    result["has_active_turn"] = True
                    break

            if "session_turn_leases" in tables and match_ids:
                try:
                    l_rows = conn.execute(
                        "SELECT conversation_id, expires_at FROM session_turn_leases LIMIT 50"
                    ).fetchall()
                except Exception:
                    l_rows = []
                for conv_id, exp_val in l_rows:
                    cid_s = str(conv_id or "").strip()
                    if cid_s in match_ids:
                        exp_ts = _parse_ts(exp_val)
                        if exp_ts <= 0.0 or exp_ts > now:
                            result["has_lease"] = True
                            break
        except Exception as e:
            logger.debug(f"Could not probe Hermes turn health for {sid}: {e}")
        finally:
            if conn is not None:
                try:
                    conn.close()
                except Exception:
                    pass

        if result["has_active_turn"] or result["has_lease"]:
            pid_note = f"PID {hb_pid}" if hb_pid else "активен"
            result["state"] = "alive"
            result["reason"] = f"шлюз жив ({pid_note}), ход ещё выполняется"
            return result

        return result

    async def send_prompt(
        self,
        prompt: str,
        profile: str = "",
        session_id: str = "",
        timeout: float = 900.0,
        idle_timeout: float = 900.0,
        max_timeout: float = 3600.0,
        poll_interval: float = 30.0,
        extend_step: float = 300.0,
        on_progress: Optional[Callable[[int, int], Any]] = None,
        on_extend: Optional[Callable[[int, str], Any]] = None,
        progress_interval: float = 120.0,
    ) -> Tuple[bool, str, Optional[str]]:
        """Executes a single non-interactive turn in Hermes CLI via stdin (--query-file -).

        Uses a smart idle watchdog backed by state.db activity checks and a zero-token
        turn-health probe (gateway_heartbeats, session_admissions, session_turn_leases).
        If the 15-minute idle timer expires while Hermes is confirmed alive and working,
        the wait is extended automatically instead of returning a premature timeout.
        """
        if not self.hermes_bin or not self.hermes_bin.exists():
            return False, "Hermes CLI not found on this machine.", None

        prof = (profile or "").strip()
        initial_sid = (session_id or "").strip()
        sid = initial_sid
        if sid and not _SESSION_ID_SAFE_RE.match(sid):
            return False, f"Invalid Hermes session_id: {sid!r}", None

        started_wall = time.time()
        started_mono = time.monotonic()
        if sid:
            active_start, last_id, last_ts, last_count = await asyncio.to_thread(
                self._get_active_session_snapshot, sid, profile=prof
            )
            if active_start and _SESSION_ID_SAFE_RE.match(active_start):
                if active_start != sid:
                    logger.info(f"Following Hermes compression chain: {sid} -> {active_start}")
                sid = active_start
            prev_msg_id = last_id
        else:
            last_id, last_ts, last_count = 0, 0.0, 0
            prev_msg_id = 0
        last_sid = sid
        start_count = last_count
        prev_max_ts = last_ts

        prev_latest_sid: Optional[str] = None
        preserved_title = ""
        start_admission_seq = await asyncio.to_thread(self._get_latest_admission_seq, prof)
        if sid:
            preserved_title = await asyncio.to_thread(self._get_stored_session_title, sid, prof)
        else:
            latest = await asyncio.to_thread(self.list_sessions, profile=prof, limit=1)
            if latest:
                prev_latest_sid = latest[0]["session_id"]

        cmd = [str(self.hermes_bin)]
        if prof and prof.lower() != "default":
            if not _PROFILE_SAFE_RE.match(prof) or ".." in prof:
                return False, f"Invalid Hermes profile name: {prof!r}", None
            cmd.extend(["-p", prof])

        cmd.extend(["chat", "--query-file", "-", "--oneshot", "-Q"])
        if sid:
            cmd.extend(["--resume", sid])
        else:
            cmd.extend(["--source", "gui"])

        creationflags = subprocess.CREATE_NO_WINDOW if sys.platform == "win32" else 0
        proc = await asyncio.create_subprocess_exec(
            *cmd,
            stdin=asyncio.subprocess.PIPE,
            stdout=asyncio.subprocess.PIPE,
            stderr=asyncio.subprocess.PIPE,
            creationflags=creationflags,
        )

        if float(timeout) < float(idle_timeout):
            effective_idle = float(timeout)
            effective_max = float(timeout)
            effective_poll = min(float(poll_interval), max(0.01, float(timeout) / 3.0))
            progress_every = min(float(progress_interval), max(0.02, float(poll_interval)))
        else:
            effective_idle = float(idle_timeout)
            effective_max = max(float(max_timeout), float(timeout))
            effective_poll = float(poll_interval)
            progress_every = float(progress_interval)

        comm_task = asyncio.create_task(proc.communicate(input=(prompt or "").encode("utf-8")))
        last_activity_mono = started_mono
        last_progress_mono = started_mono
        timed_out_label: Optional[int] = None
        probe_error_msg: Optional[str] = None
        effective_extend = min(float(extend_step), max(0.01, effective_idle))
        stdout_b: Optional[bytes] = b""
        stderr_b: Optional[bytes] = b""

        try:
            while True:
                try:
                    stdout_b, stderr_b = await asyncio.wait_for(asyncio.shield(comm_task), timeout=effective_poll)
                    break
                except asyncio.TimeoutError:
                    if comm_task.done():
                        exc = comm_task.exception()
                        if isinstance(exc, asyncio.TimeoutError):
                            timed_out_label = int(timeout)
                            break
                        if exc is not None:
                            raise exc
                        stdout_b, stderr_b = comm_task.result()
                        break

                    now_mono = time.monotonic()
                    if not sid:
                        discovered = await asyncio.to_thread(
                            self._discover_new_session_id,
                            profile=prof,
                            started_ts=started_wall,
                            prev_latest_sid=prev_latest_sid,
                        )
                        if discovered:
                            sid = discovered
                            last_activity_mono = now_mono
                    if sid:
                        active_sid, cur_id, cur_ts, cur_count = await asyncio.to_thread(
                            self._get_active_session_snapshot, sid, profile=prof
                        )
                        if active_sid and _SESSION_ID_SAFE_RE.match(active_sid) and active_sid != sid:
                            logger.info(f"Hermes compressed mid-turn: following {sid} -> {active_sid}")
                            sid = active_sid
                            last_activity_mono = now_mono
                        if (sid, cur_id, cur_ts, cur_count) != (last_sid, last_id, last_ts, last_count):
                            last_sid, last_id, last_ts, last_count = sid, cur_id, cur_ts, cur_count
                            last_activity_mono = now_mono

                    if on_progress is not None and (now_mono - last_progress_mono) >= progress_every:
                        last_progress_mono = now_mono
                        try:
                            cb_res = on_progress(max(0, last_count - start_count), int(now_mono - started_mono))
                            if inspect.isawaitable(cb_res):
                                await cb_res
                        except Exception as cb_err:
                            logger.debug(f"Hermes progress callback error: {cb_err}")

                    if (now_mono - started_mono) >= effective_max:
                        timed_out_label = (
                            int(max(1, round(now_mono - started_mono)))
                            if float(timeout) >= float(idle_timeout)
                            else int(timeout)
                        )
                        break

                    if (now_mono - last_activity_mono) >= effective_idle:
                        elapsed_s = int(max(1, round(now_mono - started_mono)))
                        probe = await asyncio.to_thread(
                            self._probe_turn_health,
                            sid,
                            prof,
                            start_admission_seq,
                            prompt,
                        )
                        p_state = probe.get("state")
                        p_reason = str(probe.get("reason") or "").strip()
                        if p_state == "alive":
                            logger.info(
                                f"Hermes idle probe ({elapsed_s}s): alive ({p_reason}), "
                                f"extending wait by {int(effective_extend)}s (sid={sid})"
                            )
                            last_activity_mono = now_mono - max(0.0, effective_idle - effective_extend)
                            if on_extend is not None:
                                try:
                                    ext_res = on_extend(elapsed_s, p_reason)
                                    if inspect.isawaitable(ext_res):
                                        await ext_res
                                except Exception as ext_err:
                                    logger.debug(f"Hermes extend callback error: {ext_err}")
                            continue
                        if p_state == "completed":
                            logger.info(f"Hermes idle probe ({elapsed_s}s): turn completed in state.db (sid={sid})")
                            timed_out_label = elapsed_s
                            break
                        if p_state in ("gateway_dead", "failed"):
                            logger.warning(f"Hermes idle probe ({elapsed_s}s): {p_state} — {p_reason} (sid={sid})")
                            probe_error_msg = p_reason
                            timed_out_label = elapsed_s
                            break
                        timed_out_label = (
                            elapsed_s
                            if float(timeout) >= float(idle_timeout)
                            else int(timeout)
                        )
                        break
        except BaseException:
            if not comm_task.done():
                comm_task.cancel()
                await asyncio.gather(comm_task, return_exceptions=True)
            await self._terminate_process_tree(proc)
            raise

        if timed_out_label is not None:
            if not comm_task.done():
                comm_task.cancel()
                await asyncio.gather(comm_task, return_exceptions=True)
            await self._terminate_process_tree(proc)
            if sid:
                db_reply = await asyncio.to_thread(
                    self._get_latest_assistant_reply,
                    sid,
                    after_msg_id=prev_msg_id,
                    profile=prof,
                    min_timestamp=started_wall,
                    prev_max_ts=prev_max_ts,
                )
                if db_reply:
                    logger.info(f"Recovered Hermes assistant reply from state.db after {timed_out_label}s timeout (sid={sid})")
                    if sid:
                        await self._ensure_session_title(sid, preserved_title or prompt, profile=prof)
                    return True, db_reply, sid
            return False, (probe_error_msg or f"Hermes timeout after {timed_out_label}s"), sid or None

        raw_stdout = _ANSI_ESCAPE_RE.sub("", _decode_subprocess_output(stdout_b)).strip()
        raw_stderr = _ANSI_ESCAPE_RE.sub("", _decode_subprocess_output(stderr_b)).strip()

        resolved_sid: Optional[str] = sid or None
        reply_lines: List[str] = []
        for line in raw_stdout.splitlines():
            m = _SESSION_ID_LINE_RE.match(line)
            if m:
                parsed_sid = m.group(1).strip()
                if parsed_sid and _SESSION_ID_SAFE_RE.match(parsed_sid):
                    resolved_sid = parsed_sid
                continue
            if _WORKSPACE_RESTORED_RE.match(line):
                continue
            reply_lines.append(line)

        reply_lines = _strip_leading_cli_diff_lines(reply_lines)
        reply_text = "\n".join(reply_lines).strip()

        if not resolved_sid:
            latest_after = await asyncio.to_thread(self.list_sessions, profile=prof, limit=1)
            if latest_after:
                candidate_sid = latest_after[0]["session_id"]
                if candidate_sid and candidate_sid != prev_latest_sid:
                    resolved_sid = candidate_sid
        else:
            leaf_sid = await asyncio.to_thread(self.resolve_active_session_id, resolved_sid, profile=prof)
            if leaf_sid and _SESSION_ID_SAFE_RE.match(leaf_sid):
                resolved_sid = leaf_sid

        if resolved_sid:
            db_reply = await asyncio.to_thread(
                self._get_latest_assistant_reply,
                resolved_sid,
                after_msg_id=prev_msg_id,
                profile=prof,
                min_timestamp=started_wall,
                prev_max_ts=prev_max_ts,
            )
            if db_reply:
                reply_text = db_reply

        if proc.returncode != 0 and not reply_text:
            err_msg = (raw_stderr or f"Hermes exited with code {proc.returncode}")[:1500]
            return False, err_msg, resolved_sid

        if resolved_sid:
            await self._ensure_session_title(resolved_sid, preserved_title or prompt, profile=prof)

        return True, (reply_text or "(empty response)"), resolved_sid

    async def _resolve_runtime(self) -> Optional[Tuple[str, str]]:
        """Resolves (python_exe, hermes_agent_dir) dynamically via `hermes --print-runtime-command`."""
        if self._cached_runtime is not None:
            return self._cached_runtime
        if not self.hermes_bin or not self.hermes_bin.exists():
            return None
        if self._runtime_lock is None:
            self._runtime_lock = asyncio.Lock()

        async with self._runtime_lock:
            if self._cached_runtime is not None:
                return self._cached_runtime
            creationflags = subprocess.CREATE_NO_WINDOW if sys.platform == "win32" else 0
            proc: Optional[Any] = None
            try:
                proc = await asyncio.create_subprocess_exec(
                    str(self.hermes_bin),
                    "--print-runtime-command",
                    stdout=asyncio.subprocess.PIPE,
                    stderr=asyncio.subprocess.PIPE,
                    creationflags=creationflags,
                )
                stdout_b, _stderr_b = await asyncio.wait_for(proc.communicate(), timeout=15.0)
                if proc.returncode != 0:
                    return None
                cmd_arr = json.loads((stdout_b or b"").decode("utf-8", errors="replace").strip())
                if not isinstance(cmd_arr, list) or len(cmd_arr) < 4:
                    return None
                py_exe = str(cmd_arr[0]).strip()
                code_str = str(cmd_arr[3])
                m = re.search(r"sys\.path\.insert\(0,\s*['\"]([^'\"]+)['\"]\)", code_str)
                if not m:
                    return None
                agent_dir = m.group(1).replace("\\\\", "\\")
                self._cached_runtime = (py_exe, agent_dir)
                return self._cached_runtime
            except asyncio.CancelledError:
                if proc is not None:
                    await self._terminate_process_tree(proc)
                raise
            except Exception as e:
                if proc is not None:
                    await self._terminate_process_tree(proc)
                logger.warning(f"Failed to resolve Hermes runtime: {e}")
                return None

    async def get_model_catalog(self, profile: str = "", timeout: float = 25.0) -> Dict[str, Any]:
        """Reads Hermes active provider/model and picker catalog for the given profile."""
        empty = {"ok": False, "error": "Hermes runtime unavailable.", "current_provider": "", "current_model": "", "providers": []}
        try:
            profile_home = self.get_profile_home(profile)
        except ValueError as e:
            empty["error"] = str(e)
            return empty

        runtime = await self._resolve_runtime()
        if not runtime:
            return empty
        py_exe, agent_dir = runtime

        script = (
            "import json, sys\n"
            f"sys.path.insert(0, {agent_dir!r})\n"
            "import hermes_bootstrap\n"
            "from hermes_cli.config import load_config\n"
            "from hermes_cli.model_switch_providers import list_picker_providers\n"
            "cfg = load_config()\n"
            "mc = cfg.get('model') or {}\n"
            "cp = str(mc.get('provider') or '')\n"
            "cm = str(mc.get('default') or '')\n"
            "rows = list_picker_providers(\n"
            "    current_provider=cp,\n"
            "    current_base_url=str(mc.get('base_url') or ''),\n"
            "    user_providers=cfg.get('providers'),\n"
            "    custom_providers=cfg.get('custom_providers'),\n"
            "    current_model=cm,\n"
            "    non_blocking_catalogs=True,\n"
            "    probe_custom_providers=False,\n"
            ")\n"
            "provs = []\n"
            "for r in rows:\n"
            "    raw_models = r.get('models') or []\n"
            "    models = []\n"
            "    for item in raw_models:\n"
            "        mid = item if isinstance(item, str) else (item.get('id') or item.get('name') or '')\n"
            "        if mid:\n"
            "            models.append(str(mid))\n"
            "    slug = str(r.get('slug') or '')\n"
            "    name = str(r.get('name') or r.get('display_name') or r.get('label') or slug)\n"
            "    provs.append({'slug': slug, 'name': name, 'is_current': bool(r.get('is_current')), 'models': models})\n"
            "print(json.dumps({'ok': True, 'current_provider': cp, 'current_model': cm, 'providers': provs}, ensure_ascii=False))\n"
        )

        env = os.environ.copy()
        env["HERMES_HOME"] = str(profile_home)
        creationflags = subprocess.CREATE_NO_WINDOW if sys.platform == "win32" else 0
        proc: Optional[Any] = None
        try:
            proc = await asyncio.create_subprocess_exec(
                py_exe, "-I", "-c", script,
                env=env,
                stdout=asyncio.subprocess.PIPE,
                stderr=asyncio.subprocess.PIPE,
                creationflags=creationflags,
            )
            stdout_b, stderr_b = await asyncio.wait_for(proc.communicate(), timeout=timeout)
            raw_out = _decode_subprocess_output(stdout_b).strip()
            last_line = raw_out.splitlines()[-1] if raw_out else ""
            if proc.returncode == 0 and last_line:
                data = json.loads(last_line)
                if isinstance(data, dict) and data.get("ok"):
                    return data
            raw_err = _decode_subprocess_output(stderr_b).strip()
            empty["error"] = (raw_err or raw_out or f"Exit code {proc.returncode}")[:400]
        except asyncio.CancelledError:
            if proc is not None:
                await self._terminate_process_tree(proc)
            raise
        except Exception as e:
            if proc is not None:
                await self._terminate_process_tree(proc)
            empty["error"] = str(e)
        return empty

    async def set_profile_model(
        self,
        provider_slug: str,
        model_id: str,
        profile: str = "",
        timeout: float = 25.0,
    ) -> Tuple[bool, str]:
        """Switches and persists the active model in the target Hermes profile's config.yaml."""
        try:
            profile_home = self.get_profile_home(profile)
        except ValueError as e:
            return False, str(e)

        runtime = await self._resolve_runtime()
        if not runtime:
            return False, "Hermes runtime unavailable."
        py_exe, agent_dir = runtime

        script = (
            "import json, os, sys\n"
            f"sys.path.insert(0, {agent_dir!r})\n"
            "import hermes_bootstrap\n"
            "from hermes_cli.config import load_config\n"
            "from hermes_cli.model_switch import switch_model, persist_model_selection\n"
            "prov = os.environ.get('TGMOST_HERMES_PROVIDER', '').strip()\n"
            "mod = os.environ.get('TGMOST_HERMES_MODEL', '').strip()\n"
            "cfg = load_config()\n"
            "mc = cfg.get('model') or {}\n"
            "res = switch_model(\n"
            "    mod,\n"
            "    current_provider=str(mc.get('provider') or ''),\n"
            "    current_model=str(mc.get('default') or ''),\n"
            "    current_base_url=str(mc.get('base_url') or ''),\n"
            "    explicit_provider=prov,\n"
            "    user_providers=cfg.get('providers'),\n"
            "    custom_providers=cfg.get('custom_providers'),\n"
            ")\n"
            "if not getattr(res, 'success', False):\n"
            "    print(json.dumps({'ok': False, 'error': str(getattr(res, 'error_message', '') or 'Switch failed')}, ensure_ascii=False))\n"
            "else:\n"
            "    persist_model_selection(res)\n"
            "    print(json.dumps({'ok': True, 'provider': str(getattr(res, 'target_provider', '') or prov), 'model': str(getattr(res, 'new_model', '') or mod)}, ensure_ascii=False))\n"
        )

        env = os.environ.copy()
        env["HERMES_HOME"] = str(profile_home)
        env["TGMOST_HERMES_PROVIDER"] = (provider_slug or "").strip()
        env["TGMOST_HERMES_MODEL"] = (model_id or "").strip()
        creationflags = subprocess.CREATE_NO_WINDOW if sys.platform == "win32" else 0
        proc: Optional[Any] = None
        try:
            proc = await asyncio.create_subprocess_exec(
                py_exe, "-I", "-c", script,
                env=env,
                stdout=asyncio.subprocess.PIPE,
                stderr=asyncio.subprocess.PIPE,
                creationflags=creationflags,
            )
            stdout_b, stderr_b = await asyncio.wait_for(proc.communicate(), timeout=timeout)
            raw_out = _decode_subprocess_output(stdout_b).strip()
            last_line = raw_out.splitlines()[-1] if raw_out else ""
            if proc.returncode == 0 and last_line:
                data = json.loads(last_line)
                if data.get("ok"):
                    return True, f"{data.get('provider', provider_slug)} / {data.get('model', model_id)}"
                return False, str(data.get("error") or "Switch failed")
            raw_err = _decode_subprocess_output(stderr_b).strip()
            return False, (raw_err or raw_out or f"Exit code {proc.returncode}")[:400]
        except asyncio.CancelledError:
            if proc is not None:
                await self._terminate_process_tree(proc)
            raise
        except Exception as e:
            if proc is not None:
                await self._terminate_process_tree(proc)
            return False, str(e)
