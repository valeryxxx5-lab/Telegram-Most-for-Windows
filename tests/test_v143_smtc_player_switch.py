"""
Unit & Integration Tests for Telegram Most v1.4.3:
Windows SMTC multi-player detection, explicit player selection, targeted playback dispatch,
and Telegram Music Remote player switcher buttons (`sysmed:sel:<idx>`).
"""

import asyncio
import ctypes
import sys
import tempfile
import unittest
from pathlib import Path
from types import SimpleNamespace
from unittest.mock import AsyncMock, MagicMock, patch

sys.path.insert(0, str(Path(__file__).resolve().parent.parent))

from src.bridge_core import TelegramBridgeCore
from src.config_manager import ConfigManager
from src.services.system_media_controller import (
    SystemMediaController,
    VK_ESCAPE,
    VK_F,
    VK_VOLUME_UP,
    SCAN_ESCAPE,
    SCAN_F,
    KEYEVENTF_KEYUP,
    SW_RESTORE,
)


class _FakeSmtcSession:
    def __init__(self, app_id: str, playback_status: int, title: str, artist: str):
        self.source_app_user_model_id = app_id
        self._playback_status = playback_status
        self._title = title
        self._artist = artist
        self.play_pause_calls = 0
        self.next_calls = 0
        self.prev_calls = 0
        self.stop_calls = 0

    def get_playback_info(self):
        return SimpleNamespace(playback_status=self._playback_status)

    async def try_get_media_properties_async(self):
        return SimpleNamespace(title=self._title, artist=self._artist)

    async def try_toggle_play_pause_async(self):
        self.play_pause_calls += 1
        self._playback_status = 5 if self._playback_status == 4 else 4
        return True

    async def try_skip_next_async(self):
        self.next_calls += 1
        return True

    async def try_skip_previous_async(self):
        self.prev_calls += 1
        return True

    async def try_stop_async(self):
        self.stop_calls += 1
        self._playback_status = 5
        return True


class _FakeSmtcManager:
    def __init__(self, sessions):
        self._sessions = sessions

    def get_sessions(self):
        return list(self._sessions)


