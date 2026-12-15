"""
Test suite for Telegram Most v1.1.2 / v1.2.0: PotPlayer Media Remote feature.
Validates PotPlayerController Win32 API execution, command mapping,
fullscreen launch polling, file extension validation, bridge integration,
inline remote markup, Reply Keyboard layout, and callback query handling.
"""

import sys
import ctypes
import asyncio
import tempfile
import unittest
from pathlib import Path
from unittest.mock import MagicMock, AsyncMock, patch

from src.config_manager import ConfigManager
from src.bridge_core import TelegramBridgeCore
from src.services.potplayer_controller import (
    PotPlayerController,
    COMMAND_MAP,
    CMD_PLAY_PAUSE,
    CMD_STOP,
    CMD_REWIND_30S,
    CMD_FORWARD_30S,
    CMD_REWIND_5S,
    CMD_FORWARD_5S,
    CMD_VOLUME_UP,
    CMD_VOLUME_DOWN,
    CMD_MUTE,
    CMD_AUDIO_TRACK,
    CMD_SUBTITLES,
    CMD_FULLSCREEN,
)


class TestPotPlayerController(unittest.TestCase):
    """Unit tests for PotPlayerController."""

    def setUp(self):
        self.controller = PotPlayerController()

    def test_command_mapping_codes(self):
        """Verifies all expected PotPlayer command codes."""
        self.assertEqual(COMMAND_MAP["play_pause"][0], CMD_PLAY_PAUSE)
        self.assertEqual(COMMAND_MAP["stop"][0], CMD_STOP)
        self.assertEqual(COMMAND_MAP["rw30"][0], CMD_REWIND_30S)
        self.assertEqual(COMMAND_MAP["ff30"][0], CMD_FORWARD_30S)
        self.assertEqual(COMMAND_MAP["rw5"][0], CMD_REWIND_5S)
        self.assertEqual(COMMAND_MAP["ff5"][0], CMD_FORWARD_5S)
        self.assertEqual(COMMAND_MAP["volup"][0], CMD_VOLUME_UP)
        self.assertEqual(COMMAND_MAP["voldn"][0], CMD_VOLUME_DOWN)
        self.assertEqual(COMMAND_MAP["mute"][0], CMD_MUTE)
        self.assertEqual(COMMAND_MAP["audio"][0], CMD_AUDIO_TRACK)
        self.assertEqual(COMMAND_MAP["subs"][0], CMD_SUBTITLES)
        self.assertEqual(COMMAND_MAP["fullscreen"][0], CMD_FULLSCREEN)

    @patch.object(PotPlayerController, "find_potplayer_hwnd", return_value=None)
    def test_get_status_when_not_running(self, mock_find):
        status = self.controller.get_status()
        self.assertFalse(status["running"])
        self.assertEqual(status["title"], "Не запущен")
        self.assertIsNone(status["hwnd"])

    @patch.object(PotPlayerController, "find_potplayer_hwnd", return_value=12345)
    @patch.object(PotPlayerController, "get_window_title", return_value="Movie.mkv")
    def test_get_status_when_running(self, mock_title, mock_find):
        status = self.controller.get_status()
        self.assertTrue(status["running"])
        self.assertEqual(status["title"], "Movie.mkv")
        self.assertEqual(status["hwnd"], 12345)

    @patch.object(PotPlayerController, "find_potplayer_hwnd", return_value=None)
    def test_execute_action_potplayer_not_running(self, mock_find):
        res = self.controller.execute_action("play_pause")
        self.assertFalse(res["success"])
        self.assertIn("не запущен", res["message"])

    @patch.object(PotPlayerController, "find_potplayer_hwnd", return_value=54321)
    def test_execute_action_success(self, mock_find):
        mock_windll = MagicMock()
        mock_windll.user32.PostMessageW.return_value = 1
        with patch.object(ctypes, "windll", mock_windll, create=True):
            res = self.controller.execute_action("play_pause")
            self.assertTrue(res["success"])
            self.assertEqual(res["message"], "⏯️ Плей / Пауза")
            mock_windll.user32.PostMessageW.assert_called_once_with(54321, 0x0111, CMD_PLAY_PAUSE, 0)

    @patch.object(PotPlayerController, "find_potplayer_hwnd", return_value=54321)
    def test_execute_action_close_player(self, mock_find):
        mock_windll = MagicMock()
        mock_windll.user32.PostMessageW.return_value = 1
        with patch.object(ctypes, "windll", mock_windll, create=True):
            res = self.controller.execute_action("close_player")
            self.assertTrue(res["success"])
            self.assertIn("закрывается", res["message"])
            mock_windll.user32.PostMessageW.assert_called_once_with(54321, 0x0010, 0, 0)

    def test_execute_action_unknown(self):
        with patch.object(PotPlayerController, "find_potplayer_hwnd", return_value=54321):
            res = self.controller.execute_action("unknown_action_xyz")
            self.assertFalse(res["success"])
            self.assertIn("Неизвестная команда", res["message"])

    def test_launch_potplayer_with_file_and_fullscreen_polling(self):
        """Verifies launch_potplayer validates file extension, spawns process, polls HWND, and sends CMD_FULLSCREEN."""
        with tempfile.TemporaryDirectory() as tmp:
            tmp_path = Path(tmp)
            fake_exe = tmp_path / "PotPlayerMini64.exe"
            fake_exe.write_bytes(b"MZ_FAKE")
            movie_file = tmp_path / "Slow.Horses.S06E01.mkv"
            movie_file.write_bytes(b"MKV_DATA")

            controller = PotPlayerController(custom_path=str(fake_exe))
            mock_windll = MagicMock()
            mock_windll.user32.PostMessageW.return_value = 1

            # Simulate HWND appearing on second poll call (first None before launch, then None, then 77777)
            with patch.object(ctypes, "windll", mock_windll, create=True), \
                 patch("subprocess.Popen") as mock_popen, \
                 patch.object(PotPlayerController, "find_potplayer_hwnd", side_effect=[None, None, 77777]):
                res = controller.launch_potplayer(
                    file_path=str(movie_file),
                    fullscreen=True,
                    poll_timeout=1.0,
                    poll_interval=0.01,
                )
                self.assertTrue(res["success"])
                self.assertIn("Slow.Horses.S06E01.mkv", res["message"])
                self.assertEqual(res["hwnd"], 77777)
                mock_popen.assert_called_once()
                mock_windll.user32.PostMessageW.assert_called_once_with(77777, 0x0111, CMD_FULLSCREEN, 0)

    def test_launch_potplayer_rejects_invalid_extension_or_missing_file(self):
        """Verifies launch_potplayer blocks non-video extensions (.exe, .bat) and missing files."""
        with tempfile.TemporaryDirectory() as tmp:
            tmp_path = Path(tmp)
            bad_file = tmp_path / "malware.exe"
            bad_file.write_bytes(b"MZ")

            res_bad = self.controller.launch_potplayer(file_path=str(bad_file))
            self.assertFalse(res_bad["success"])
            self.assertIn("Неподдерживаемое расширение", res_bad["message"])

            res_missing = self.controller.launch_potplayer(file_path=str(tmp_path / "missing.mkv"))
            self.assertFalse(res_missing["success"])
            self.assertIn("Файл не найден", res_missing["message"])


