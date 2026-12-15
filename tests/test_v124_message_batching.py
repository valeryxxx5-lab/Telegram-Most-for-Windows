import pytest
import asyncio
import time
from unittest.mock import MagicMock, AsyncMock, patch
from typing import Dict, Any, List
from pathlib import Path
import tempfile
import shutil

from src.services.userbot_watcher import MessageBatcher, UserbotWatcher, _extract_typing_chat_id
from src.bridge_core import BridgeCore, TelegramBridgeCore
from pyrogram.raw.types import (
    UpdateUserTyping,
    UpdateChatUserTyping,
    UpdateChannelUserTyping,
    SendMessageTypingAction,
    SendMessageCancelAction,
)


def _create_batcher(callback_mock, debounce=0.1, max_wait=0.5, typing_ext=0.2):
    loop = asyncio.get_event_loop()
    return MessageBatcher(
        callback=callback_mock,
        batch_debounce_sec=debounce,
        batch_max_wait_sec=max_wait,
        typing_extension_sec=typing_ext,
        loop=loop,
    )


def test_burst_batching():
    async def _test():
        callback_mock = AsyncMock()
        batcher = _create_batcher(callback_mock)
        chat_id = 123

        # 1. Add first message
        batcher.add_message(
            chat_id=chat_id,
            message_data={"text": "Hello", "timestamp": time.time(), "name": "Test User"},
            msg_id=1,
        )

        # Wait a bit, but less than debounce (0.1)
        await asyncio.sleep(0.02)

        # 2. Add second message (burst)
        batcher.add_message(
            chat_id=chat_id,
            message_data={"text": "World", "timestamp": time.time(), "name": "Test User"},
            msg_id=2,
        )

        # Wait for debounce to expire
        await asyncio.sleep(0.15)
        await batcher.flush_all()

        # Callback should have been called once with combined text
        assert callback_mock.call_count == 1
        call_args = callback_mock.call_args[0]

        assert "Hello" in call_args[3]
        assert "World" in call_args[3]
        assert call_args[3].count("[") >= 2  # Timestamps present
        assert call_args[9] == 2  # last_msg_id

    asyncio.run(_test())


def test_typing_debounce_extension():
    async def _test():
        callback_mock = AsyncMock()
        batcher = _create_batcher(callback_mock)
        chat_id = 456

        # 1. Add message
        batcher.add_message(
            chat_id=chat_id,
            message_data={"text": "First part", "timestamp": time.time(), "name": "Test User"},
            msg_id=10,
        )

        # 2. Wait a bit, simulate typing
        await asyncio.sleep(0.05)
        batcher.record_typing(chat_id)

        # 3. Wait past normal debounce (0.1), but inside typing extension (0.2)
        await asyncio.sleep(0.08)

        # Shouldn't be called yet because typing extended it
        assert callback_mock.call_count == 0

        # 4. Add second message
        batcher.add_message(
            chat_id=chat_id,
            message_data={"text": "Second part", "timestamp": time.time(), "name": "Test User"},
            msg_id=11,
        )

        # 5. Wait for debounce to expire
        await asyncio.sleep(0.3)
        await batcher.flush_all()

        assert callback_mock.call_count == 1
        call_args = callback_mock.call_args[0]
        assert "First part" in call_args[3]
        assert "Second part" in call_args[3]
        assert call_args[9] == 11

    asyncio.run(_test())


def test_max_cutoff():
    async def _test():
        callback_mock = AsyncMock()
        # debounce=0.15, max_wait=0.4, typing_ext=0.25
        batcher = _create_batcher(callback_mock, debounce=0.15, max_wait=0.4, typing_ext=0.25)
        chat_id = 789

        # 1. Add first message at t=0
        batcher.add_message(
            chat_id=chat_id,
            message_data={"text": "Msg 1"},
            msg_id=1,
        )

        # Add messages and typing with interval 0.08s (< debounce 0.15s)
        # 5 iterations * 0.08s = 0.40s. Max wait is 0.40s.
        for i in range(2, 6):
            await asyncio.sleep(0.08)
            batcher.record_typing(chat_id)
            batcher.add_message(
                chat_id=chat_id,
                message_data={"text": f"Msg {i}"},
                msg_id=i,
            )

        # At this point, t >= 0.40s, max cutoff must trigger flush
        await asyncio.sleep(0.1)
        await batcher.flush_all()

        assert callback_mock.call_count == 1
        call_args = callback_mock.call_args[0]
        assert "Msg 1" in call_args[3]
        assert "Msg 5" in call_args[3]
        assert call_args[9] == 5

    asyncio.run(_test())


