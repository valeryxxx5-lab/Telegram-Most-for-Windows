"""
Unit tests for AutostartManager.
"""

import sys
import unittest
from unittest.mock import patch, MagicMock
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent.parent))

from src.utils.autostart import AutostartManager

class TestAutostartManager(unittest.TestCase):

    def test_get_executable_command_custom(self):
        cmd = AutostartManager.get_executable_command("C:\\Program Files\\TelegramMost\\TelegramMost.exe")
        self.assertIn("TelegramMost.exe", cmd)
        self.assertIn("--minimized", cmd)

    @patch("src.utils.autostart.winreg")
    def test_set_autostart_non_windows_safe(self, mock_winreg):
        # Mock winreg so tests don't modify the real Windows registry
        mock_winreg.OpenKey.return_value = MagicMock()
        res = AutostartManager.set_autostart(True)
        self.assertIsInstance(res, bool)

        res2 = AutostartManager.set_autostart(False)
        self.assertIsInstance(res2, bool)

    @patch("src.utils.autostart.winreg")
    def test_is_autostart_enabled(self, mock_winreg):
        mock_winreg.QueryValueEx.return_value = ("cmd", 1)
        enabled = AutostartManager.is_autostart_enabled()
        self.assertIsInstance(enabled, bool)

if __name__ == "__main__":
    unittest.main()