class TestBridgeCorePotPlayerIntegration(unittest.TestCase):
    """Integration tests for TelegramBridgeCore PotPlayer remote."""

    def setUp(self):
        self.temp_dir = tempfile.TemporaryDirectory()
        self.cfg_dir = Path(self.temp_dir.name)
        self.config_manager = ConfigManager(custom_base_dir=str(self.cfg_dir))
        self.config_manager.set("allowed_user_id", 123456789)
        bridge_cfg = {
            "bridge_id": "test_pot",
            "bridge_name": "Test Pot Bridge",
            "bot_token": "123456789:ABCdefGHIjklMNOpqrSTUvwxYZ123456789",
        }
        self.bridge = TelegramBridgeCore(
            config_manager=self.config_manager,
            bridge_config=bridge_cfg,
        )

    def tearDown(self):
        self.temp_dir.cleanup()

    def test_reply_keyboard_preserves_first_row_and_adds_potplayer_button(self):
        """Verifies row 0 is untouched (regression guard for test_v043) and row 1 has PotPlayer button."""
        kb = self.bridge.get_reply_keyboard()
        keyboard = kb["keyboard"]
        self.assertGreaterEqual(len(keyboard), 2)
        # Row 0
        self.assertTrue(keyboard[0][0]["text"].startswith("💬 Диалог:"))
        self.assertEqual(keyboard[0][1]["text"], "📊 Статус")
        # Row 1
        self.assertEqual(keyboard[1][0]["text"], "🎬 Пульт PotPlayer")

    def test_remote_inline_markup_structure(self):
        """Verifies rows and callback data of remote inline markup."""
        markup = self.bridge.get_potplayer_remote_markup()
        rows = markup["inline_keyboard"]
        self.assertEqual(len(rows), 6)

        # Row 0: rew30, play_pause, ff30
        self.assertEqual(rows[0][0]["callback_data"], "pot:rw30")
        self.assertEqual(rows[0][1]["callback_data"], "pot:play_pause")
        self.assertEqual(rows[0][2]["callback_data"], "pot:ff30")

        # Row 1: voldn, volup, mute
        self.assertEqual(rows[1][0]["callback_data"], "pot:voldn")
        self.assertEqual(rows[1][0]["text"], "🔉 Тише")
        self.assertEqual(rows[1][1]["callback_data"], "pot:volup")
        self.assertEqual(rows[1][1]["text"], "🔊 Громче")
        self.assertEqual(rows[1][2]["callback_data"], "pot:mute")

        # Row 2: prev, fullscreen, next
        self.assertEqual(rows[2][0]["callback_data"], "pot:prev")
        self.assertEqual(rows[2][1]["callback_data"], "pot:fullscreen")
        self.assertEqual(rows[2][2]["callback_data"], "pot:next")

        # Row 3: launch, close_player
        self.assertEqual(rows[3][0]["callback_data"], "pot:launch")
        self.assertEqual(rows[3][1]["callback_data"], "pot:close_player")

        # Row 4: status, close
        self.assertEqual(rows[4][0]["callback_data"], "pot:status")
        self.assertEqual(rows[4][1]["callback_data"], "pot:close")

        # Row 5: mode switcher to music (v1.2.0 Sprint 3)
        self.assertEqual(rows[5][0]["callback_data"], "pot:mode:music")

    def test_process_update_remote_command(self):
        """Verifies sending /remote or button text displays remote markup without LLM."""
        async def run_test():
            self.bridge.send_telegram_message = AsyncMock(return_value=True)
            self.bridge.potplayer.get_status = MagicMock(return_value={"running": True, "title": "Series.S01E01.mkv"})

            update = {
                "update_id": 9991,
                "message": {
                    "message_id": 101,
                    "chat": {"id": 123456789},
                    "from": {"id": 123456789, "username": "testuser"},
                    "text": "🎬 Пульт PotPlayer",
                    "date": 1700000000,
                },
            }
            await self.bridge.process_update(update)

            self.bridge.send_telegram_message.assert_called_once()
            call_args = self.bridge.send_telegram_message.call_args[0]
            self.assertEqual(call_args[0], 123456789)
            self.assertIn("Сенсорный пульт PotPlayer", call_args[1])
            self.assertIn("Series.S01E01.mkv", call_args[1])

            # Verify thinking chats is cleared
            self.assertNotIn(123456789, self.bridge._thinking_chats)

        asyncio.run(run_test())

    def test_handle_callback_query_potplayer_action(self):
        """Verifies callback query execution and fast toast response."""
        async def run_test():
            self.bridge.answer_callback_query = AsyncMock(return_value=True)
            self.bridge.potplayer.execute_action = MagicMock(
                return_value={"success": True, "message": "⏯️ Плей / Пауза"}
            )

            cb = {
                "id": "cb_query_pot_1",
                "data": "pot:play_pause",
                "message": {"chat": {"id": 123456789}, "message_id": 202},
            }
            await self.bridge.handle_callback_query(cb)

            self.bridge.potplayer.execute_action.assert_called_once_with("play_pause")
            self.bridge.answer_callback_query.assert_called_once_with("cb_query_pot_1", "⏯️ Плей / Пауза")

        asyncio.run(run_test())

    def test_handle_callback_query_potplayer_close(self):
        """Verifies pot:close clears reply markup."""
        async def run_test():
            self.bridge.edit_message_reply_markup = AsyncMock(return_value=True)
            self.bridge.answer_callback_query = AsyncMock(return_value=True)

            cb = {
                "id": "cb_query_pot_close",
                "data": "pot:close",
                "message": {"chat": {"id": 123456789}, "message_id": 202},
            }
            await self.bridge.handle_callback_query(cb)
            self.bridge.edit_message_reply_markup.assert_called_once_with(123456789, 202, {"inline_keyboard": []})
            self.bridge.answer_callback_query.assert_called_once_with("cb_query_pot_close", "Пульт скрыт")

        asyncio.run(run_test())

    def test_handle_callback_query_potplayer_status(self):
        """Verifies pot:status updates message text and markup."""
        async def run_test():
            self.bridge.edit_telegram_message = AsyncMock(return_value=True)
            self.bridge.edit_message_reply_markup = AsyncMock(return_value=True)
            self.bridge.answer_callback_query = AsyncMock(return_value=True)
            self.bridge.potplayer.get_status = MagicMock(return_value={"running": True, "title": "Movie.mkv"})

            cb = {
                "id": "cb_query_pot_status",
                "data": "pot:status",
                "message": {"chat": {"id": 123456789}, "message_id": 202},
            }
            await self.bridge.handle_callback_query(cb)

            self.bridge.edit_telegram_message.assert_called_once()
            self.assertIn("Movie.mkv", self.bridge.edit_telegram_message.call_args[0][2])
            self.bridge.edit_message_reply_markup.assert_called_once()
            self.bridge.answer_callback_query.assert_called_once_with("cb_query_pot_status", "Статус обновлен")

        asyncio.run(run_test())

    def test_handle_callback_query_potplayer_launch(self):
        """Verifies pot:launch triggers launch action."""
        async def run_test():
            self.bridge.edit_telegram_message = AsyncMock(return_value=True)
            self.bridge.edit_message_reply_markup = AsyncMock(return_value=True)
            self.bridge.answer_callback_query = AsyncMock(return_value=True)
            self.bridge.potplayer.execute_action = MagicMock(
                return_value={"success": True, "message": "🚀 PotPlayer запускается..."}
            )

            cb = {
                "id": "cb_query_pot_launch",
                "data": "pot:launch",
                "message": {"chat": {"id": 123456789}, "message_id": 202},
            }
            await self.bridge.handle_callback_query(cb)

            self.bridge.potplayer.execute_action.assert_called_once_with("launch")
            self.bridge.answer_callback_query.assert_called_once_with(
                "cb_query_pot_launch", "🚀 PotPlayer запускается..."
            )

        asyncio.run(run_test())

    def test_handle_callback_query_potplayer_unauthorized(self):
        """Verifies unauthorized chat or user cannot execute potplayer callbacks."""
        async def run_test():
            self.bridge.answer_callback_query = AsyncMock(return_value=True)
            self.bridge.potplayer.execute_action = MagicMock()

            cb = {
                "id": "cb_unauth",
                "data": "pot:play_pause",
                "from": {"id": 999999999},
                "message": {"chat": {"id": 999999999}, "message_id": 202},
            }
            await self.bridge.handle_callback_query(cb)

            self.bridge.potplayer.execute_action.assert_not_called()
            self.bridge.answer_callback_query.assert_called_once()
            self.assertIn("запрещено", self.bridge.answer_callback_query.call_args[0][1])

        asyncio.run(run_test())

    def test_handle_callback_query_potplayer_unconfigured_rejected(self):
        """Verifies potplayer callbacks are strictly rejected when allowed_user_id is unconfigured (0 or None)."""
        async def run_test():
            self.bridge.config_manager.set("allowed_user_id", 0)
            self.bridge.answer_callback_query = AsyncMock(return_value=True)
            self.bridge.potplayer.execute_action = MagicMock()

            cb = {
                "id": "cb_unconfigured",
                "data": "pot:play_pause",
                "from": {"id": 123456789},
                "message": {"chat": {"id": 123456789}, "message_id": 202},
            }
            await self.bridge.handle_callback_query(cb)

            self.bridge.potplayer.execute_action.assert_not_called()
            self.bridge.answer_callback_query.assert_called_once()
            self.assertIn("запрещено", self.bridge.answer_callback_query.call_args[0][1])

        asyncio.run(run_test())

    def test_handle_callback_query_potplayer_group_chat_rejected(self):
        """Verifies potplayer callbacks are rejected when clicked from a non-private chat."""
        async def run_test():
            self.bridge.answer_callback_query = AsyncMock(return_value=True)
            self.bridge.potplayer.execute_action = MagicMock()

            cb = {
                "id": "cb_group",
                "data": "pot:play_pause",
                "from": {"id": 123456789},
                "message": {"chat": {"id": -100123456789}, "message_id": 202},
            }
            await self.bridge.handle_callback_query(cb)

            self.bridge.potplayer.execute_action.assert_not_called()
            self.bridge.answer_callback_query.assert_called_once()
            self.assertIn("запрещено", self.bridge.answer_callback_query.call_args[0][1])

        asyncio.run(run_test())

    def test_find_potplayer_hwnd_prefers_window_with_title(self):
        """Verifies find_potplayer_hwnd prefers window with active title when multiple windows exist."""
        controller = PotPlayerController()
        mock_windll = MagicMock()
        mock_windll.user32.IsWindowVisible.return_value = True

        def fake_get_class(h, buf, n):
            buf.value = "PotPlayer64"
            return len("PotPlayer64")

        mock_windll.user32.GetClassNameW.side_effect = fake_get_class

        def fake_enum(cb, lparam):
            cb(1001, 0)
            cb(2002, 0)
            return True

        mock_windll.user32.EnumWindows.side_effect = fake_enum

        with patch("sys.platform", "win32"), \
             patch.object(ctypes, "windll", mock_windll, create=True), \
             patch("ctypes.WINFUNCTYPE", side_effect=lambda *args: (lambda fn: fn), create=True), \
             patch.object(controller, "get_window_title") as mock_title:
            mock_title.side_effect = lambda h: "Big Buck Bunny" if h == 2002 else ""
            hwnd = controller.find_potplayer_hwnd()
            self.assertEqual(hwnd, 2002)

    def test_get_potplayer_remote_text_escapes_backticks(self):
        """Verifies backticks in media titles are escaped to prevent Markdown breakage."""
        self.bridge.potplayer.get_status = MagicMock(
            return_value={
                "running": True,
                "title": "Movie `Special` 1080p.mkv",
            }
        )
        text = self.bridge.get_potplayer_remote_text()
        self.assertNotIn("`Special`", text)
        self.assertIn("'Special'", text)


if __name__ == "__main__":
    unittest.main()
