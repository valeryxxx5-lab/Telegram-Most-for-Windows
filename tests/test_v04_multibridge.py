import os
import json
import sqlite3
import asyncio
import time
import unittest
from unittest.mock import patch, MagicMock, AsyncMock
from pathlib import Path
from tempfile import TemporaryDirectory

import sys
sys.path.insert(0, os.path.abspath(os.path.join(os.path.dirname(__file__), '..')))

from src.config_manager import ConfigManager
from src.bridge_core import TelegramBridgeCore, BridgeStatus
from src.watchdog_service import WatchdogService

class TestV04MultiBridge(unittest.TestCase):
    """Test suite for v0.4 multi-bridge and SQLite chat titles."""

    def test_config_zero_breaking_migration(self):
        """Test migration from v0.3 (or earlier) to v0.4"""
        with TemporaryDirectory() as temp_config_dir:
            legacy_config = {
                "bot_token": "legacy_token",
                "conversation_id": "legacy_conv",
                "chat_profiles": [{"name": "Test", "conversation_id": "legacy_conv", "icon": "📁"}]
            }
            
            config_dir = Path(temp_config_dir) / "config"
            config_dir.mkdir(parents=True, exist_ok=True)
            with open(config_dir / "settings.json", "w") as f:
                json.dump(legacy_config, f)
                
            cm = ConfigManager(custom_base_dir=temp_config_dir)
            self.assertGreaterEqual(float(cm.get("version", "0.4")), 0.4)
            bridges = cm.get("bridges", [])
            self.assertGreaterEqual(len(bridges), 1)
            
            bridge = bridges[0]
            self.assertEqual(bridge["bot_token"], "legacy_token")
            self.assertEqual(bridge["conversation_id"], "legacy_conv")

    def test_config_manager_bridge_crud(self):
        with TemporaryDirectory() as temp_config_dir:
            cm = ConfigManager(custom_base_dir=temp_config_dir)
            bridges = cm.get_bridges()
            
            # Since migration from default creates 1 bridge if bot_token is empty or default is setup
            initial_count = len(bridges)
            
            # Add
            new_id = cm.add_bridge_config({"name": "Test1", "bot_token": "T1"})
            self.assertEqual(len(cm.get_bridges()), initial_count + 1)
            
            # Read
            b = cm.get_bridge_config(new_id)
            self.assertEqual(b["name"], "Test1")
            self.assertEqual(b["bot_token"], "T1")
            
            # Update
            cm.update_bridge_config(new_id, {"name": "TestUpdated"})
            b2 = cm.get_bridge_config(new_id)
            self.assertEqual(b2["name"], "TestUpdated")
            
            # Delete
            res = cm.delete_bridge_config(new_id)
            self.assertTrue(res)
            self.assertEqual(len(cm.get_bridges()), initial_count)
            
            # Protection against deleting last bridge
            if initial_count == 1:
                last_id = cm.get_bridges()[0]["id"]
                res = cm.delete_bridge_config(last_id)
                self.assertFalse(res)

    def test_bridge_independent_chat_switching(self):
        with TemporaryDirectory() as temp_config_dir:
            cm = ConfigManager(custom_base_dir=temp_config_dir)
            
            b1_id = cm.add_bridge_config({"name": "B1", "conversation_id": "conv1"})
            b2_id = cm.add_bridge_config({"name": "B2", "conversation_id": "conv2"})
            
            cm.update_bridge_config(b1_id, {"conversation_id": "new_conv1"})
            
            b1 = cm.get_bridge_config(b1_id)
            b2 = cm.get_bridge_config(b2_id)
            
            self.assertEqual(b1["conversation_id"], "new_conv1")
            self.assertEqual(b2["conversation_id"], "conv2")

    def test_settings_window_bridge_switching_logic(self):
        from src.ui.settings_window import SettingsWindow
        
        class FakeStringVar:
            def __init__(self, value=""):
                self.val = value
            def set(self, value):
                self.val = value
            def get(self):
                return self.val
                
        class FakeBooleanVar:
            def __init__(self, value=False):
                self.val = value
            def set(self, value):
                self.val = value
            def get(self):
                return self.val

        with TemporaryDirectory() as temp_config_dir:
            cm = ConfigManager(custom_base_dir=temp_config_dir)
            b1_id = cm.add_bridge_config({"name": "Bridge1", "bot_token": "T1"})
            b2_id = cm.add_bridge_config({"name": "Bridge2", "bot_token": "T2"})
            
            sw = SettingsWindow(cm)
            sw.bridges = cm.get_bridges()
            sw.current_bridge_id = b1_id
            
            # Fake UI objects
            sw.var_bridge_name = FakeStringVar("Bridge1")
            sw.var_token = FakeStringVar("T1")
            sw.var_bridge_enabled = FakeBooleanVar(True)
            sw.var_conv_id = FakeStringVar("")
            sw.lbl_token_status = MagicMock()
            sw._refresh_conversation_list = MagicMock()
            
            # Switch to b2
            sw._save_current_form_to_cache()
            sw.var_bridge_name = FakeStringVar("")
            sw.var_token = FakeStringVar("")
            sw._load_bridge_to_form(b2_id)
            
            self.assertEqual(sw.var_bridge_name.get(), "Bridge2")
            self.assertEqual(sw.var_token.get(), "T2")
            
            # Back to b1
            sw._save_current_form_to_cache()
            sw._load_bridge_to_form(b1_id)
            self.assertEqual(sw.var_token.get(), "T1")

    def test_agent_env_isolation(self):
        with TemporaryDirectory() as temp_config_dir:
            cm = ConfigManager(custom_base_dir=temp_config_dir)
            
            p1 = cm.get_agent_env_path("bridge_1")
            p2 = cm.get_agent_env_path("bridge_2")
            
            self.assertNotEqual(p1, p2)
            self.assertTrue("bridge_1" in p1.name)
            self.assertTrue("bridge_2" in p2.name)

    def test_config_sqlite_known_conversations(self):
        """Test reading known conversations from SQLite"""
        with TemporaryDirectory() as temp_config_dir:
            db_dir = Path(temp_config_dir) / ".gemini" / "antigravity"
            db_dir.mkdir(parents=True, exist_ok=True)
            db_path = db_dir / "conversation_summaries.db"
            
            conn = sqlite3.connect(db_path)
            try:
                cursor = conn.cursor()
                cursor.execute("CREATE TABLE conversation_summaries (conversation_id TEXT, title TEXT, last_modified_time INTEGER)")
                cursor.execute("INSERT INTO conversation_summaries VALUES ('uuid-1', 'Project Alpha', 100)")
                cursor.execute("INSERT INTO conversation_summaries VALUES ('uuid-2', 'Project Beta', 200)")
                conn.commit()
            finally:
                conn.close()

            with patch.dict(os.environ, {"USERPROFILE": temp_config_dir}):
                cm = ConfigManager(custom_base_dir=temp_config_dir)
                conversations = cm.get_known_conversations()
                
                self.assertEqual(len(conversations), 2)
                self.assertEqual(conversations[0]["conversation_id"], "uuid-2")
                self.assertEqual(conversations[0]["title"], "Project Beta")
                self.assertEqual(conversations[1]["conversation_id"], "uuid-1")

    def test_bridge_core_isolation(self):
        """Test that two bridges operate independently"""
        with TemporaryDirectory() as temp_config_dir:
            cm = ConfigManager(custom_base_dir=temp_config_dir)
            
            bridge1_config = {
                "id": "bridge1",
                "name": "B1",
                "bot_token": "token1",
                "outbox_dir": str(Path(temp_config_dir) / "outbox1")
            }
            bridge2_config = {
                "id": "bridge2",
                "name": "B2",
                "bot_token": "token2",
                "outbox_dir": str(Path(temp_config_dir) / "outbox2")
            }

            core1 = TelegramBridgeCore(cm, bridge1_config)
            core2 = TelegramBridgeCore(cm, bridge2_config)
            
            self.assertEqual(core1.bridge_id, "bridge1")
            self.assertEqual(core2.bridge_id, "bridge2")
            self.assertEqual(core1.api_url, "https://api.telegram.org/bottoken1")
            self.assertEqual(core2.api_url, "https://api.telegram.org/bottoken2")
            
            self.assertNotEqual(core1.outbox_dir, core2.outbox_dir)

    def test_typing_indicator_loop_logic(self):
        """Test that typing indicator respects timeout without requiring pytest-asyncio plugin"""
        with TemporaryDirectory() as temp_config_dir:
            async def _run():
                cm = ConfigManager(custom_base_dir=temp_config_dir)
                cm.set("typing_timeout_seconds", 1)
                
                bridge_config = {"id": "test", "bot_token": "test", "outbox_dir": str(Path(temp_config_dir))}
                core = TelegramBridgeCore(cm, bridge_config)
                
                core.send_chat_action = AsyncMock(return_value=True)
                core._thinking_chats[12345] = time.time() - 5
                
                core._running = True
                loop_task = asyncio.create_task(core.typing_indicator_loop())
                
                await asyncio.sleep(0.1)
                
                self.assertNotIn(12345, core._thinking_chats)
                core._running = False
                loop_task.cancel()
                try:
                    await loop_task
                except asyncio.CancelledError:
                    pass

            asyncio.run(_run())

    def test_watchdog_monitoring_multiple_bridges(self):
        cm = MagicMock()
        cm.watchdog_check_interval = 1
        
        bridge1 = MagicMock()
        bridge1.bridge_id = "b1"
        bridge1.consecutive_409_count = 0
        
        bridge2 = MagicMock()
        bridge2.bridge_id = "b2"
        bridge2.consecutive_409_count = 3
        
        restart_callback = MagicMock()
        
        watchdog = WatchdogService(
            config_manager=cm,
            restart_callback=restart_callback,
            bridges_ref=lambda: [bridge1, bridge2]
        )
        
        watchdog.check_stuck_409()
        restart_callback.assert_called_once_with("b2")

if __name__ == "__main__":
    unittest.main()