r"""
Configuration Manager for Telegram Most for Windows.
Handles loading, saving, validating settings, and path management.
Stores settings in %APPDATA%\TelegramMost\config\settings.json.
"""

import os
import sys
import json
import logging
import tempfile
import sqlite3
import time
import copy
import threading
from uuid import uuid4
from pathlib import Path
from typing import Dict, Any, Optional, Tuple, List

try:
    from dotenv import load_dotenv
    load_dotenv()
except ImportError:
    pass

from src.utils.dpapi_helper import protect_secret, unprotect_secret
from src.i18n import normalize_language, set_language as set_i18n_language

logger = logging.getLogger("TelegramMost.ConfigManager")

DEFAULT_CONFIG: Dict[str, Any] = {
    "version": "1.0",
    "ui_language": "ru",
    "bot_token": "",
    "allowed_user_id": 0,
    "conversation_id": "",
    "active_conversation_id": "",
    "chat_profiles": [
        {
            "name": "General Workspace",
            "conversation_id": "00000000-0000-0000-0000-000000000001",
            "icon": "📁"
        },
        {
            "name": "Development Assistant",
            "conversation_id": "00000000-0000-0000-0000-000000000002",
            "icon": "🤖"
        }
    ],
    "auto_start_with_windows": True,
    "start_minimized_to_tray": False,
    "voice_enabled": True,
    "tts_voice": "ru-RU-DmitryNeural",
    "watchdog_check_interval": 15,
    "typing_timeout_seconds": 120,
    "gateway_enabled": True,
    "gateway_port": 41782,
    "gateway_token": "",
    "bridges": [],
    "watcher": {
        "enabled": True,
        "api_id": 0,
        "api_hash": "",
        "session_path": "",
        "contacts": [
            {
                "id": "demo_contact",
                "name": "Demo User",
                "username": "demo_username",
                "is_active": True
            }
        ],
        "targets": [
            {
                "id": "target_demo_user",
                "name": "Demo Contact",
                "username": "demo_username",
                "chat_id": 0,
                "chat_type": "user",
                "keywords": [],
                "is_active": True,
                "bridges": [],
                "active_bridges": []
            },
            {
                "id": "target_demo_group",
                "name": "Demo Logistics Group",
                "username": "",
                "chat_id": 0,
                "chat_type": "group",
                "keywords": ["urgent", "order"],
                "is_active": False,
                "bridges": [],
                "active_bridges": []
            }
        ]
    },
    "media_library": {
        "enabled": True,
        "directories": [
            str(Path.home() / "Videos"),
            str(Path.home() / "Downloads")
        ],
        "allowed_extensions": [".mkv", ".mp4", ".avi", ".ts", ".m4v", ".mov"],
        "items_per_page": 6,
        "fullscreen_on_launch": True
    },
    "updater": {
        "auto_check_enabled": True,
        "github_repo": "valeryxxx5-lab/Telegram-Most-for-Windows",
        "check_interval_hours": 24
    }
}

