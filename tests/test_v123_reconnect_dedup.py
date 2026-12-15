import pytest
import asyncio
from unittest.mock import MagicMock
from collections import deque
from pyrogram import Client, filters
from src.services.userbot_watcher import UserbotWatcher

def test_deduplication_buffer():
    cm = MagicMock()
    watcher = UserbotWatcher(config_manager=cm)
    assert hasattr(watcher, "_seen_messages")
    assert isinstance(watcher._seen_messages, deque)
    assert watcher._seen_messages.maxlen == 500

@pytest.mark.anyio
async def test_dispatcher_handlers_preserved_across_reconnects():
    client = Client("test_sess", api_id=123, api_hash="0123456789abcdef0123456789abcdef", in_memory=True)
    
    async def dummy_message_handler(c, m): pass
    async def dummy_disconnect_handler(c): pass

    async def register():
        if hasattr(client, "dispatcher") and hasattr(client.dispatcher, "groups"):
            client.dispatcher.groups.clear()
        client.on_message(filters.incoming & ~filters.me & ~filters.bot)(dummy_message_handler)
        client.on_disconnect()(dummy_disconnect_handler)
        await asyncio.sleep(0.01)

    # 1. First connect
    await register()
    assert len(client.dispatcher.groups.get(0, [])) == 1
    assert client.disconnect_handler == dummy_disconnect_handler

    # 2. Network disconnect occurs -> stop() wipes groups
    await client.dispatcher.stop()
    assert len(client.dispatcher.groups) == 0

    # 3. Watchdog reconnects -> register() restores handlers cleanly
    await register()
    await client.dispatcher.start()
    assert len(client.dispatcher.groups.get(0, [])) == 1
    assert client.disconnect_handler == dummy_disconnect_handler

    # 4. Multiple reconnect retries do NOT cause duplicate handlers
    await register()
    await register()
    assert len(client.dispatcher.groups.get(0, [])) == 1

if __name__ == "__main__":
    pytest.main([__file__, "-v"])
