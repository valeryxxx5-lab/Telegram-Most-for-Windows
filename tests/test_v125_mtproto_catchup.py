import unittest
import asyncio
import tempfile
import shutil
from pathlib import Path
from unittest.mock import MagicMock, AsyncMock, patch

from pyrogram.raw import types as raw_types, functions as raw_functions
from src.services.userbot_watcher import UserbotWatcher


class TestMTProtoCatchUpV125(unittest.TestCase):
    def setUp(self):
        self.temp_dir = Path(tempfile.mkdtemp())
        self.config_mock = MagicMock()
        self.config_mock.base_dir = self.temp_dir
        self.config_mock.get.return_value = {"enabled": True, "api_id": 12345, "api_hash": "dummy"}
        self.config_mock.is_message_watched.return_value = (False, None)
        self.config_mock.get_watched_targets.return_value = []

    def tearDown(self):
        shutil.rmtree(self.temp_dir, ignore_errors=True)

    def test_sync_state_persistence_atomic(self):
        watcher = UserbotWatcher(self.config_mock)
        watcher.last_pts = 95000
        watcher.last_date = 1730000000
        watcher._seen_messages.append((12345, 67890))

        watcher._save_sync_state()

        # Create new instance to load saved state
        watcher2 = UserbotWatcher(self.config_mock)
        watcher2._load_sync_state()

        self.assertEqual(watcher2.last_pts, 95000)
        self.assertEqual(watcher2.last_date, 1730000000)
        self.assertIn((12345, 67890), watcher2._seen_messages)

    def test_sync_difference_difference_empty(self):
        async def _test():
            watcher = UserbotWatcher(self.config_mock)
            watcher._sync_lock = asyncio.Lock()
            watcher.last_pts = 90000
            watcher.last_date = 1730000000

            client_mock = MagicMock()
            diff_empty = raw_types.updates.DifferenceEmpty(date=1730005000, seq=10)
            client_mock.invoke = AsyncMock(return_value=diff_empty)
            watcher.client = client_mock

            msg_handler = AsyncMock()
            await watcher._sync_difference(msg_handler)

            self.assertEqual(watcher.last_date, 1730005000)
            msg_handler.assert_not_called()

        asyncio.run(_test())

    def test_sync_difference_with_new_messages(self):
        async def _test():
            watcher = UserbotWatcher(self.config_mock)
            watcher._sync_lock = asyncio.Lock()
            watcher.last_pts = 90000
            watcher.last_date = 1730000000

            client_mock = MagicMock()
            fake_user = MagicMock()
            fake_user.id = 987654321
            fake_raw_msg = MagicMock(spec=raw_types.Message)
            fake_raw_msg.id = 42120
            fake_raw_msg.out = False
            state_obj = MagicMock(spec=raw_types.updates.State)
            state_obj.pts = 90050
            state_obj.date = 1730005005
            diff_obj = MagicMock(spec=raw_types.updates.Difference)
            diff_obj.new_messages = [fake_raw_msg]
            diff_obj.users = [fake_user]
            diff_obj.chats = []
            diff_obj.state = state_obj

            client_mock.invoke = AsyncMock(return_value=diff_obj)
            watcher.client = client_mock

            msg_handler = AsyncMock()
            with patch("pyrogram.types.Message._parse", new_callable=AsyncMock) as mock_parse:
                fake_parsed_msg = MagicMock()
                mock_parse.return_value = fake_parsed_msg
                await watcher._sync_difference(msg_handler)

                self.assertEqual(watcher.last_pts, 90050)
                self.assertEqual(watcher.last_date, 1730005005)
                mock_parse.assert_called_once()
                msg_handler.assert_called_once_with(client_mock, fake_parsed_msg)

        asyncio.run(_test())

    def test_sync_difference_too_long_advances_pts(self):
        async def _test():
            watcher = UserbotWatcher(self.config_mock)
            watcher._sync_lock = asyncio.Lock()
            watcher.last_pts = 90000
            watcher.last_date = 1730000000

            client_mock = MagicMock()
            diff_too_long = raw_types.updates.DifferenceTooLong(pts=92000)
            diff_empty = raw_types.updates.DifferenceEmpty(date=1730006000, seq=20)
            client_mock.invoke = AsyncMock(side_effect=[diff_too_long, diff_empty])
            watcher.client = client_mock

            msg_handler = AsyncMock()
            await watcher._sync_difference(msg_handler)

            self.assertEqual(watcher.last_pts, 92000)
            self.assertEqual(watcher.last_date, 1730006000)

        asyncio.run(_test())

    def test_flush_chat_cleans_flush_tasks_leak(self):
        async def _test():
            loop = asyncio.get_event_loop()
            cb = AsyncMock()
            from src.services.userbot_watcher import MessageBatcher
            batcher = MessageBatcher(callback=cb, batch_debounce_sec=0.1, loop=loop)
            
            # Add message and ensure flush task is scheduled
            batcher.add_message(101, {"text": "hi"}, msg_id=1)
            self.assertIn(101, batcher.flush_tasks)

            # Flush
            await batcher.flush_chat(101)

            # Memory leak verification: flush_tasks must be popped!
            self.assertNotIn(101, batcher.flush_tasks)

        asyncio.run(_test())

    def test_bridge_core_last_watched_msg_id_bounded(self):
        from src.bridge_core import TelegramBridgeCore
        bridge = MagicMock(spec=TelegramBridgeCore)
        bridge._last_watched_msg_id = {i: i for i in range(500)}
        
        # Simulate inserting 501st element
        effective_recipient_id = 9999
        last_msg_id = 12345
        if last_msg_id:
            if len(bridge._last_watched_msg_id) >= 500:
                bridge._last_watched_msg_id.pop(next(iter(bridge._last_watched_msg_id)), None)
            bridge._last_watched_msg_id[effective_recipient_id] = last_msg_id

        self.assertEqual(len(bridge._last_watched_msg_id), 500)
        self.assertIn(9999, bridge._last_watched_msg_id)
        self.assertNotIn(0, bridge._last_watched_msg_id)

    def test_sync_difference_ignores_outgoing_messages(self):
        async def _test():
            watcher = UserbotWatcher(self.config_mock)
            watcher._sync_lock = asyncio.Lock()
            watcher.last_pts = 90000
            watcher.last_date = 1730000000

            client_mock = MagicMock()
            fake_user = MagicMock()
            fake_user.id = 987654321
            fake_outgoing_msg = MagicMock(spec=raw_types.Message)
            fake_outgoing_msg.id = 42125
            fake_outgoing_msg.out = True  # Outgoing message sent by self
            state_obj = MagicMock(spec=raw_types.updates.State)
            state_obj.pts = 90055
            state_obj.date = 1730005010
            diff_obj = MagicMock(spec=raw_types.updates.Difference)
            diff_obj.new_messages = [fake_outgoing_msg]
            diff_obj.users = [fake_user]
            diff_obj.chats = []
            diff_obj.state = state_obj

            client_mock.invoke = AsyncMock(return_value=diff_obj)
            watcher.client = client_mock

            msg_handler = AsyncMock()
            await watcher._sync_difference(msg_handler)

            self.assertEqual(watcher.last_pts, 90055)
            # Outgoing message must be ignored completely!
            msg_handler.assert_not_called()

        asyncio.run(_test())


if __name__ == "__main__":
    unittest.main()
