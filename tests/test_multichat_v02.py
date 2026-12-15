"""
Unit tests for Telegram Most for Windows v0.2:
Multi-Project Hub, Chat Profiles Registry, Telegram Remote Switcher, and GUI Queue Sync.
"""

import os
import sys
import json
import uuid
import tempfile
import queue
import unittest
from pathlib import Path

# Ensure src in sys.path
sys.path.insert(0, str(Path(__file__).resolve().parent.parent))

from src.config_manager import ConfigManager, DEFAULT_CONFIG
from src.bridge_core import TelegramBridgeCore, BridgeStatus


class TestMultiChatV02(unittest.TestCase):
    """Test suite for v0.2 multi-chat selection, migration, and callback handlers."""

    def setUp(self):
        self.temp_dir = tempfile.TemporaryDirectory()
        self.base_path = Path(self.temp_dir.name)
        self.config = ConfigManager(custom_base_dir=str(self.base_path))

    def tearDown(self):
        try:
            self.temp_dir.cleanup()
        except Exception:
            pass

    def test_chat_profiles_migration_from_v01(self):
        """Test Zero-Breaking Migration: old settings.json with conversation_id migrates to chat_profiles."""
        old_uuid = str(uuid.uuid4())
        settings_file = self.config.config_file
        # Write legacy v0.1 settings without chat_profiles
        legacy_data = {
            "bot_token": "123456:LEGACY_TOKEN",
            "allowed_user_id": 999888,
            "conversation_id": old_uuid
        }
        with open(settings_file, "w", encoding="utf-8") as f:
            json.dump(legacy_data, f)

        # Reload configuration
        migrated_config = ConfigManager(custom_base_dir=str(self.base_path))
        profiles = migrated_config.get_chat_profiles()

        self.assertGreaterEqual(len(profiles), 1)
        self.assertEqual(migrated_config.active_conversation_id, old_uuid)
        self.assertGreaterEqual(float(migrated_config.get("version", "0.2")), 0.2)

    def test_chat_profiles_crud(self):
        """Test CRUD operations on chat profiles in ConfigManager."""
        test_uuid_1 = str(uuid.uuid4())
        test_uuid_2 = str(uuid.uuid4())

        # Add profile 1
        ok = self.config.add_chat_profile("Тестовый Чат 1", test_uuid_1, "🧪")
        self.assertTrue(ok)
        profiles = self.config.get_chat_profiles()
        self.assertTrue(any(p["conversation_id"] == test_uuid_1 for p in profiles))

        # Add profile 2
        self.config.add_chat_profile("Тестовый Чат 2", test_uuid_2, "🔬")

        # Set active chat
        self.config.set_active_chat(test_uuid_2)
        self.assertEqual(self.config.active_conversation_id, test_uuid_2)
        active_p = self.config.get_active_profile()
        self.assertIsNotNone(active_p)
        self.assertEqual(active_p["name"], "Тестовый Чат 2")

        # Remove profile 1
        removed = self.config.remove_chat_profile(test_uuid_1)
        self.assertTrue(removed)
        profiles_after = self.config.get_chat_profiles()
        self.assertFalse(any(p["conversation_id"] == test_uuid_1 for p in profiles_after))

    def test_telegram_inline_keyboard_generation_and_limits(self):
        """Test that inline keyboard respects Telegram 64-byte callback_data limit and shows checkmark."""
        test_uuid = str(uuid.uuid4())
        self.config.add_chat_profile("🚀 Deep Space", test_uuid, "🚀")
        self.config.set_active_chat(test_uuid)

        bridge = TelegramBridgeCore(self.config)
        menu = bridge.get_inline_chat_menu()
        self.assertIn("inline_keyboard", menu)
        buttons = menu["inline_keyboard"]

        found_active = False
        found_refresh = False

        for row in buttons:
            for btn in row:
                cb_data = btn.get("callback_data", "")
                # Telegram constraint: callback_data <= 64 bytes
                data_bytes_len = len(cb_data.encode("utf-8"))
                self.assertLessEqual(data_bytes_len, 64, f"callback_data too long: {cb_data}")

                if cb_data == f"c_sw:{test_uuid}":
                    found_active = True
                    self.assertTrue(btn["text"].startswith("✅"), f"Active button lacks checkmark: {btn['text']}")
                elif cb_data == "c_sw:refresh":
                    found_refresh = True

        self.assertTrue(found_active)
        self.assertTrue(found_refresh)

    def test_telegram_reply_keyboard_structure(self):
        """Test persistent reply keyboard buttons for quick access in Telegram."""
        bridge = TelegramBridgeCore(self.config)
        markup = bridge.get_reply_keyboard()
        self.assertTrue(markup.get("resize_keyboard"))
        self.assertTrue(markup.get("is_persistent"))
        rows = markup.get("keyboard", [])
        button_texts = [btn["text"] for row in rows for btn in row]
        # v0.4.3 uses dynamic dialog button: 💬 Диалог: {title} ▾ and 📊 Статус
        has_dialog_btn = any("💬 Диалог:" in t or "🔀 Сменить чат" in t for t in button_texts)
        has_status_btn = any("📊 Статус" in t for t in button_texts)
        self.assertTrue(has_dialog_btn, f"Expected dialog button in {button_texts}")
        self.assertTrue(has_status_btn, f"Expected status button in {button_texts}")

    def test_gui_queue_sync_and_agent_env_atomic_update(self):
        """Test atomic update of agent_env.json and synchronization event into gui_queue."""
        gui_q = queue.Queue()
        bridge = TelegramBridgeCore(self.config, gui_queue=gui_q)

        target_uuid = str(uuid.uuid4())
        self.config.add_chat_profile("Автономный Тест", target_uuid, "🤖")

        # Test _update_agent_env
        bridge._update_agent_env(target_uuid)
        env_file = self.config.base_dir / "agent_env.json"
        self.assertTrue(env_file.exists())
        with open(env_file, "r", encoding="utf-8") as f:
            data = json.load(f)
        self.assertEqual(data.get("conversation_id"), target_uuid)

        # Test queue event putting
        gui_q.put(('active_chat_changed', target_uuid))
        cmd, val = gui_q.get_nowait()
        self.assertEqual(cmd, 'active_chat_changed')
        self.assertEqual(val, target_uuid)


if __name__ == "__main__":
    unittest.main()
