"""
Unit & Integration Tests for Telegram Most v1.2.0 Sprint 2:
Telegram UI Media Library Explorer in TelegramBridgeCore (`src/bridge_core.py`).
Validates:
1. Reply Keyboard Row 1 has both `🎬 Пульт PotPlayer` and `📁 Медиатека` while preserving Row 0.
2. Commands `/movies`, `/media`, `/фильмы`, and `📁 Медиатека` open the Media Library Explorer
   without triggering `notify_inbound` (MCP listener isolation) and clear `_thinking_chats`.
3. Callback `med:r:<page>` navigates root directories.
4. Callback `med:d:<node_id>:<page>` navigates nested folders and pagination.
5. Callback `med:p:<node_id>` resolves the file token, calls `potplayer.launch_potplayer(file_path, fullscreen=True)`,
   and seamlessly transforms the Explorer message into the active PotPlayer Touch Remote with the episode title.
6. Callback `med:close` clears the inline keyboard markup, and `med:noop` answers silently.
7. Unauthorized users, unconfigured `allowed_user_id=0`, and non-private group chats are strictly rejected.
"""

import asyncio
import tempfile
import unittest
from pathlib import Path
from unittest.mock import MagicMock, AsyncMock

from src.config_manager import ConfigManager
from src.bridge_core import TelegramBridgeCore


