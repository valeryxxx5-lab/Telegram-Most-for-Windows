"""
Unit tests for ConfigManager.
"""

import os
import sys
import shutil
import tempfile
import unittest
import asyncio
from pathlib import Path

# Add project root to sys.path
sys.path.insert(0, str(Path(__file__).resolve().parent.parent))

from src.config_manager import ConfigManager, DEFAULT_CONFIG

class TestConfigManager(unittest.TestCase):

    def setUp(self):
        self.test_dir = tempfile.mkdtemp()
        self.config = ConfigManager(custom_base_dir=self.test_dir)

    def tearDown(self):
        shutil.rmtree(self.test_dir, ignore_errors=True)

    def test_default_values(self):
        self.assertEqual(self.config.allowed_user_id, DEFAULT_CONFIG["allowed_user_id"])
        self.assertEqual(self.config.bot_token, DEFAULT_CONFIG["bot_token"])
        self.assertEqual(self.config.voice_enabled, DEFAULT_CONFIG["voice_enabled"])
        self.assertEqual(self.config.tts_voice, DEFAULT_CONFIG["tts_voice"])
        self.assertEqual(self.config.watchdog_check_interval, 15)

    def test_save_and_reload(self):
        self.config.set("bot_token", "123456:TEST_TOKEN_SECRET", auto_save=True)
        self.config.set("allowed_user_id", 987654321, auto_save=True)
        self.config.set("conversation_id", "conv_abc_123", auto_save=True)

        # Reload in a new instance
        reloaded = ConfigManager(custom_base_dir=self.test_dir)
        self.assertEqual(reloaded.bot_token, "123456:TEST_TOKEN_SECRET")
        self.assertEqual(reloaded.allowed_user_id, 987654321)
        self.assertEqual(reloaded.conversation_id, "conv_abc_123")

    def test_atomic_file_integrity(self):
        self.assertTrue(self.config.config_file.exists())
        self.assertTrue(self.config.logs_dir.exists())
        self.assertTrue(self.config.outbox_dir.exists())
        self.assertTrue(self.config.outbox_failed_dir.exists())
        self.assertTrue(self.config.temp_dir.exists())

    def test_validate_empty_token(self):
        loop = asyncio.new_event_loop()
        asyncio.set_event_loop(loop)
        valid, msg, bot = loop.run_until_complete(self.config.validate_bot_token(""))
        loop.close()
        self.assertFalse(valid)
        self.assertIn("не указан", msg)
        self.assertIsNone(bot)

    def test_find_brain_conversations(self):
        # Create a mock brain directory
        brain = Path(self.test_dir) / ".gemini" / "antigravity" / "brain"
        uuid_1 = "12345678-1234-5678-1234-567812345678"
        uuid_2 = "11111111-2222-3333-4444-555555555555"
        (brain / uuid_1).mkdir(parents=True)
        (brain / uuid_2).mkdir(parents=True)
        (brain / "tempmediaStorage").mkdir(parents=True)
        (brain / ".hidden_session").mkdir(parents=True)

        old_home = os.environ.get("USERPROFILE")
        try:
            os.environ["USERPROFILE"] = self.test_dir
            convs = self.config.find_active_brain_conversations()
            self.assertIn(uuid_1, convs)
            self.assertIn(uuid_2, convs)
            self.assertNotIn("tempmediaStorage", convs)
            self.assertNotIn(".hidden_session", convs)
        finally:
            if old_home is not None:
                os.environ["USERPROFILE"] = old_home

if __name__ == "__main__":
    unittest.main()