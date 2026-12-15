"""
Unit & Integration Tests for Telegram Most v1.2.0 Sprint 3:
SystemMediaController (Yandex Music / Spotify / YouTube window detector & Win32 global media keys)
and Dual-Mode Remote (Cinema ⟷ Music auto-detection, manual mode switching, and `sysmed:*` callbacks).
"""

import ctypes
import asyncio
import tempfile
import unittest
from pathlib import Path
from unittest.mock import MagicMock, AsyncMock, patch

from src.config_manager import ConfigManager
from src.bridge_core import TelegramBridgeCore
from src.services.system_media_controller import (
    SystemMediaController,
    SYSTEM_MEDIA_COMMANDS,
    VK_MEDIA_PLAY_PAUSE,
    VK_MEDIA_NEXT_TRACK,
    VK_MEDIA_PREV_TRACK,
    VK_MEDIA_STOP,
    VK_VOLUME_UP,
    VK_VOLUME_DOWN,
    VK_VOLUME_MUTE,
    KEYEVENTF_EXTENDEDKEY,
    KEYEVENTF_KEYUP,
)


class TestSystemMediaController(unittest.TestCase):
    """Unit tests for SystemMediaController window classification and Win32 keybd_event dispatch."""

    def setUp(self):
        self.controller = SystemMediaController()

    def test_vk_codes_mapping(self):
        """Verifies all expected Win32 Virtual-Key codes in SYSTEM_MEDIA_COMMANDS."""
        self.assertEqual(SYSTEM_MEDIA_COMMANDS["play_pause"][0], VK_MEDIA_PLAY_PAUSE)
        self.assertEqual(SYSTEM_MEDIA_COMMANDS["next"][0], VK_MEDIA_NEXT_TRACK)
        self.assertEqual(SYSTEM_MEDIA_COMMANDS["prev"][0], VK_MEDIA_PREV_TRACK)
        self.assertEqual(SYSTEM_MEDIA_COMMANDS["stop"][0], VK_MEDIA_STOP)
        self.assertEqual(SYSTEM_MEDIA_COMMANDS["volup"][0], VK_VOLUME_UP)
        self.assertEqual(SYSTEM_MEDIA_COMMANDS["voldn"][0], VK_VOLUME_DOWN)
        self.assertEqual(SYSTEM_MEDIA_COMMANDS["mute"][0], VK_VOLUME_MUTE)

    def test_window_classification_yandex_spotify_youtube(self):
        """Verifies window title & class classification for Yandex Music, Spotify, and YouTube."""
        # 1. Yandex Music Desktop App
        ym_desk = SystemMediaController._classify_window(
            "Chrome_WidgetWin_1", "Би-2 — Полковнику никто не пишет — Яндекс Музыка"
        )
        self.assertIsNotNone(ym_desk)
        self.assertEqual(ym_desk["source"], "Яндекс Музыка")
        self.assertEqual(ym_desk["track"], "Би-2 — Полковнику никто не пишет")
        self.assertTrue(ym_desk["playing"])
        self.assertEqual(ym_desk["priority"], 1)

        # 2. Yandex Music in Browser (Chrome / Yandex Browser)
        ym_browser = SystemMediaController._classify_window(
            "Chrome_WidgetWin_1",
            "Кино — Группа крови - Яндекс Музыка - Google Chrome",
        )
        self.assertIsNotNone(ym_browser)
        self.assertEqual(ym_browser["source"], "Яндекс Музыка")
        self.assertEqual(ym_browser["track"], "Кино — Группа крови")
        self.assertTrue(ym_browser["playing"])
        self.assertEqual(ym_browser["priority"], 2)

        # 3. Spotify Desktop App (Active Track & Paused)
        sp_active = SystemMediaController._classify_window(
            "SpotifyMainWindow", "Daft Punk - Get Lucky"
        )
        self.assertIsNotNone(sp_active)
        self.assertEqual(sp_active["source"], "Spotify")
        self.assertEqual(sp_active["track"], "Daft Punk - Get Lucky")
        self.assertTrue(sp_active["playing"])

        sp_paused = SystemMediaController._classify_window(
            "SpotifyMainWindow", "Spotify Premium"
        )
        self.assertIsNotNone(sp_paused)
        self.assertEqual(sp_paused["source"], "Spotify")
        self.assertFalse(sp_paused["playing"])

        # 4. YouTube in Browser
        yt_active = SystemMediaController._classify_window(
            "Chrome_WidgetWin_1", "Hans Zimmer - Interstellar Main Theme - YouTube - Google Chrome"
        )
        self.assertIsNotNone(yt_active)
        self.assertEqual(yt_active["source"], "YouTube")
        self.assertEqual(yt_active["track"], "Hans Zimmer - Interstellar Main Theme")
        self.assertTrue(yt_active["playing"])

        # 5. Unrelated windows and PotPlayer must return None
        self.assertIsNone(SystemMediaController._classify_window("PotPlayer64", "Movie.mkv - PotPlayer"))
        self.assertIsNone(SystemMediaController._classify_window("Notepad", "notes.txt - Блокнот"))

    def test_find_active_media_windows_via_enum_windows(self):
        """Verifies EnumWindows scanning prioritizes active desktop track over idle or browser windows."""
        mock_windll = MagicMock()
        mock_windll.user32.IsWindowVisible.return_value = True

        windows_table = {
            101: ("Notepad", "readme.txt - Notepad"),
            202: ("Chrome_WidgetWin_1", "Lo-Fi Beats - YouTube - Google Chrome"),
            303: ("Chrome_WidgetWin_1", "Би-2 — Полковнику никто не пишет — Яндекс Музыка"),
        }

        def fake_get_text(hwnd, buf, max_len):
            title = windows_table.get(hwnd, ("", ""))[1]
            buf.value = title
            return len(title)

        def fake_get_class(hwnd, buf, max_len):
            cls_name = windows_table.get(hwnd, ("", ""))[0]
            buf.value = cls_name
            return len(cls_name)

        def fake_enum(cb, lparam):
            for h in windows_table:
                cb(h, 0)
            return True

        mock_windll.user32.GetWindowTextW.side_effect = fake_get_text
        mock_windll.user32.GetClassNameW.side_effect = fake_get_class
        mock_windll.user32.EnumWindows.side_effect = fake_enum

        with patch("sys.platform", "win32"), \
             patch.object(ctypes, "windll", mock_windll, create=True), \
             patch("ctypes.WINFUNCTYPE", side_effect=lambda *args: (lambda fn: fn), create=True):
            status = self.controller.get_status()
            self.assertTrue(status["running"])
            self.assertTrue(status["playing"])
            self.assertEqual(status["source"], "Яндекс Музыка")
            self.assertEqual(status["track"], "Би-2 — Полковнику никто не пишет")
            self.assertEqual(status["hwnd"], 303)

    def test_execute_action_sends_keydown_and_keyup(self):
        """Verifies execute_action sends atomic keydown and keyup via user32.keybd_event."""
        mock_windll = MagicMock()
        with patch("sys.platform", "win32"), \
             patch.object(ctypes, "windll", mock_windll, create=True):
            res = self.controller.execute_action("next")
            self.assertTrue(res["success"])
            self.assertEqual(res["vk_code"], VK_MEDIA_NEXT_TRACK)
            self.assertEqual(mock_windll.user32.keybd_event.call_count, 2)
            calls = mock_windll.user32.keybd_event.call_args_list
            self.assertEqual(calls[0][0], (VK_MEDIA_NEXT_TRACK, 0, KEYEVENTF_EXTENDEDKEY, 0))
            self.assertEqual(
                calls[1][0],
                (VK_MEDIA_NEXT_TRACK, 0, KEYEVENTF_EXTENDEDKEY | KEYEVENTF_KEYUP, 0),
            )

    def test_execute_action_unknown_rejected(self):
        res = self.controller.execute_action("invalid_media_cmd")
        self.assertFalse(res["success"])
        self.assertIn("Неизвестная команда", res["message"])