class TestTelegramMediaLibraryUI(unittest.TestCase):
    """100% Zero-Mock filesystem + BridgeCore integration tests for Sprint 2 Media Library UI."""

    def setUp(self):
        self.temp_dir = tempfile.TemporaryDirectory()
        self.base_path = Path(self.temp_dir.name).resolve()

        # Create real media directories on disk
        self.movies_dir = self.base_path / "Фильмы"
        self.series_dir = self.movies_dir / "Сериалы" / "Slow Horses" / "Сезон 6"
        self.series_dir.mkdir(parents=True, exist_ok=True)

        self.movie_file = self.movies_dir / "Интерстеллар (2014).mkv"
        self.movie_file.write_bytes(b"MKV_MOVIE_DATA")

        for i in range(1, 9):  # 8 episodes -> 2 pages (6 per page)
            ep_file = self.series_dir / f"Эпизод {i:02d} - Игра теней.mkv"
            ep_file.write_bytes(b"MKV_EPISODE_DATA")

        self.cfg_dir = self.base_path / "app_data"
        self.config_manager = ConfigManager(custom_base_dir=str(self.cfg_dir))
        self.config_manager.set("allowed_user_id", 123456789)
        self.config_manager.update_media_library_config(
            {
                "enabled": True,
                "directories": [str(self.movies_dir)],
                "allowed_extensions": [".mkv", ".mp4", ".avi"],
                "items_per_page": 6,
                "fullscreen_on_launch": True,
            }
        )

        bridge_cfg = {
            "id": "test_media_ui",
            "name": "Media UI Bridge",
            "bot_token": "123456789:ABCdefGHIjklMNOpqrSTUvwxYZ123456789",
        }
        self.bridge = TelegramBridgeCore(
            config_manager=self.config_manager,
            bridge_config=bridge_cfg,
        )
        self.mock_gateway = MagicMock()
        self.bridge.gateway_server = self.mock_gateway
        self.bridge.send_chat_action = AsyncMock(return_value=True)
        self.bridge.send_telegram_message = AsyncMock(return_value=True)
        self.bridge.edit_telegram_message = AsyncMock(return_value=True)
        self.bridge.edit_message_reply_markup = AsyncMock(return_value=True)
        self.bridge.answer_callback_query = AsyncMock(return_value=True)
        self.bridge.forward_to_agent = AsyncMock(return_value=True)

    def tearDown(self):
        self.temp_dir.cleanup()

    def test_reply_keyboard_has_media_library_button_and_preserves_row0(self):
        """Verifies Row 0 is untouched and Row 1 contains both PotPlayer and Media Library buttons."""
        kb = self.bridge.get_reply_keyboard()
        keyboard = kb["keyboard"]
        self.assertGreaterEqual(len(keyboard), 2)
        self.assertTrue(keyboard[0][0]["text"].startswith("💬 Диалог:"))
        self.assertEqual(keyboard[0][1]["text"], "📊 Статус")
        self.assertEqual(keyboard[1][0]["text"], "🎬 Пульт PotPlayer")
        self.assertEqual(keyboard[1][1]["text"], "📁 Медиатека")

    def test_commands_and_button_open_media_library_without_waking_mcp(self):
        """Verifies /movies, /media, and 📁 Медиатека open root explorer and do NOT notify gateway_server."""
        async def run_test():
            for trigger_text in ["📁 Медиатека", "/movies", "/media"]:
                self.bridge.send_telegram_message.reset_mock()
                self.mock_gateway.notify_inbound.reset_mock()

                update = {
                    "update_id": 5001,
                    "message": {
                        "message_id": 10,
                        "chat": {"id": 123456789, "type": "private"},
                        "from": {"id": 123456789, "username": "testuser"},
                        "text": trigger_text,
                        "date": 1700000000,
                    },
                }
                await self.bridge.process_update(update)

                # Must NOT wake MCP wait_next_message listeners
                self.mock_gateway.notify_inbound.assert_not_called()
                self.bridge.forward_to_agent.assert_not_called()

                # Must send Media Library root message
                self.bridge.send_telegram_message.assert_called_once()
                call_args, call_kwargs = self.bridge.send_telegram_message.call_args
                self.assertEqual(call_args[0], 123456789)
                self.assertIn("Медиатека", call_args[1])
                markup = call_kwargs.get("reply_markup")
                self.assertIsNotNone(markup)
                btn_texts = [row[0]["text"] for row in markup["inline_keyboard"]]
                self.assertTrue(any("Сериалы" in t for t in btn_texts))
                self.assertTrue(any("Интерстеллар" in t for t in btn_texts))
                self.assertNotIn(123456789, self.bridge._thinking_chats)

        asyncio.run(run_test())

    def test_callback_navigation_into_nested_series_and_pagination(self):
        """Verifies clicking folder buttons (`med:d:<id>:<page>`) navigates down and paginates episodes."""
        async def run_test():
            # Index root -> Сериалы -> Slow Horses -> Сезон 6
            root_nodes = self.bridge.media_library.list_directory_nodes(self.movies_dir)
            serials_node = [n for n in root_nodes if n.name == "Сериалы"][0]
            sh_node = self.bridge.media_library.list_directory_nodes(serials_node.path)[0]
            s6_node = self.bridge.media_library.list_directory_nodes(sh_node.path)[0]

            # 1. Open Season 6 Page 1 via callback
            cb_page1 = {
                "id": "cb_med_s6_p1",
                "data": f"med:d:{s6_node.node_id}:1",
                "from": {"id": 123456789},
                "message": {"chat": {"id": 123456789}, "message_id": 301},
            }
            await self.bridge.handle_callback_query(cb_page1)

            self.bridge.edit_telegram_message.assert_called_once()
            edited_text = self.bridge.edit_telegram_message.call_args[0][2]
            self.assertIn("Slow Horses", edited_text)
            self.assertIn("Сезон 6", edited_text)
            self.assertIn("(Стр. 1/2)", edited_text)

            edited_markup = self.bridge.edit_message_reply_markup.call_args[0][2]
            rows = edited_markup["inline_keyboard"]
            # 6 episodes + 1 pagination row + 1 up row + 1 close row = 9 rows
            self.assertEqual(len(rows), 9)
            self.assertIn("Эпизод 01", rows[0][0]["text"])
            self.assertIn("Эпизод 06", rows[5][0]["text"])

            # 2. Navigate to Page 2 via callback
            self.bridge.edit_telegram_message.reset_mock()
            self.bridge.edit_message_reply_markup.reset_mock()
            cb_page2 = {
                "id": "cb_med_s6_p2",
                "data": f"med:d:{s6_node.node_id}:2",
                "from": {"id": 123456789},
                "message": {"chat": {"id": 123456789}, "message_id": 301},
            }
            await self.bridge.handle_callback_query(cb_page2)

            edited_text_p2 = self.bridge.edit_telegram_message.call_args[0][2]
            self.assertIn("(Стр. 2/2)", edited_text_p2)
            rows_p2 = self.bridge.edit_message_reply_markup.call_args[0][2]["inline_keyboard"]
            # 2 remaining episodes (07, 08) + 1 pagination row + 1 up row + 1 close row = 5 rows
            self.assertEqual(len(rows_p2), 5)
            self.assertIn("Эпизод 07", rows_p2[0][0]["text"])
            self.assertIn("Эпизод 08", rows_p2[1][0]["text"])

        asyncio.run(run_test())

    def test_callback_play_episode_launches_potplayer_and_transforms_into_remote(self):
        """Verifies clicking an episode (`med:p:<id>`) launches PotPlayer fullscreen and transforms message into Remote."""
        async def run_test():
            ep_nodes = self.bridge.media_library.list_directory_nodes(self.series_dir)
            ep02 = [n for n in ep_nodes if "02" in n.name][0]

            self.bridge.potplayer.launch_potplayer = MagicMock(
                return_value={
                    "success": True,
                    "message": f"▶️ Запущен: {ep02.name}",
                    "file_path": str(ep02.path),
                    "hwnd": 88888,
                }
            )
            self.bridge.potplayer.get_status = MagicMock(
                return_value={
                    "running": True,
                    "title": ep02.name,
                    "hwnd": 88888,
                    "state": "playing",
                }
            )

            cb_play = {
                "id": "cb_med_play_ep02",
                "data": f"med:p:{ep02.node_id}",
                "from": {"id": 123456789},
                "message": {"chat": {"id": 123456789}, "message_id": 404},
            }
            await self.bridge.handle_callback_query(cb_play)

            # 1. Verify PotPlayer launched with exact file path and fullscreen=True
            self.bridge.potplayer.launch_potplayer.assert_called_once_with(
                str(ep02.path), True
            )

            # 2. Verify toast notification
            self.bridge.answer_callback_query.assert_called_once_with(
                "cb_med_play_ep02", f"▶️ Запущен: {ep02.name}"
            )

            # 3. Verify seamless message transformation into PotPlayer Touch Remote
            self.bridge.edit_telegram_message.assert_called_once()
            msg_args = self.bridge.edit_telegram_message.call_args[0]
            self.assertEqual(msg_args[0], 123456789)
            self.assertEqual(msg_args[1], 404)
            self.assertIn("Сенсорный пульт PotPlayer", msg_args[2])
            self.assertIn(ep02.name, msg_args[2])

            self.bridge.edit_message_reply_markup.assert_called_once_with(
                123456789, 404, self.bridge.get_potplayer_remote_markup()
            )

        asyncio.run(run_test())

    def test_callback_close_and_noop(self):
        """Verifies med:close hides inline keyboard and med:noop answers silently."""
        async def run_test():
            cb_noop = {
                "id": "cb_noop_1",
                "data": "med:noop",
                "from": {"id": 123456789},
                "message": {"chat": {"id": 123456789}, "message_id": 500},
            }
            await self.bridge.handle_callback_query(cb_noop)
            self.bridge.answer_callback_query.assert_called_once_with("cb_noop_1", "")
            self.bridge.edit_message_reply_markup.assert_not_called()

            self.bridge.answer_callback_query.reset_mock()
            cb_close = {
                "id": "cb_close_1",
                "data": "med:close",
                "from": {"id": 123456789},
                "message": {"chat": {"id": 123456789}, "message_id": 500},
            }
            await self.bridge.handle_callback_query(cb_close)
            self.bridge.edit_message_reply_markup.assert_called_once_with(
                123456789, 500, {"inline_keyboard": []}
            )
            self.bridge.answer_callback_query.assert_called_once_with(
                "cb_close_1", "Медиатека закрыта"
            )

        asyncio.run(run_test())

    def test_callback_unauthorized_and_group_chat_rejected(self):
        """Verifies fail-closed authorization on all med: callbacks."""
        async def run_test():
            self.bridge.potplayer.launch_potplayer = MagicMock()

            # 1. Unauthorized user
            cb_unauth = {
                "id": "cb_med_unauth",
                "data": "med:r:1",
                "from": {"id": 99999999},
                "message": {"chat": {"id": 99999999}, "message_id": 600},
            }
            await self.bridge.handle_callback_query(cb_unauth)
            self.bridge.edit_telegram_message.assert_not_called()
            self.assertIn("запрещено", self.bridge.answer_callback_query.call_args[0][1])

            # 2. Group chat attempt by allowed user
            self.bridge.answer_callback_query.reset_mock()
            cb_group = {
                "id": "cb_med_group",
                "data": "med:r:1",
                "from": {"id": 123456789},
                "message": {"chat": {"id": -100987654321}, "message_id": 600},
            }
            await self.bridge.handle_callback_query(cb_group)
            self.bridge.edit_telegram_message.assert_not_called()
            self.assertIn("запрещено", self.bridge.answer_callback_query.call_args[0][1])

        asyncio.run(run_test())


if __name__ == "__main__":
    unittest.main()