def test_handler_isolation():
    class BetterFakeUpdateChatUserTyping(UpdateChatUserTyping):
        def __init__(self, chat_id):
            super().__init__(chat_id=chat_id, from_id=None, action=SendMessageTypingAction())

    chat_id = _extract_typing_chat_id(BetterFakeUpdateChatUserTyping(chat_id=12345))
    assert chat_id == -12345  # Group chats are negative

    u_user = UpdateUserTyping(user_id=111, action=SendMessageTypingAction())
    assert _extract_typing_chat_id(u_user) == 111

    u_channel = UpdateChannelUserTyping(
        channel_id=222, from_id=None, action=SendMessageTypingAction(), top_msg_id=None
    )
    assert _extract_typing_chat_id(u_channel) == -100222

    class FakeUpdateCancel:
        action = SendMessageCancelAction()

    assert _extract_typing_chat_id(FakeUpdateCancel()) is None


def test_flush_all():
    async def _test():
        callback_mock = AsyncMock()
        batcher = _create_batcher(callback_mock)
        chat_1 = 111
        chat_2 = 222

        batcher.add_message(chat_id=chat_1, message_data={"text": "Hello 1"}, msg_id=1)
        batcher.add_message(chat_id=chat_2, message_data={"text": "Hello 2"}, msg_id=2)

        await batcher.flush_all()
        await asyncio.sleep(0.1)

        assert callback_mock.call_count == 2
        assert not batcher.batches

    asyncio.run(_test())


def test_reply_id_passthrough():
    async def _test():
        temp_dir = Path(tempfile.mkdtemp())
        try:
            outbox_dir = temp_dir / "outbox"
            mock_cm = MagicMock()
            mock_cm.allowed_user_id = 123456
            mock_cm.temp_dir = temp_dir / "temp"

            bridge = TelegramBridgeCore(
                config_manager=mock_cm,
                bridge_config={
                    "id": "test_bridge",
                    "name": "Test Bridge",
                    "bot_token": "123456:TEST_TOKEN",
                    "conversation_id": "test_conv",
                    "outbox_dir": str(outbox_dir),
                },
            )
            bridge.send_telegram_message = AsyncMock(return_value=True)
            bridge.forward_to_agent = AsyncMock(return_value=True)

            await bridge.on_watched_message_received(
                sender_name="Alex",
                sender_username="alex",
                sender_id=123,
                text="Incoming",
                chat_id=123,
                last_msg_id=999,
            )

            assert bridge._last_watched_msg_id[123] == 999

            reply_data = {"target": "userbot", "chat_id": 123, "options": ["Opt 1", "Opt 2"]}
            draft_id = "draft_123"
            reply_to_msg_id = reply_data.get("reply_to_message_id") or bridge._last_watched_msg_id.get(123)
            async with bridge._drafts_lock:
                bridge._pending_drafts[draft_id] = {
                    "target_user": "Alex",
                    "chat_id": 123,
                    "reply_to_message_id": reply_to_msg_id,
                    "text": "Opt 1",
                    "options": reply_data["options"],
                    "created_at": time.time(),
                }
            assert bridge._pending_drafts[draft_id]["reply_to_message_id"] == 999

            mock_config = MagicMock()
            watcher = UserbotWatcher(config_manager=mock_config)
            watcher.set_status("ACTIVE")
            watcher.client = AsyncMock()
            watcher.token_bucket = MagicMock()
            watcher.token_bucket.consume.return_value = True
            watcher.client.send_message.return_value = MagicMock(id=1000, chat=MagicMock(id=123))

            await watcher._send_user_message_async(target_user=123, text="Reply text", reply_to_message_id=999)
            watcher.client.send_message.assert_called_with(123, "Reply text", reply_to_message_id=999)
        finally:
            shutil.rmtree(temp_dir, ignore_errors=True)

    asyncio.run(_test())