class TestSmtcMultiPlayerSwitching(unittest.TestCase):
    """Verifies Windows SMTC source formatting, session selection, and isolated dispatch."""

    def test_format_smtc_source_name(self):
        self.assertEqual(SystemMediaController._format_smtc_source_name("ru.yandex.desktop.music"), "Яндекс Музыка")
        self.assertEqual(SystemMediaController._format_smtc_source_name("MSEdge"), "Edge")
        self.assertEqual(SystemMediaController._format_smtc_source_name("Spotify.exe"), "Spotify")
        self.assertEqual(SystemMediaController._format_smtc_source_name("chrome.exe"), "Chrome")
        self.assertEqual(SystemMediaController._format_smtc_source_name("brave.exe"), "Brave")
        self.assertIsNone(SystemMediaController._format_smtc_source_name("PotPlayerMini64.exe"))

    def test_targeted_smtc_dispatch_yandex_vs_edge(self):
        ctrl = SystemMediaController()
        edge = _FakeSmtcSession("MSEdge", 5, "YouTube Video Title", "ChannelX")
        yandex = _FakeSmtcSession("ru.yandex.desktop.music", 5, "Whispers in the Wind", "UFO")
        fake_mgr = _FakeSmtcManager([edge, yandex])

        async def _get_mgr():
            return fake_mgr

        with patch("sys.platform", "win32"), \
             patch.object(ctrl, "_is_win32_mocked", return_value=False), \
             patch.object(ctrl, "_get_smtc_manager", side_effect=_get_mgr):
            sessions = ctrl.list_media_sessions()
            self.assertEqual(len(sessions), 2)
            # Yandex Music prioritized before Edge
            self.assertEqual(sessions[0]["app_id"], "ru.yandex.desktop.music")
            self.assertEqual(sessions[0]["source"], "Яндекс Музыка")
            self.assertTrue(sessions[0]["is_selected"])
            self.assertEqual(sessions[1]["app_id"], "MSEdge")
            self.assertEqual(sessions[1]["source"], "Edge")

            # Play/pause targets Yandex Music only, Edge untouched
            mock_windll = MagicMock()
            with patch.object(ctypes, "windll", mock_windll, create=True):
                res = ctrl.execute_action("play_pause")
                self.assertTrue(res["success"])
                self.assertEqual(res["via"], "smtc")
                self.assertEqual(res["app_id"], "ru.yandex.desktop.music")
                self.assertEqual(yandex.play_pause_calls, 1)
                self.assertEqual(edge.play_pause_calls, 0)
                mock_windll.user32.keybd_event.assert_not_called()

                # Switch explicit selection to Edge -> next & play_pause target Edge only
                sel = ctrl.select_session("MSEdge")
                self.assertEqual(sel["source"], "Edge")
                status = ctrl.get_status()
                self.assertEqual(status["source"], "Edge")
                self.assertIn("YouTube Video Title", status["track"])

                ctrl.execute_action("play_pause")
                ctrl.execute_action("next")
                self.assertEqual(edge.play_pause_calls, 1)
                self.assertEqual(edge.next_calls, 1)
                self.assertEqual(yandex.play_pause_calls, 1)

                # System volume still uses VK_VOLUME_UP via keybd_event
                vol_res = ctrl.execute_action("volup")
                self.assertTrue(vol_res["success"])
                self.assertEqual(vol_res["vk_code"], VK_VOLUME_UP)
                self.assertEqual(mock_windll.user32.keybd_event.call_count, 2)

    def test_smtc_empty_falls_back_to_keybd_event(self):
        ctrl = SystemMediaController()
        fake_mgr = _FakeSmtcManager([])

        async def _get_mgr():
            return fake_mgr

        mock_windll = MagicMock()
        with patch("sys.platform", "win32"), \
             patch.object(ctrl, "_is_win32_mocked", return_value=False), \
             patch.object(ctrl, "_get_smtc_manager", side_effect=_get_mgr), \
             patch.object(ctrl, "_get_user32", return_value=mock_windll.user32), \
             patch.object(ctrl, "find_active_media_windows", return_value=[]):
            res = ctrl.execute_action("play_pause")
            self.assertTrue(res["success"])
            self.assertNotIn("via", res)
            self.assertEqual(mock_windll.user32.keybd_event.call_count, 2)

    def test_youtube_fullscreen_and_exit_fullscreen_hotkeys(self):
        """v1.4.4: fullscreen/exit_fullscreen focus YouTube browser window and send F / Esc."""
        ctrl = SystemMediaController()
        ctrl._selected_app_id = "MSEdge"
        mock_windll = MagicMock()
        mock_windll.user32.IsIconic.return_value = True
        mock_windll.user32.GetForegroundWindow.return_value = 999
        mock_windll.user32.GetWindowThreadProcessId.return_value = 100
        mock_windll.kernel32.GetCurrentThreadId.return_value = 200

        with patch("sys.platform", "win32"), \
             patch.object(ctypes, "windll", mock_windll, create=True), \
             patch.object(ctrl, "_find_browser_window_hwnd", return_value=777) as mock_find:
            res_fs = ctrl.execute_action("fullscreen")
            self.assertTrue(res_fs["success"])
            self.assertEqual(res_fs["hwnd"], 777)
            self.assertEqual(res_fs["vk_code"], VK_F)
            mock_find.assert_called_with(preferred_source="Edge")
            mock_windll.user32.ShowWindow.assert_called_with(777, SW_RESTORE)
            mock_windll.user32.SetForegroundWindow.assert_called_with(777)
            calls_fs = mock_windll.user32.keybd_event.call_args_list
            self.assertEqual(calls_fs[0][0], (VK_F, SCAN_F, 0, 0))
            self.assertEqual(calls_fs[1][0], (VK_F, SCAN_F, KEYEVENTF_KEYUP, 0))

            mock_windll.user32.keybd_event.reset_mock()
            res_esc = ctrl.execute_action("exit_fullscreen")
            self.assertTrue(res_esc["success"])
            self.assertEqual(res_esc["vk_code"], VK_ESCAPE)
            calls_esc = mock_windll.user32.keybd_event.call_args_list
            self.assertEqual(calls_esc[0][0], (VK_ESCAPE, SCAN_ESCAPE, 0, 0))
            self.assertEqual(calls_esc[1][0], (VK_ESCAPE, SCAN_ESCAPE, KEYEVENTF_KEYUP, 0))

    def test_youtube_fullscreen_no_browser_window_returns_error(self):
        ctrl = SystemMediaController()
        mock_windll = MagicMock()
        with patch("sys.platform", "win32"), \
             patch.object(ctypes, "windll", mock_windll, create=True), \
             patch.object(ctrl, "_find_browser_window_hwnd", return_value=None):
            res = ctrl.execute_action("fullscreen")
            self.assertFalse(res["success"])
            mock_windll.user32.keybd_event.assert_not_called()

    def test_v145_background_youtube_tab_activates_before_fullscreen(self):
        """v1.4.5: When browser is on another tab, fullscreen activates the YouTube tab via UIA first."""
        ctrl = SystemMediaController()
        mock_user32 = MagicMock()
        mock_user32.IsIconic.return_value = False
        mock_user32.GetForegroundWindow.return_value = 111
        with patch("sys.platform", "win32"), \
             patch.object(ctrl, "_is_win32_mocked", return_value=False), \
             patch.object(ctrl, "_get_user32", return_value=mock_user32), \
             patch.object(ctrl, "_get_active_smtc_track_hint", return_value=("Edge", "Modern Warfare 4 Review")), \
             patch.object(ctrl, "_find_browser_window_hwnd", return_value=888), \
             patch.object(ctrl, "_focus_window") as mock_focus, \
             patch.object(ctrl, "_get_window_title", return_value="Google Search — Microsoft Edge"), \
             patch.object(ctrl, "_activate_youtube_tab_uia", return_value="SELECTED") as mock_uia, \
             patch("src.services.system_media_controller.time.sleep") as mock_sleep:
            res = ctrl.execute_action("fullscreen")
            self.assertTrue(res["success"])
            mock_uia.assert_called_once_with(888, title_hint="Modern Warfare 4 Review")
            self.assertEqual(mock_focus.call_count, 2)
            mock_sleep.assert_called_with(0.30)
            mock_user32.keybd_event.assert_any_call(VK_F, SCAN_F, 0, 0)

    def test_v145_fast_path_skips_uia_when_already_on_youtube_tab(self):
        """v1.4.5: Fast path skips UIA PowerShell call if active tab title already matches YouTube video."""
        ctrl = SystemMediaController()
        mock_user32 = MagicMock()
        with patch("sys.platform", "win32"), \
             patch.object(ctrl, "_is_win32_mocked", return_value=False), \
             patch.object(ctrl, "_get_user32", return_value=mock_user32), \
             patch.object(ctrl, "_get_active_smtc_track_hint", return_value=("Edge", "Modern Warfare 4 Review")), \
             patch.object(ctrl, "_find_browser_window_hwnd", return_value=888), \
             patch.object(ctrl, "_focus_window"), \
             patch.object(ctrl, "_get_window_title", return_value="(1) Modern Warfare 4 Review - YouTube — Microsoft Edge"), \
             patch.object(ctrl, "_activate_youtube_tab_uia") as mock_uia, \
             patch("src.services.system_media_controller.time.sleep") as mock_sleep:
            res = ctrl.execute_action("fullscreen")
            self.assertTrue(res["success"])
            mock_uia.assert_not_called()
            mock_sleep.assert_called_with(0.08)

    def test_v145_activate_youtube_tab_uia_env_passing(self):
        """v1.4.5: _activate_youtube_tab_uia passes title hint safely via TGMOST_TAB_HINT env var."""
        ctrl = SystemMediaController()
        unsafe_hint = "Video'; Start-Process calc; #'"
        fake_proc = SimpleNamespace(stdout="SELECTED\n")
        with patch("sys.platform", "win32"), \
             patch.object(ctrl, "_is_win32_mocked", return_value=False), \
             patch("src.services.system_media_controller.subprocess.run", return_value=fake_proc) as mock_run:
            state = ctrl._activate_youtube_tab_uia(54321, title_hint=unsafe_hint)
            self.assertEqual(state, "SELECTED")
            cmd_args = mock_run.call_args.args[0]
            passed_env = mock_run.call_args.kwargs["env"]
            self.assertEqual(passed_env["TGMOST_HWND"], "54321")
            self.assertEqual(passed_env["TGMOST_TAB_HINT"], unsafe_hint)
            self.assertNotIn("Start-Process calc", cmd_args[-1])


