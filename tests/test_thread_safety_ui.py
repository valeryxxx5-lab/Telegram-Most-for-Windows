import sys
import os
from pathlib import Path
import queue
import threading
import time
import tempfile
import unittest

sys.path.insert(0, str(Path(__file__).resolve().parent.parent))

from src.ui.settings_window import SettingsWindow
from src.config_manager import ConfigManager
from src.bridge_core import TelegramBridgeCore, BridgeStatus
from src.watchdog_service import WatchdogService

class TestThreadSafety(unittest.TestCase):
    def setUp(self):
        self.temp_dir = tempfile.TemporaryDirectory()

    def tearDown(self):
        self.temp_dir.cleanup()

    def test_settings_window_queue(self):
        config = ConfigManager(custom_base_dir=self.temp_dir.name)
        gui_queue = queue.Queue()
        window = SettingsWindow(config, gui_queue=gui_queue)
        
        self.assertEqual(window.gui_queue, gui_queue)
        
        # We can queue operations without mainloop running to verify no direct Tk calls crash
        gui_queue.put(('log', {'timestamp': 'now', 'level': 'INFO', 'message': 'Test log'}))
        self.assertFalse(gui_queue.empty())

    def test_bridge_core_consecutive_409(self):
        config = ConfigManager(custom_base_dir=self.temp_dir.name)
        bridge = TelegramBridgeCore(config)
        
        self.assertEqual(bridge.consecutive_409_count, 0)
        self.assertEqual(bridge.last_409_timestamp, 0.0)

    def test_watchdog_bridge_ref(self):
        config = ConfigManager(custom_base_dir=self.temp_dir.name)
        bridge = TelegramBridgeCore(config)
        bridge.consecutive_409_count = 3
        bridge.last_409_timestamp = time.time() - 40 # Past 30s threshold
        
        watchdog = WatchdogService(
            config_manager=config, 
            bridge_core_ref=lambda: bridge
        )
        
        # Replace trigger restart to prevent actual thread start
        triggered = []
        watchdog.trigger_restart = lambda: triggered.append(True)
        
        res = watchdog.check_stuck_409()
        self.assertTrue(res)
        self.assertEqual(len(triggered), 1)

if __name__ == '__main__':
    unittest.main()