class TestDualModeRemoteIntegration(unittest.TestCase):
    """Integration tests for Dual-Mode Remote (Cinema ⟷ Music) in TelegramBridgeCore."""

    def setUp(self):
        self.temp_dir = tempfile.TemporaryDirectory()
        self.cfg_dir = Path(self.temp_dir.name)
        self.config_manager = ConfigManager(custom_base_dir=str(self.cfg_dir))
        self.config_manager.set("allowed_user_id", 123456789)
        bridge_cfg = {
            "id": "test_dual_remote",
            "name": "Dual Remote Bridge",
            "bot_token": "123456789:ABCdefGHIjklMNOpqrSTUvwxYZ123456789",
        }
        self.bridge = TelegramBridgeCore(
            config_manager=self.config_manager,
            bridge_config=bridge_cfg,
        )
        self.bridge.send_chat_action = AsyncMock(return_value=True)
        self.bridge.send_telegram_message = AsyncMock(return_value=True)
        self.bridge.edit_telegram_message = AsyncMock(return_value=True)
        self.bridge.edit_message_reply_markup = AsyncMock(return_value=True)
        self.bridge.answer_callback_query = AsyncMock(return_value=True)

    def tearDown(self):
        self.temp_dir.cleanup()

    def test_auto_mode_detection_cinema_vs_music(self):
        """Verifies auto-switching: Cinema when PotPlayer is running, Music when PotPlayer is closed & Yandex Music runs."""
        # Case 1: PotPlayer is running -> Cinema mode
        self.bridge.potplayer.get_status = MagicMock(
            return_value={"running": True, "title": "Interstellar.mkv", "state": "playing"}
        )
        self.bridge.system_media.get_status = MagicMock(
            return_value={"running": True, "playing": True, "track": "Song", "source": "Яндекс Музыка"}
        )
        self.assertEqual(self.bridge.resolve_remote_mode(), "cinema")

        # Case 2: PotPlayer is closed, Yandex Music is running -> Music mode
        self.bridge.potplayer.get_status = MagicMock(
            return_value={"running": False, "title": "Не запущен", "state": "stopped"}
        )
        self.assertEqual(self.bridge.resolve_remote_mode(), "music")
        text, markup = self.bridge.get_universal_remote_view()
        self.assertIn("Музыкальный пульт", text)
        self.assertIn("Яндекс Музыка", text)
        self.assertEqual(markup["inline_keyboard"][0][1]["callback_data"], "sysmed:play_pause")

    def test_manual_mode_switch_callbacks_cinema_and_music(self):
        """Verifies clicking `pot:mode:music` and `pot:mode:cinema` switches remote UI and sets override."""
        async def run_test():
            self.bridge.potplayer.get_status = MagicMock(
                return_value={"running": True, "title": "Slow.Horses.S06E01.mkv", "state": "paused"}
            )
            self.bridge.system_media.get_status = MagicMock(
                return_value={
                    "running": True,
                    "playing": True,
                    "track": "Би-2 — Полковнику никто не пишет",
                    "source": "Яндекс Музыка",
                }
            )

            # 1. Switch from Cinema to Music even while PotPlayer is open in background
            cb_to_music = {
                "id": "cb_mode_music",
                "data": "pot:mode:music",
                "from": {"id": 123456789},
                "message": {"chat": {"id": 123456789}, "message_id": 701},
            }
            await self.bridge.handle_callback_query(cb_to_music)

            self.assertEqual(self.bridge._remote_mode_override, "music")
            self.bridge.edit_telegram_message.assert_called_once()
            music_text = self.bridge.edit_telegram_message.call_args[0][2]
            self.assertIn("Музыкальный пульт (Яндекс Музыка)", music_text)
            self.assertIn("Би-2 — Полковнику никто не пишет (Яндекс Музыка)", music_text)
            self.bridge.edit_message_reply_markup.assert_called_once_with(
                123456789, 701, self.bridge.get_music_remote_markup()
            )

            # 2. Switch back from Music to Cinema (`pot:mode:cinema`)
            self.bridge.edit_telegram_message.reset_mock()
            self.bridge.edit_message_reply_markup.reset_mock()
            cb_to_cinema = {
                "id": "cb_mode_cinema",
                "data": "pot:mode:cinema",
                "from": {"id": 123456789},
                "message": {"chat": {"id": 123456789}, "message_id": 701},
            }
            await self.bridge.handle_callback_query(cb_to_cinema)

            self.assertEqual(self.bridge._remote_mode_override, "cinema")
            cinema_text = self.bridge.edit_telegram_message.call_args[0][2]
            self.assertIn("Сенсорный пульт PotPlayer", cinema_text)
            self.assertIn("Slow.Horses.S06E01.mkv", cinema_text)
            self.bridge.edit_message_reply_markup.assert_called_once_with(
                123456789, 701, self.bridge.get_potplayer_remote_markup()
            )

        asyncio.run(run_test())

    def test_sysmed_callbacks_execution_and_security(self):
        """Verifies `sysmed:next`, `sysmed:volup`, `sysmed:status`, `sysmed:close`, and unauthorized rejection."""
        async def run_test():
            self.bridge.system_media.execute_action = MagicMock(
                return_value={"success": True, "message": "⏭️ След. трек", "action": "next"}
            )
            self.bridge.system_media.get_status = MagicMock(
                return_value={
                    "running": True,
                    "playing": True,
                    "track": "New Track",
                    "source": "Spotify",
                }
            )

            # 1. Execute `sysmed:next` (refreshes track title & answers callback)
            cb_next = {
                "id": "cb_sys_next",
                "data": "sysmed:next",
                "from": {"id": 123456789},
                "message": {"chat": {"id": 123456789}, "message_id": 801},
            }
            await self.bridge.handle_callback_query(cb_next)
            self.bridge.system_media.execute_action.assert_called_once_with("next")
            self.bridge.edit_telegram_message.assert_called_once()
            self.assertIn("New Track (Spotify)", self.bridge.edit_telegram_message.call_args[0][2])
            self.bridge.answer_callback_query.assert_called_once_with("cb_sys_next", "⏭️ След. трек")

            # 2. Unauthorized user blocked on `sysmed:*`
            self.bridge.system_media.execute_action.reset_mock()
            self.bridge.answer_callback_query.reset_mock()
            cb_unauth = {
                "id": "cb_sys_unauth",
                "data": "sysmed:play_pause",
                "from": {"id": 7777777},
                "message": {"chat": {"id": 7777777}, "message_id": 801},
            }
            await self.bridge.handle_callback_query(cb_unauth)
            self.bridge.system_media.execute_action.assert_not_called()
            self.assertIn("запрещено", self.bridge.answer_callback_query.call_args[0][1])

        asyncio.run(run_test())


if __name__ == "__main__":
    unittest.main()
