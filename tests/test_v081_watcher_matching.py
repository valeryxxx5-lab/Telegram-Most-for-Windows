import os
import shutil
import unittest
from pathlib import Path
from tempfile import TemporaryDirectory
from src.config_manager import ConfigManager

class TestWatcherMatchingV081(unittest.TestCase):
    def setUp(self):
        self.temp_dir = TemporaryDirectory()
        self.config_dir = Path(self.temp_dir.name)
        self.config = ConfigManager(custom_base_dir=str(self.config_dir))
        with self.config._lock:
            self.config._config["watcher"]["targets"] = []
            self.config.save()

    def tearDown(self):
        self.temp_dir.cleanup()

    def test_1_match_by_name_without_username(self):
        """Test contact 'Планшет' added by name only (no @username, chat_id=0)."""
        self.config.add_watched_target(
            name="Планшет",
            username="",
            chat_id=0,
            chat_type="user",
            keywords=[]
        )

        # Message arrives from user with name 'Планшет'
        is_watched, target = self.config.is_message_watched(
            chat_id=987654,
            username="",
            text="Тестовое сообщение с планшета",
            sender_name="Планшет",
            chat_title=""
        )

        self.assertTrue(is_watched)
        self.assertIsNotNone(target)
        self.assertEqual(target.get("name"), "Планшет")
        # Auto-learning chat_id verified
        self.assertEqual(target.get("chat_id"), 987654)

    def test_2_auto_learning_persistence(self):
        """Test that auto-learned chat_id is persisted to disk config."""
        self.config.add_watched_target(
            name="Планшет",
            username="",
            chat_id=0,
            chat_type="user"
        )

        is_watched, _ = self.config.is_message_watched(
            chat_id=112233,
            username="",
            text="Привет",
            sender_name="Планшет"
        )
        self.assertTrue(is_watched)

        # Reload ConfigManager from disk to verify persistence
        new_cm = ConfigManager(custom_base_dir=str(self.config_dir))
        targets = new_cm.get_watched_targets()
        tablet_targets = [t for t in targets if t.get("name") == "Планшет"]
        self.assertEqual(len(tablet_targets), 1)
        self.assertEqual(tablet_targets[0].get("chat_id"), 112233)

    def test_3_match_by_chat_title_group(self):
        """Test matching group chats by title."""
        self.config.add_watched_target(
            name="Склад-А Логистика",
            username="",
            chat_id=0,
            chat_type="group"
        )

        is_watched, target = self.config.is_message_watched(
            chat_id=-1001234567,
            username="",
            text="Погрузка в Берлине согласована",
            sender_name="Диспетчер",
            chat_title="Склад-А Логистика"
        )

        self.assertTrue(is_watched)
        self.assertIsNotNone(target)
        self.assertEqual(target.get("name"), "Склад-А Логистика")
        self.assertEqual(target.get("chat_id"), -1001234567)

    def test_4_keyword_filtering(self):
        """Test keyword filtering on matched targets."""
        self.config.add_watched_target(
            name="Партнер",
            username="partner_user",
            chat_id=0,
            chat_type="user",
            keywords=["договор", "счет"]
        )

        # Message without keywords -> should NOT match
        is_watched, _ = self.config.is_message_watched(
            chat_id=5555,
            username="partner_user",
            text="Привет, как дела?",
            sender_name="Партнер"
        )
        self.assertFalse(is_watched)

        # Message with keyword -> should match
        is_watched, target = self.config.is_message_watched(
            chat_id=5555,
            username="partner_user",
            text="Высылаю договор на подпись",
            sender_name="Партнер"
        )
        self.assertTrue(is_watched)
        self.assertIsNotNone(target)

    def test_5_false_positive_rejection(self):
        """Test that unmonitored senders/groups are rejected."""
        self.config.add_watched_target(
            name="Планшет",
            username="",
            chat_id=0,
            chat_type="user"
        )

        is_watched, target = self.config.is_message_watched(
            chat_id=777777,
            username="random_spammer",
            text="Купите акции",
            sender_name="Спам Бот",
            chat_title="Случайный чат"
        )
        self.assertFalse(is_watched)
        self.assertIsNone(target)

if __name__ == "__main__":
    unittest.main()