class ConfigManager:
    """Manages application settings, directories and token verification."""

    def __init__(self, custom_base_dir: Optional[str] = None):
        if custom_base_dir:
            self.base_dir = Path(custom_base_dir)
            self.local_base_dir = self.base_dir
        elif sys.platform == "win32":
            appdata = os.environ.get("APPDATA", os.path.expanduser("~\\AppData\\Roaming"))
            localappdata = os.environ.get("LOCALAPPDATA", os.path.expanduser("~\\AppData\\Local"))
            self.base_dir = Path(appdata) / "TelegramMost"
            self.local_base_dir = Path(localappdata) / "TelegramMost"
        else:
            override = os.environ.get("TELEGRAM_MOST_DATA_DIR")
            if override:
                self.base_dir = Path(override)
            else:
                self.base_dir = Path.home() / ".telegram_most"
            self.local_base_dir = self.base_dir

        self.config_dir = self.base_dir / "config"
        self.config_file = self.config_dir / "settings.json"
        self.logs_dir = self.base_dir / "logs"
        self.outbox_dir = self.base_dir / "outbox"
        self.outbox_failed_dir = self.base_dir / "outbox_failed"
        self.temp_dir = self.local_base_dir / "temp"

        self._lock = threading.RLock()
        self._acl_applied = False
        self._config: Dict[str, Any] = copy.deepcopy(DEFAULT_CONFIG)
        self.ensure_directories()
        self.load()

    def ensure_directories(self) -> None:
        """Creates all necessary application directories."""
        for d in [self.config_dir, self.logs_dir, self.outbox_dir, self.outbox_failed_dir, self.temp_dir]:
            try:
                d.mkdir(parents=True, exist_ok=True)
            except Exception as e:
                logger.error(f"Failed to create directory {d}: {e}")

    def load(self) -> Dict[str, Any]:
        """Loads configuration from settings.json or initializes with defaults."""
        with self._lock:
            return self._load_impl()

    def _load_impl(self) -> Dict[str, Any]:
        if not self.config_file.exists():
            # Check environment variables fallback
            env_token = os.environ.get("TELEGRAM_BOT_TOKEN")
            env_user_id = os.environ.get("ALLOWED_USER_ID") or os.environ.get("TELEGRAM_ALLOWED_USER_ID")
            env_conv_id = os.environ.get("CONVERSATION_ID")
            
            if env_user_id:
                try:
                    self._config["allowed_user_id"] = int(env_user_id)
                except ValueError:
                    pass
                    
            if not self._config.get("bridges"):
                self._config["bridges"] = [{
                    "id": "default",
                    "name": "Default Bridge",
                    "enabled": True,
                    "bot_token": env_token or "",
                    "conversation_id": env_conv_id or "",
                    "outbox_dir": str(self.outbox_dir)
                }]
                if env_token:
                    self._config["bot_token"] = env_token
                    self._config["conversation_id"] = env_conv_id or ""
            
            # Setup session path default for new config
            if "watcher" in self._config:
                if not self._config["watcher"].get("session_path"):
                    self._config["watcher"]["session_path"] = str(self.base_dir / "telegram_user_session")

            self.save()
            set_i18n_language(self.get_language())
            return self._config

        try:
            with open(self.config_file, "r", encoding="utf-8-sig") as f:
                loaded = json.load(f)
                if isinstance(loaded, dict):
                    # Decrypt bridge tokens
                    if "bridges" in loaded and isinstance(loaded["bridges"], list):
                        for b in loaded["bridges"]:
                            if "bot_token" in b:
                                b["bot_token"] = unprotect_secret(b["bot_token"])

                    has_legacy_conv = bool(str(loaded.get("conversation_id", "")).strip())
                    has_profiles = ("chat_profiles" in loaded) and isinstance(loaded["chat_profiles"], list)

                    # Merge with default keys
                    for k, v in DEFAULT_CONFIG.items():
                        if k in loaded:
                            self._config[k] = loaded[k]
                        elif k == "chat_profiles" and has_legacy_conv and not has_profiles:
                            # Do not fill default profiles yet; migrate below
                            self._config[k] = []
                        else:
                            self._config[k] = v
                            
                    # Keep legacy keys for zero-breaking backwards compatibility
                    if "bot_token" in loaded:
                        self._config["bot_token"] = unprotect_secret(loaded["bot_token"])
                    if "gateway_token" in loaded:
                        self._config["gateway_token"] = unprotect_secret(loaded["gateway_token"])
                    if "conversation_id" in loaded:
                        self._config["conversation_id"] = loaded["conversation_id"]

                    # Zero-Breaking Migration: v0.1 -> v0.2 -> v0.4
                    if not has_profiles and has_legacy_conv:
                        legacy_id = str(loaded.get("conversation_id", "")).strip()
                        self._config["chat_profiles"] = [
                            {"name": "Основной проект", "conversation_id": legacy_id, "icon": "💬"}
                        ]
                        self._config["active_conversation_id"] = legacy_id
                    elif not self._config.get("active_conversation_id") and self._config.get("chat_profiles"):
                        self._config["active_conversation_id"] = self._config["chat_profiles"][0].get("conversation_id", "")
                        
                    # Migration to v0.4 multiple bridges
                    if not loaded.get("bridges"):
                        legacy_token = unprotect_secret(loaded.get("bot_token", ""))
                        legacy_conv = loaded.get("conversation_id", "")
                        if legacy_token:
                            self._config["bridges"] = [
                                {
                                    "id": "legacy",
                                    "name": "Legacy Bot",
                                    "enabled": True,
                                    "bot_token": legacy_token,
                                    "conversation_id": legacy_conv,
                                    "outbox_dir": str(self.outbox_dir)
                                }
                            ]
                        else:
                            self._config["bridges"] = []

                    # Migration to v0.5 watcher
                    if "watcher" not in loaded:
                        self._config["watcher"] = copy.deepcopy(DEFAULT_CONFIG["watcher"])
                        if not self._config["watcher"]["session_path"]:
                            self._config["watcher"]["session_path"] = str(self.base_dir / "telegram_user_session")
                    else:
                        watcher = loaded["watcher"]
                        if not watcher.get("session_path"):
                            watcher["session_path"] = str(self.base_dir / "telegram_user_session")
                        if watcher.get("api_hash"):
                            try:
                                watcher["api_hash"] = unprotect_secret(watcher["api_hash"])
                            except Exception:
                                pass
                        
                        # Migrate legacy contacts to targets if targets is missing or empty
                        raw_targets = watcher.get("targets")
                        if (not raw_targets) and watcher.get("contacts"):
                            migrated_targets = []
                            for c in watcher["contacts"]:
                                migrated_targets.append({
                                    "id": c.get("id", f"target_{c.get('username', 'user')}"),
                                    "name": c.get("name", ""),
                                    "username": c.get("username", ""),
                                    "chat_id": c.get("chat_id", 0),
                                    "chat_type": "user",
                                    "keywords": c.get("keywords", []),
                                    "is_active": False,
                                    "bridges": []
                                })
                            watcher["targets"] = migrated_targets
                            watcher["contacts"] = []
                        elif raw_targets:
                            # Ensure every target has bridges and active_bridges lists initialized
                            for t in raw_targets:
                                if "bridges" not in t or t["bridges"] is None:
                                    t["bridges"] = []
                                if "active_bridges" not in t or t["active_bridges"] is None:
                                    if t.get("is_active", True):
                                        t["active_bridges"] = list(t["bridges"])
                                    else:
                                        t["active_bridges"] = []
                        self._config["watcher"] = watcher

                    # Migration to v1.2.0 media_library
                    if "media_library" not in loaded or not isinstance(loaded.get("media_library"), dict):
                        self._config["media_library"] = copy.deepcopy(DEFAULT_CONFIG["media_library"])
                    else:
                        ml_cfg = copy.deepcopy(DEFAULT_CONFIG["media_library"])
                        for mk, mv in loaded["media_library"].items():
                            ml_cfg[mk] = mv
                        self._config["media_library"] = ml_cfg

                    # Ensure version reflects v1.0
                    self._config["version"] = "1.0"
        except Exception as e:
            logger.error(f"Error loading {self.config_file}: {e}. Keeping default config.")
        set_i18n_language(self.get_language())
        return self._config

    def get_language(self) -> str:
        """Returns normalized active UI/Telegram language code ('ru', 'en', 'de', 'uk')."""
        with self._lock:
            return normalize_language(self._config.get("ui_language", "ru"))

    def set_language(self, lang: str, auto_save: bool = True) -> str:
        """Updates ui_language in config, syncs global i18n state, and persists settings."""
        code = normalize_language(lang)
        with self._lock:
            self._config["ui_language"] = code
            if auto_save:
                self.save()
        set_i18n_language(code)
        return code

    def save(self, config_dict: Optional[Dict[str, Any]] = None) -> bool:
        """Atomically saves configuration to settings.json."""
        with self._lock:
            if config_dict is not None:
                self._config.update(config_dict)

            # Create a copy for saving to apply encryption
            save_dict = dict(self._config)
            
            # F-03: Fail-closed DPAPI protection (never write plaintext tokens if encryption fails)
            if save_dict.get("bot_token"):
                enc = protect_secret(save_dict["bot_token"])
                if enc:
                    save_dict["bot_token"] = enc
                else:
                    logger.error("DPAPI failure: suppressing plaintext bot_token persistence.")
                    save_dict["bot_token"] = ""

            if save_dict.get("gateway_token"):
                enc = protect_secret(save_dict["gateway_token"])
                if enc:
                    save_dict["gateway_token"] = enc
                else:
                    logger.error("DPAPI failure: suppressing plaintext gateway_token persistence.")
                    save_dict["gateway_token"] = ""

            if "bridges" in save_dict and isinstance(save_dict["bridges"], list):
                encrypted_bridges = []
                for b in save_dict["bridges"]:
                    b_copy = copy.deepcopy(b)
                    if b_copy.get("bot_token"):
                        enc = protect_secret(b_copy["bot_token"])
                        if enc:
                            b_copy["bot_token"] = enc
                        else:
                            logger.error(f"DPAPI failure: suppressing plaintext token for bridge {b_copy.get('id')}.")
                            b_copy["bot_token"] = ""
                    encrypted_bridges.append(b_copy)
                save_dict["bridges"] = encrypted_bridges

            if "watcher" in save_dict and save_dict["watcher"].get("api_hash"):
                watcher_copy = dict(save_dict["watcher"])
                enc = protect_secret(watcher_copy["api_hash"])
                if enc:
                    watcher_copy["api_hash"] = enc
                else:
                    logger.error("DPAPI failure: suppressing plaintext api_hash persistence.")
                    watcher_copy["api_hash"] = ""
                save_dict["watcher"] = watcher_copy

            self.ensure_directories()
            tmp_file = None
            try:
                with tempfile.NamedTemporaryFile("w", dir=str(self.config_dir), delete=False, encoding="utf-8") as tf:
                    json.dump(save_dict, tf, indent=2, ensure_ascii=False)
                    tf.flush()
                    os.fsync(tf.fileno())
                    tmp_file = tf.name

                # Atomic replace
                os.replace(tmp_file, str(self.config_file))
                if not getattr(self, "_acl_applied", False):
                    from src.utils.fs_security import restrict_file_permissions
                    restrict_file_permissions(self.config_file)
                    self._acl_applied = True
                logger.info(f"Configuration successfully saved to {self.config_file}")
                return True
            except Exception as e:
                logger.error(f"Failed to save settings: {e}")
                if tmp_file and os.path.exists(tmp_file):
                    try:
                        os.remove(tmp_file)
                    except Exception:
                        pass
                return False

    def get(self, key: str, default: Any = None) -> Any:
        with self._lock:
            return self._config.get(key, default)

    def set(self, key: str, value: Any, auto_save: bool = True) -> None:
        with self._lock:
            self._config[key] = value
            if auto_save:
                self.save()

    @property
    def bot_token(self) -> str:
        # Fallback to first enabled bridge token if not explicitly set
        with self._lock:
            token = str(self._config.get("bot_token", "")).strip()
            if not token:
                for b in self._config.get("bridges", []):
                    if b.get("enabled", False) and b.get("bot_token"):
                        return str(b["bot_token"])
            return token

    @property
    def allowed_user_id(self) -> int:
        with self._lock:
            try:
                return int(self._config.get("allowed_user_id", 0))
            except (ValueError, TypeError):
                return 0

    @property
    def conversation_id(self) -> str:
        with self._lock:
            return str(self._config.get("conversation_id", "")).strip()

    @property
    def active_conversation_id(self) -> str:
        with self._lock:
            act = str(self._config.get("active_conversation_id", "")).strip()
            if act:
                return act
            old = str(self._config.get("conversation_id", "")).strip()
            if old:
                return old
            profiles = self.get_chat_profiles()
            if profiles:
                return profiles[0].get("conversation_id", "")
            return ""

    @property
    def gateway_enabled(self) -> bool:
        with self._lock:
            return bool(self._config.get("gateway_enabled", True))

    @property
    def gateway_port(self) -> int:
        with self._lock:
            try:
                return int(self._config.get("gateway_port", 41782))
            except (ValueError, TypeError):
                return 41782

    @property
    def gateway_token(self) -> str:
        with self._lock:
            tok = str(self._config.get("gateway_token", "")).strip()
            if not tok or len(tok) < 32:
                import secrets
                tok = secrets.token_hex(32)
                self._config["gateway_token"] = tok
                self.save()
            return tok

    def get_chat_profiles(self) -> List[Dict[str, str]]:
        """Returns the list of configured chat profiles."""
        with self._lock:
            if "chat_profiles" in self._config and isinstance(self._config["chat_profiles"], list):
                return list(self._config["chat_profiles"])
            return list(DEFAULT_CONFIG.get("chat_profiles", []))

    def get_chat_title(self, conversation_id: str) -> str:
        with self._lock:
            if not conversation_id:
                return "Не выбран"
            # 1. Check conversation_summaries.db
            conversations = self.get_known_conversations()
            for c in conversations:
                if c.get("conversation_id") == conversation_id:
                    return c.get("title", conversation_id[:8])
            # 2. Check chat_profiles
            for p in self.get_chat_profiles():
                if p.get("conversation_id") == conversation_id:
                    return p.get("name", conversation_id[:8])
            # 3. Fallback: first 8 chars of UUID
            return conversation_id[:8]

    def set_active_chat(self, conversation_id: str) -> bool:
        """Sets the active chat conversation ID and persists atomically."""
        with self._lock:
            cid = str(conversation_id).strip()
            if not cid:
                return False
            self._config["active_conversation_id"] = cid
            self._config["conversation_id"] = cid
            return self.save()

    def add_chat_profile(self, name: str, conversation_id: str, icon: str = "📁") -> bool:
        """Adds or updates a chat profile."""
        with self._lock:
            cid = str(conversation_id).strip()
            if not cid:
                return False
            name_str = str(name).strip() if name else self.get_chat_title(cid)
            if not name_str:
                return False
            profiles = self.get_chat_profiles()
            if len(profiles) >= 20 and not any(p.get("conversation_id") == cid for p in profiles):
                logger.warning(f"Cannot add chat profile: maximum of 20 profiles reached (DoS safeguard).")
                return False
            found = False
            for p in profiles:
                if p.get("conversation_id") == cid:
                    p["name"] = name_str
                    p["icon"] = icon
                    found = True
                    break
            if not found:
                profiles.append({"name": name_str, "conversation_id": cid, "icon": icon})
            self._config["chat_profiles"] = profiles
            if not self._config.get("active_conversation_id"):
                self._config["active_conversation_id"] = cid
                self._config["conversation_id"] = cid
            return self.save()

    def remove_chat_profile(self, conversation_id: str) -> bool:
        """Removes a chat profile by conversation ID."""
        with self._lock:
            cid = str(conversation_id).strip()
            profiles = self.get_chat_profiles()
            filtered = [p for p in profiles if p.get("conversation_id") != cid]
            if len(filtered) == len(profiles):
                return False
            self._config["chat_profiles"] = filtered
            # active_conversation_id and conversation_id remain unchanged intentionally
            return self.save()

    def get_active_profile(self) -> Optional[Dict[str, str]]:
        """Returns the currently active chat profile dictionary."""
        act_id = self.active_conversation_id
        for p in self.get_chat_profiles():
            if p.get("conversation_id") == act_id:
                return p
        return None

    @property
    def voice_enabled(self) -> bool:
        return bool(self._config.get("voice_enabled", True))

    @property
    def tts_voice(self) -> str:
        return str(self._config.get("tts_voice", "ru-RU-DmitryNeural"))

    @property
    def watchdog_check_interval(self) -> int:
        with self._lock:
            return int(self._config.get("watchdog_check_interval", 15))

    @property
    def typing_timeout_seconds(self) -> int:
        with self._lock:
            return int(self._config.get("typing_timeout_seconds", 120))

    def get_bridges(self) -> List[Dict[str, Any]]:
        """Returns a copy of the bridges list."""
        with self._lock:
            bridges = self._config.get("bridges", [])
            return [copy.deepcopy(b) for b in bridges]

    def get_bridge_config(self, bridge_id: str) -> Optional[Dict[str, Any]]:
        with self._lock:
            for b in self._config.get("bridges", []):
                if b.get("id") == bridge_id:
                    return copy.deepcopy(b)
            return None

    def update_bridge_config(self, bridge_id: str, updates: Dict[str, Any]) -> None:
        with self._lock:
            bridges = self._config.get("bridges", [])
            for b in bridges:
                if b.get("id") == bridge_id:
                    allowed_keys = [
                        "name",
                        "enabled",
                        "bot_token",
                        "conversation_id",
                        "outbox_dir",
                        "backend_type",
                        "hermes_profile",
                        "hide_reply_keyboard",
                        "thread_routes",
                        "last_antigravity_thread_id",
                        "watcher_thread_id",
                        "watcher_conversation_id",
                    ]
                    for k in allowed_keys:
                        if k in updates:
                            b[k] = copy.deepcopy(updates[k])
                    self.save()
                    return

    def add_bridge_config(self, new_bridge: Dict[str, Any]) -> str:
        with self._lock:
            new_id = f"bridge_{uuid4().hex[:8]}"
            bridge_entry = {
                "id": new_id,
                "name": new_bridge.get("name", "New Bridge"),
                "enabled": new_bridge.get("enabled", True),
                "bot_token": new_bridge.get("bot_token", ""),
                "conversation_id": new_bridge.get("conversation_id", ""),
                "outbox_dir": new_bridge.get("outbox_dir", str(self.outbox_dir / new_id)),
                "backend_type": new_bridge.get("backend_type", "antigravity"),
                "hermes_profile": new_bridge.get("hermes_profile", ""),
                "hide_reply_keyboard": bool(new_bridge.get("hide_reply_keyboard", False)),
                "thread_routes": copy.deepcopy(new_bridge.get("thread_routes") or {}),
            }
            bridges = self._config.get("bridges", [])
            bridges.append(bridge_entry)
            self._config["bridges"] = bridges
            self.save()
            return new_id

    def delete_bridge_config(self, bridge_id: str) -> bool:
        with self._lock:
            bridges = self._config.get("bridges", [])
            if len(bridges) <= 1:
                return False
            filtered = [b for b in bridges if b.get("id") != bridge_id]
            if len(filtered) < len(bridges):
                self._config["bridges"] = filtered
                self.save()
                return True
            return False

    def get_agent_env_path(self, bridge_id: str) -> Path:
        return self.base_dir / f"agent_env_{bridge_id}.json"

    def get_last_update_id(self, bridge_id: str) -> int:
        """Retrieves persistent update cursor for the given bridge in Multi-Bridge mode."""
        cursor_file = self.config_dir / "update_cursors.json"
        if not cursor_file.exists():
            return 0
        try:
            with self._lock:
                data = json.loads(cursor_file.read_text(encoding="utf-8"))
            return int(data.get(bridge_id, 0))
        except Exception as e:
            self.logger.warning(f"Error reading update cursor for {bridge_id}: {e}")
            return 0

    def set_last_update_id(self, bridge_id: str, last_update_id: int) -> None:
        """Persists update cursor for the given bridge atomically."""
        cursor_file = self.config_dir / "update_cursors.json"
        with self._lock:
            data = {}
            if cursor_file.exists():
                try:
                    data = json.loads(cursor_file.read_text(encoding="utf-8"))
                except Exception:
                    data = {}
            data[bridge_id] = int(last_update_id)
            temp_file = cursor_file.with_suffix(".tmp")
            try:
                temp_file.write_text(json.dumps(data, indent=2), encoding="utf-8")
                os.replace(temp_file, cursor_file)
            except Exception as e:
                self.logger.warning(f"Failed to persist update cursor for {bridge_id}: {e}")

    async def validate_bot_token(self, token: Optional[str] = None) -> Tuple[bool, str, Optional[Dict[str, Any]]]:
        """
        Validates the Telegram Bot Token via official getMe API endpoint.
        Returns: (is_valid, message, bot_info_dict)
        """
        import httpx
        test_token = (token or self.bot_token).strip()
        if not test_token:
            return False, "Токен бота не указан.", None

        url = f"https://api.telegram.org/bot{test_token}/getMe"
        try:
            async with httpx.AsyncClient(timeout=10.0) as client:
                resp = await client.get(url)
                if resp.status_code == 200:
                    data = resp.json()
                    if data.get("ok"):
                        result = data.get("result", {})
                        username = result.get("username", "UnknownBot")
                        first_name = result.get("first_name", "")
                        return True, f"Успешно: @{username} ({first_name})", result
                    else:
                        desc = data.get("description", "Неверный ответ Telegram API")
                        return False, f"Ошибка API: {desc}", None
                elif resp.status_code == 401 or resp.status_code == 404:
                    return False, "Неверный токен бота (401 Unauthorized). Проверьте токен.", None
                else:
                    return False, f"HTTP ошибка сервера: {resp.status_code}", None
        except httpx.ConnectTimeout:
            return False, "Таймаут подключения к Telegram API. Проверьте интернет.", None
        except httpx.RequestError as e:
            return False, f"Ошибка сети при проверке токена: {e}", None
        except Exception as e:
            return False, f"Непредвиденная ошибка: {e}", None

    def get_known_conversations(self) -> List[Dict[str, str]]:
        """
        Retrieves human-readable chat titles from conversation_summaries.db.
        If SQLite is unavailable, falls back to brain dir scanning.
        """
        user_profile = os.environ.get("USERPROFILE", str(Path.home()))
        db_path = Path(user_profile) / ".gemini" / "antigravity" / "conversation_summaries.db"
        conversations = []

        if db_path.exists():
            db_uri = f"file:{db_path.as_posix()}?mode=ro"
            retries = 2
            backoff_delays = [0.02]

            for attempt in range(retries):
                conn = None
                try:
                    conn = sqlite3.connect(db_uri, uri=True, timeout=5.0)
                    cursor = conn.cursor()
                    cursor.execute("SELECT conversation_id, title, last_modified_time FROM conversation_summaries WHERE title IS NOT NULL AND title != '' ORDER BY last_modified_time DESC")
                    for row in cursor.fetchall():
                        cid, title, lmt = row
                        display_name = f"📁 {title}" if title else f"📁 {cid[:8]}"
                        conversations.append({
                            "conversation_id": cid,
                            "title": title,
                            "display_name": display_name
                        })
                    return conversations
                except sqlite3.OperationalError as e:
                    logger.warning(f"SQLite OperationalError reading conversations (attempt {attempt+1}): {e}")
                    if attempt < retries - 1:
                        time.sleep(backoff_delays[attempt])
                except Exception as e:
                    logger.error(f"Error reading sqlite database: {e}")
                    break
                finally:
                    if conn:
                        try:
                            conn.close()
                        except Exception:
                            pass

        # Fallback to brain scanning
        for name in self.find_active_brain_conversations():
            conversations.append({
                "conversation_id": name,
                "title": name,
                "display_name": f"📁 {name[:8]}"
            })
        return conversations

    def find_active_brain_conversations(self) -> List[str]:
        """
        Scans %USERPROFILE%\\.gemini\\antigravity\\brain (or home directory)
        to discover active Antigravity session IDs.
        """
        conversations: List[str] = []
        user_profile = os.environ.get("USERPROFILE", str(Path.home()))
        brain_path = Path(user_profile) / ".gemini" / "antigravity" / "brain"

        if brain_path.exists() and brain_path.is_dir():
            try:
                import uuid
                entries = []
                for item in brain_path.iterdir():
                    if item.is_dir() and not item.name.startswith("."):
                        try:
                            valid_uuid = uuid.UUID(item.name)
                            mtime = item.stat().st_mtime
                            entries.append((mtime, str(valid_uuid)))
                        except (ValueError, TypeError):
                            continue
                # Sort descending by last modified
                entries.sort(key=lambda x: x[0], reverse=True)
                conversations = [name for _, name in entries]
            except Exception as e:
                logger.warning(f"Error scanning brain conversations: {e}")

        return conversations

    # --- Watcher CRUD Operations ---
    
    def get_watched_contacts(self) -> List[Dict[str, Any]]:
        with self._lock:
            watcher = self._config.get("watcher", {})
            return list(watcher.get("contacts", []))

    def toggle_watched_contact(self, contact_id: str) -> bool:
        with self._lock:
            watcher = self._config.get("watcher", {})
            found = False
            for c in watcher.get("contacts", []):
                if c.get("id") == contact_id:
                    c["is_active"] = not c.get("is_active", False)
                    found = True
                    break
            for t in watcher.get("targets", []):
                if t.get("id") == contact_id:
                    if t.get("bridges") is not None:
                        return True
                    t["is_active"] = not t.get("is_active", False)
                    found = True
                    break
            if found:
                self._config["watcher"] = watcher
                return self.save()
            return False

    def add_watched_contact(self, name: str, username: str) -> bool:
        with self._lock:
            watcher = self._config.get("watcher", {})
            if "contacts" not in watcher:
                watcher["contacts"] = []
                
            new_id = f"contact_{len(watcher['contacts']) + 1}"
            watcher["contacts"].append({
                "id": new_id,
                "name": name,
                "username": username,
                "is_active": True
            })
            self._config["watcher"] = watcher
            return self.save()

    def update_target_chat_id(self, username: str, chat_id: int) -> bool:
        """Updates chat_id for a target by username and persists to settings.json."""
        if not username or not chat_id:
            return False
        clean_user = username.lower().lstrip("@")
        with self._lock:
            watcher = self._config.get("watcher", {})
            targets = watcher.get("targets", [])
            updated = False
            for t in targets:
                if t.get("username", "").lower().lstrip("@") == clean_user:
                    if t.get("chat_id") != chat_id:
                        t["chat_id"] = chat_id
                        updated = True
            if updated:
                self._config["watcher"]["targets"] = targets
                return self.save()
            return False

    def get_watched_targets(self, bridge_id: Optional[str] = None) -> List[Dict[str, Any]]:
        with self._lock:
            watcher = self._config.get("watcher", {})
            if "targets" in watcher:
                raw_targets = list(watcher["targets"])
            else:
                # Legacy migration from contacts
                raw_targets = []
                if "contacts" in watcher:
                    for c in watcher["contacts"]:
                        raw_targets.append({
                            "id": c.get("id", f"target_{c.get('username', 'user')}"),
                            "name": c.get("name", ""),
                            "username": c.get("username", ""),
                            "chat_id": c.get("chat_id", 0),
                            "chat_type": "user",
                            "keywords": c.get("keywords", []),
                            "is_active": c.get("is_active", True),
                            "bridges": [],
                            "active_bridges": []
                        })
                    watcher["contacts"] = []
                if not raw_targets:
                    raw_targets = copy.deepcopy(DEFAULT_CONFIG["watcher"]["targets"])
                watcher["targets"] = raw_targets
                self._config["watcher"] = watcher

            # Ensure all targets have bridges and active_bridges lists initialized
            for t in raw_targets:
                if "bridges" not in t or t["bridges"] is None:
                    t["bridges"] = []
                if "active_bridges" not in t or t["active_bridges"] is None:
                    if t.get("is_active", True):
                        t["active_bridges"] = list(t["bridges"])
                    else:
                        t["active_bridges"] = []

            # Per-bridge isolation: filter to only targets belonging to this bridge,
            # and compute effective is_active from active_bridges
            if bridge_id:
                result = []
                for t in raw_targets:
                    t_bridges = t.get("bridges") or []
                    if not t_bridges:
                        # Global or unassigned target: visible to all bridges
                        t_copy = dict(t)
                        t_copy["is_active"] = t.get("is_active", True)
                        result.append(t_copy)
                    elif bridge_id in t_bridges:
                        t_copy = dict(t)
                        active_b = t.get("active_bridges", t_bridges)
                        t_copy["is_active"] = bridge_id in active_b
                        result.append(t_copy)
                return result

            # When bridge_id is None: return all targets
            result = []
            for t in raw_targets:
                t_copy = dict(t)
                if not t.get("bridges"):
                    t_copy["is_active"] = t.get("is_active", True)
                else:
                    active_b = t.get("active_bridges", t.get("bridges", []))
                    t_copy["is_active"] = bool(active_b)
                result.append(t_copy)
            return result

    def toggle_watched_target(self, target_id: str, bridge_id: Optional[str] = None) -> bool:
        with self._lock:
            watcher = self._config.get("watcher", {})
            if "targets" not in watcher:
                return False
        
            found = False
            clean_id = target_id.lower().lstrip("@")
            for t in watcher["targets"]:
                if t.get("id") == target_id or t.get("username", "").lower().lstrip("@") == clean_id or t.get("name", "").lower() == target_id.lower():
                    bridges = list(t.get("bridges") or [])
                    active_bridges = list(t.get("active_bridges") if t.get("active_bridges") is not None else bridges)
                    
                    if bridge_id:
                        if bridge_id not in bridges:
                            bridges.append(bridge_id)
                            t["bridges"] = bridges
                            
                        if bridge_id in active_bridges:
                            active_bridges.remove(bridge_id)
                        else:
                            active_bridges.append(bridge_id)
                            
                        t["active_bridges"] = active_bridges
                        t["is_active"] = bool(active_bridges)
                    else:
                        # Legacy behavior: toggle global is_active
                        t["is_active"] = not t.get("is_active", False)
                        if t["is_active"]:
                            t["active_bridges"] = list(bridges)
                        else:
                            t["active_bridges"] = []
                    found = True
                    break
        
            if found:
                self._config["watcher"] = watcher
                return self.save()
            return False

    def add_watched_target(self, name: str, username: str = "", chat_id: int = 0, chat_type: str = "user", keywords: Optional[List[str]] = None, bridge_id: Optional[str] = None) -> bool:
        with self._lock:
            watcher = self._config.get("watcher", {})
            if "targets" not in watcher:
                watcher["targets"] = []

            clean_user = username.lower().lstrip("@") if username else ""
            clean_name = name.lower().strip()

            # Check if target already exists by chat_id, username or name
            for t in watcher["targets"]:
                existing_user = t.get("username", "").lower().lstrip("@")
                existing_chat_id = t.get("chat_id", 0)
                existing_name = t.get("name", "").lower().strip()
                
                matched = False
                if chat_id != 0 and existing_chat_id == chat_id:
                    matched = True
                elif clean_user and existing_user == clean_user:
                    matched = True
                elif clean_name and existing_name == clean_name:
                    matched = True
                    
                if matched:
                    # Target exists: attach bridge_id without creating duplicate
                    bridges = list(t.get("bridges") or [])
                    if bridge_id and bridge_id not in bridges:
                        bridges.append(bridge_id)
                    t["bridges"] = bridges
                    
                    active_bridges = list(t.get("active_bridges") if t.get("active_bridges") is not None else bridges)
                    if bridge_id and bridge_id not in active_bridges:
                        active_bridges.append(bridge_id)
                    t["active_bridges"] = active_bridges
                    t["is_active"] = bool(active_bridges)
                    
                    if keywords:
                        t["keywords"] = list(set(t.get("keywords", []) + keywords))
                    self._config["watcher"] = watcher
                    return self.save()

            MAX_WATCHED_TARGETS = 50
            if len(watcher["targets"]) >= MAX_WATCHED_TARGETS:
                logger.warning(f"Cannot add target: maximum of {MAX_WATCHED_TARGETS} watched targets reached (DoS safeguard).")
                return False

            new_id = f"target_{len(watcher['targets']) + 1}"
            target_entry = {
                "id": new_id,
                "name": name,
                "username": username,
                "chat_id": chat_id,
                "chat_type": chat_type,
                "keywords": keywords or [],
                "is_active": True,
                "bridges": [bridge_id] if bridge_id else [],
                "active_bridges": [bridge_id] if bridge_id else []
            }
        
            watcher["targets"].append(target_entry)
            self._config["watcher"] = watcher
            return self.save()

    def remove_watched_target(self, target_id: str, bridge_id: Optional[str] = None) -> bool:
        """Removes a watched target by ID or username. If bridge_id is provided, unbinds from that bridge."""
        with self._lock:
            watcher = self._config.get("watcher", {})
            if "targets" not in watcher:
                return False
            clean_id = target_id.lower().lstrip("@")
            
            if bridge_id:
                found = False
                for t in list(watcher["targets"]):
                    if t.get("id") == target_id or t.get("username", "").lower().lstrip("@") == clean_id or t.get("name", "").lower() == target_id.lower():
                        bridges = list(t.get("bridges") or [])
                        if not bridges:
                            all_bids = [b.get("id") for b in self._config.get("bridges", []) if b.get("id")]
                            bridges = [bid for bid in all_bids if bid != bridge_id]
                            t["bridges"] = bridges
                            t["active_bridges"] = list(bridges)
                            t["is_active"] = bool(bridges)
                            if not bridges:
                                watcher["targets"].remove(t)
                        else:
                            active_bridges = t.get("active_bridges")
                            if active_bridges is None:
                                active_bridges = list(bridges) if t.get("is_active", True) else []
                            else:
                                active_bridges = list(active_bridges)

                            if bridge_id in bridges:
                                bridges.remove(bridge_id)
                            t["bridges"] = bridges
                            
                            if bridge_id in active_bridges:
                                active_bridges.remove(bridge_id)
                            t["active_bridges"] = active_bridges
                            t["is_active"] = bool(active_bridges)
                            if not bridges:
                                watcher["targets"].remove(t)
                        found = True
                        break
                if found:
                    self._config["watcher"] = watcher
                    return self.save()
                return False
            else:
                original_len = len(watcher["targets"])
                watcher["targets"] = [
                    t for t in watcher["targets"]
                    if t.get("id") != target_id
                    and t.get("username", "").lower().lstrip("@") != clean_id
                    and t.get("name", "").lower() != target_id.lower()
                ]
                if len(watcher["targets"]) < original_len:
                    self._config["watcher"] = watcher
                    return self.save()
                return False

    @staticmethod
    def _normalize_match_str(val: Any) -> str:
        """Case-insensitive and ё->е normalization for Cyrillic/Latin target matching."""
        if not val:
            return ""
        return str(val).strip().lower().replace("ё", "е")

    def enrich_target_metadata(
        self,
        target_id: str,
        chat_id: int,
        username: str = "",
        full_name: str = "",
        chat_type: Optional[str] = None,
    ) -> bool:
        """
        Thread-safely enriches an existing watched target with resolved chat_id,
        username, and resolved_name without losing the user's original rule alias.
        """
        if not target_id or not chat_id:
            return False
        norm_key = self._normalize_match_str(target_id).lstrip("@")
        clean_uname = str(username or "").strip().lstrip("@")
        clean_full = str(full_name or "").strip()
        with self._lock:
            watcher = self._config.setdefault("watcher", {})
            targets = watcher.get("targets", [])
            updated = False
            matched_name = target_id
            for t in targets:
                t_id_norm = self._normalize_match_str(t.get("id", "")).lstrip("@")
                t_name_norm = self._normalize_match_str(t.get("name", "")).lstrip("@")
                t_uname_norm = self._normalize_match_str(t.get("username", "")).lstrip("@")
                if norm_key in (t_id_norm, t_name_norm, t_uname_norm):
                    changed = False
                    if int(t.get("chat_id", 0) or 0) != int(chat_id):
                        t["chat_id"] = int(chat_id)
                        changed = True
                    if clean_uname and t.get("username", "") != clean_uname:
                        t["username"] = clean_uname
                        changed = True
                    if clean_full and t.get("resolved_name", "") != clean_full:
                        t["resolved_name"] = clean_full
                        if not t.get("name"):
                            t["name"] = clean_full
                        changed = True
                    if chat_type and t.get("chat_type") != chat_type:
                        t["chat_type"] = chat_type
                        changed = True
                    matched_name = t.get("name") or clean_full or target_id
                    updated = True
                    if changed:
                        self.save()
                        logger.info(
                            f"[INFO] Auto-resolved target '{matched_name}' -> chat_id={chat_id}, username='@{clean_uname}'"
                        )
                    break
            return updated

    def is_message_watched(self, chat_id: int = 0, username: str = "", text: str = "", sender_name: str = "", chat_title: str = "", bridge_id: Optional[str] = None) -> Tuple[bool, Optional[Dict[str, Any]]]:
        with self._lock:
            watcher = self._config.get("watcher", {})
            raw_targets = watcher.get("targets", [])
            for raw_t in raw_targets:
                if bridge_id:
                    t_bridges = raw_t.get("bridges", [])
                    if t_bridges:
                        if bridge_id not in t_bridges:
                            continue
                        active_b = raw_t.get("active_bridges", t_bridges)
                        if bridge_id not in active_b:
                            continue
                    else:
                        if not raw_t.get("is_active", True):
                            continue
                else:
                    if not raw_t.get("is_active", True):
                        continue
                tgt = raw_t
                if not tgt.get("is_active", False):
                    continue
                match = False
                t_chat_id = int(tgt.get("chat_id", 0) or 0)
                if t_chat_id != 0 and chat_id != 0 and t_chat_id == int(chat_id):
                    match = True

                t_user = tgt.get("username", "")
                if not match and t_user and username:
                    if self._normalize_match_str(t_user).lstrip("@") == self._normalize_match_str(username).lstrip("@"):
                        match = True

                t_name = tgt.get("name", "")
                t_resolved_name = tgt.get("resolved_name", "")
                if not match and (t_name or t_resolved_name):
                    t_norm = self._normalize_match_str(t_name).lstrip("@")
                    t_res_norm = self._normalize_match_str(t_resolved_name)
                    s_norm = self._normalize_match_str(sender_name)
                    c_norm = self._normalize_match_str(chat_title)

                    if t_norm and (s_norm == t_norm or c_norm == t_norm):
                        match = True
                    elif t_res_norm and (s_norm == t_res_norm or c_norm == t_res_norm):
                        match = True
                    elif t_chat_id == 0 and len(t_norm) >= 3:
                        if (s_norm and t_norm in s_norm) or (c_norm and t_norm in c_norm):
                            match = True

                if match:
                    kw_list = tgt.get("keywords", [])
                    if kw_list:
                        text_lower = (text or "").lower()
                        if not any(kw.lower() in text_lower for kw in kw_list):
                            continue
                    # On-the-Fly Dynamic Binding: bind chat_id & username on first match
                    if chat_id != 0 and (t_chat_id == 0 or (username and not tgt.get("username"))):
                        self.enrich_target_metadata(
                            target_id=tgt.get("id") or tgt.get("name") or str(chat_id),
                            chat_id=chat_id,
                            username=username or tgt.get("username", ""),
                            full_name=sender_name or chat_title or tgt.get("name", ""),
                        )
                        tgt["chat_id"] = chat_id
                        if username:
                            tgt["username"] = username
                    return True, copy.deepcopy(tgt)
            return False, None

    def is_contact_watched(self, username: str, user_id: int = 0) -> bool:
        # Check both contacts and targets for backward compatibility
        with self._lock:
            watcher = self._config.get("watcher", {})
            for c in watcher.get("contacts", []):
                if c.get("is_active"):
                    if c.get("username") and username and c.get("username").lower().lstrip("@") == username.lower().lstrip("@"):
                        return True
        is_watched, _ = self.is_message_watched(chat_id=user_id, username=username, text="")
        return is_watched

    def get_media_library_config(self) -> Dict[str, Any]:
        """Returns a thread-safe deep copy of the media_library configuration."""
        with self._lock:
            ml = self._config.get("media_library")
            if not isinstance(ml, dict):
                ml = copy.deepcopy(DEFAULT_CONFIG["media_library"])
                self._config["media_library"] = ml
            else:
                for k, v in DEFAULT_CONFIG["media_library"].items():
                    if k not in ml:
                        ml[k] = copy.deepcopy(v)
            return copy.deepcopy(ml)

    def update_media_library_config(self, updates: Dict[str, Any], auto_save: bool = True) -> bool:
        """Updates media_library configuration keys in a thread-safe manner."""
        with self._lock:
            ml = self._config.get("media_library")
            if not isinstance(ml, dict):
                ml = copy.deepcopy(DEFAULT_CONFIG["media_library"])
            for k, v in updates.items():
                ml[k] = copy.deepcopy(v)
            self._config["media_library"] = ml
            if auto_save:
                return self.save()
            return True