class TestTelegramMusicSwitcherCallbacks(unittest.IsolatedAsyncioTestCase):
    """Integration tests for player switcher buttons & `sysmed:sel:*` callbacks in TelegramBridgeCore."""

    async def test_music_remote_switcher_markup_and_selection_callback(self):
        with tempfile.TemporaryDirectory() as td:
            cm = ConfigManager(custom_base_dir=td)
            cm.set("allowed_user_id", 123456789)
            cm.set("language", "ru")

            bridge = TelegramBridgeCore(
                config_manager=cm,
                bridge_config={
                    "id": "smtc_test",
                    "name": "SMTC Test",
                    "bot_token": "test_token",
                    "conversation_id": "conv-smtc",
                    "outbox_dir": str(Path(td) / "outbox"),
                },
            )
            bridge.edit_telegram_message = AsyncMock(return_value=True)
            bridge.edit_message_reply_markup = AsyncMock(return_value=True)
            bridge.answer_callback_query = AsyncMock(return_value=True)

            sessions_state = [
                {
                    "app_id": "ru.yandex.desktop.music",
                    "source": "Яндекс Музыка",
                    "track": "UFO — Whispers in the Wind",
                    "artist": "UFO",
                    "playing": True,
                    "is_selected": True,
                },
                {
                    "app_id": "MSEdge",
                    "source": "Edge",
                    "track": "StopGame — Review",
                    "artist": "StopGame",
                    "playing": False,
                    "is_selected": False,
                },
            ]

            def fake_list():
                return [dict(item) for item in sessions_state]

            def fake_select(app_id):
                chosen = None
                for item in sessions_state:
                    item["is_selected"] = (item["app_id"] == app_id)
                    if item["is_selected"]:
                        chosen = dict(item)
                return chosen

            def fake_status():
                sel = next((s for s in sessions_state if s["is_selected"]), sessions_state[0])
                return {
                    "running": True,
                    "playing": sel["playing"],
                    "track": sel["track"],
                    "source": sel["source"],
                    "app_id": sel["app_id"],
                    "sessions": fake_list(),
                    "hwnd": None,
                    "display": f"{sel['track']} ({sel['source']})",
                }

            bridge.system_media.list_media_sessions = MagicMock(side_effect=fake_list)
            bridge.system_media.select_session = MagicMock(side_effect=fake_select)
            bridge.system_media.get_status = MagicMock(side_effect=fake_status)

            markup = bridge.get_music_remote_markup()
            # Row 0 stays playback controls for backwards compatibility
            self.assertEqual(markup["inline_keyboard"][0][1]["callback_data"], "sysmed:play_pause")
            # Yandex Music selected -> no browser fullscreen buttons yet
            cbs_initial = [b["callback_data"] for r in markup["inline_keyboard"] for b in r]
            self.assertNotIn("sysmed:fullscreen", cbs_initial)
            # Switcher buttons present on row 2
            switcher_row = markup["inline_keyboard"][2]
            self.assertEqual(switcher_row[0]["callback_data"], "sysmed:sel:0")
            self.assertIn("Яндекс Музыка", switcher_row[0]["text"])
            self.assertEqual(switcher_row[1]["callback_data"], "sysmed:sel:1")
            self.assertIn("Edge", switcher_row[1]["text"])

            # Authorized switch to Edge (`sysmed:sel:1`)
            await bridge.handle_callback_query({
                "id": "cb_sel_edge",
                "data": "sysmed:sel:1",
                "from": {"id": 123456789},
                "message": {"chat": {"id": 123456789}, "message_id": 888},
            })
            bridge.system_media.select_session.assert_called_once_with("MSEdge")
            bridge.edit_telegram_message.assert_awaited_once()
            self.assertIn("Edge", bridge.edit_telegram_message.call_args.args[2])
            bridge.answer_callback_query.assert_awaited_once_with("cb_sel_edge", "🎛️ Активный плеер: Edge")

            # After switching to Edge -> fullscreen & exit_fullscreen buttons appear
            markup_edge = bridge.get_music_remote_markup()
            cbs_edge = [b["callback_data"] for r in markup_edge["inline_keyboard"] for b in r]
            self.assertIn("sysmed:fullscreen", cbs_edge)
            self.assertIn("sysmed:exit_fullscreen", cbs_edge)

            # Unauthorized switch blocked fail-closed
            bridge.system_media.select_session.reset_mock()
            await bridge.handle_callback_query({
                "id": "cb_unauth",
                "data": "sysmed:sel:0",
                "from": {"id": 999999999},
                "message": {"chat": {"id": 999999999}, "message_id": 888},
            })
            bridge.system_media.select_session.assert_not_called()


if __name__ == "__main__":
    unittest.main()
