import asyncio
import tempfile
import threading
import shutil
import pytest
from pathlib import Path
from unittest.mock import AsyncMock, MagicMock, patch
from pyrogram.errors import FloodWait

from src.config_manager import ConfigManager
from src.services.userbot_watcher import UserbotWatcher
from src.bridge_core import TelegramBridgeCore


@pytest.fixture
def temp_config_dir():
    td = tempfile.mkdtemp(prefix="tmost_test_v122_")
    yield Path(td)
    shutil.rmtree(td, ignore_errors=True)


class MockChat:
    def __init__(self, chat_id, title=None, first_name=None, last_name=None, username=None, chat_type="user"):
        self.id = chat_id
        self.title = title
        self.first_name = first_name
        self.last_name = last_name
        self.username = username
        self.type = chat_type


class MockDialog:
    def __init__(self, chat):
        self.chat = chat


class AsyncIteratorWrapper:
    def __init__(self, items):
        self.items = items
        self.idx = 0

    def __aiter__(self):
        return self

    async def __anext__(self):
        if self.idx >= len(self.items):
            raise StopAsyncIteration
        item = self.items[self.idx]
        self.idx += 1
        return item


class TestV122AutoResolveTargets:
    def test_1_dialog_resolver_cascade_and_yo_normalization(self, temp_config_dir):
        """Tier 1 exact, Tier 2 word token, ё/е normalization, Tier 3 substring."""
        cm = ConfigManager(custom_base_dir=str(temp_config_dir))
        watcher = UserbotWatcher(config_manager=cm)

        snapshot = [
            {
                "chat_id": 101,
                "title": "",
                "first_name": "Елена",
                "last_name": "Смирнова",
                "full_name": "Елена Смирнова",
                "username": "elena_smirnova",
                "chat_type": "user",
            },
            {
                "chat_id": 102,
                "title": "",
                "first_name": "Артём",
                "last_name": "Соколов",
                "full_name": "Артём Соколов",
                "username": "artem_sok",
                "chat_type": "user",
            },
            {
                "chat_id": 103,
                "title": "Логистика Склад МПКО",
                "first_name": "",
                "last_name": "",
                "full_name": "Логистика Склад МПКО",
                "username": "mpko_logistics",
                "chat_type": "group",
            },
        ]

        # Tier 1: exact match
        res1 = watcher._match_dialogs_from_snapshot("Елена Смирнова", snapshot)
        assert len(res1) == 1
        assert res1[0]["chat_id"] == 101

        # Tier 2: word token match
        res2 = watcher._match_dialogs_from_snapshot("Елена", snapshot)
        assert len(res2) == 1
        assert res2[0]["chat_id"] == 101

        # ё -> е normalization
        res3 = watcher._match_dialogs_from_snapshot("артем", snapshot)
        assert len(res3) == 1
        assert res3[0]["chat_id"] == 102

        # Tier 3: substring
        res4 = watcher._match_dialogs_from_snapshot("МПКО", snapshot)
        assert len(res4) == 1
        assert res4[0]["chat_id"] == 103

    @pytest.mark.anyio
    async def test_2_startup_scan_and_config_enrichment_single_pass(self, temp_config_dir):
        """Startup scan_and_enrich_all_targets: 1 call to get_dialogs, enriches settings."""
        cm = ConfigManager(custom_base_dir=str(temp_config_dir))
        with cm._lock:
            cm._config.setdefault("watcher", {})["targets"] = []
            cm.save()

        cm.add_watched_target(name="Менеджер", username="", chat_type="user")
        cm.add_watched_target(name="Артём", username="", chat_type="user")

        watcher = UserbotWatcher(config_manager=cm)
        watcher.client = MagicMock()
        watcher.client.is_connected = True

        mock_dialogs = [
            MockDialog(MockChat(201, first_name="Елена", last_name="Смирнова", username="elena_smirnova")),
            MockDialog(MockChat(202, first_name="Артём", last_name="Соколов", username="artem_s")),
        ]

        get_dialogs_call_count = 0

        def mock_get_dialogs(limit=200):
            nonlocal get_dialogs_call_count
            get_dialogs_call_count += 1
            return AsyncIteratorWrapper(mock_dialogs)

        watcher.client.get_dialogs = mock_get_dialogs

        # Map rules to match
        def mock_match(name, snapshot):
            if name == "Менеджер":
                return [{"chat_id": 201, "username": "elena_smirnova", "full_name": "Елена Смирнова", "chat_type": "user"}]
            elif name == "Артём":
                return [{"chat_id": 202, "username": "artem_s", "full_name": "Артём Соколов", "chat_type": "user"}]
            return []

        watcher._match_dialogs_from_snapshot = mock_match

        await watcher.scan_and_enrich_all_targets()

        assert get_dialogs_call_count == 1  # Exactly single-pass!
        targets = cm.get_watched_targets()
        t_manager = next(t for t in targets if t.get("name") == "Менеджер")
        assert t_manager.get("chat_id") == 201
        assert t_manager.get("username") == "elena_smirnova"
        assert t_manager.get("resolved_name") == "Елена Смирнова"

    def test_3_on_the_fly_dynamic_binding_first_incoming_message(self, temp_config_dir):
        """On-the-fly dynamic binding on first incoming message."""
        cm = ConfigManager(custom_base_dir=str(temp_config_dir))
        with cm._lock:
            cm._config.setdefault("watcher", {})["targets"] = []
            cm.save()

        cm.add_watched_target(name="Елена Смирнова", username="", chat_type="user")

        # Verify chat_id is 0 initially
        targets = cm.get_watched_targets()
        assert targets[0].get("chat_id", 0) == 0

        # First incoming message arrives
        is_watched, target = cm.is_message_watched(
            chat_id=158923411,
            username="elena_smirnova",
            text="Привет, как дела?",
            sender_name="Елена Смирнова",
        )
        assert is_watched is True
        assert target.get("chat_id") == 158923411

        # Check persisted in settings.json
        reloaded_targets = cm.get_watched_targets()
        assert reloaded_targets[0].get("chat_id") == 158923411
        assert reloaded_targets[0].get("username") == "elena_smirnova"

        # Subsequent check matches by chat_id in O(1)
        is_w2, _ = cm.is_message_watched(chat_id=158923411, text="Второе сообщение")
        assert is_w2 is True

    @pytest.mark.anyio
    async def test_4_ambiguous_name_conflict_inline_resolution(self, temp_config_dir):
        """Ambiguous name conflict resolution with compact w_res callback."""
        cm = ConfigManager(custom_base_dir=str(temp_config_dir))
        with cm._lock:
            cm._config.setdefault("watcher", {})["targets"] = []
            cm.save()

        bridge = TelegramBridgeCore(config_manager=cm, bridge_config={"id": "test_b", "name": "Test Bridge"})
        bridge.send_telegram_message = AsyncMock(return_value=True)
        bridge.answer_callback_query = AsyncMock(return_value=True)

        watcher = UserbotWatcher(config_manager=cm)
        candidates = [
            {"chat_id": 111001, "username": "alex_ivanov", "full_name": "Алексей Иванов", "chat_type": "user"},
            {"chat_id": 111002, "username": "alex_petrov", "full_name": "Алексей Петров", "chat_type": "user"},
        ]
        watcher.resolve_from_bridge = MagicMock(return_value=candidates)
        bridge.userbot_watcher = watcher

        await bridge._add_and_autoresolve_watch_target(123456789, "Алексей", [])

        # Verify buttons were sent
        assert bridge.send_telegram_message.called
        call_args = bridge.send_telegram_message.call_args[1]
        markup = call_args.get("reply_markup", {})
        buttons = markup.get("inline_keyboard", [])
        assert len(buttons) == 3  # 2 candidates + cancel button

        cb_data = buttons[1][0]["callback_data"]  # Pick Alex Petrov (idx 1)
        assert cb_data.startswith("w_res:")
        assert len(cb_data.encode("utf-8")) <= 64  # <= 64 bytes Telegram limit!

        # Simulate user clicking callback
        await bridge.handle_callback_query({
            "id": "cb_1",
            "data": cb_data,
            "message": {"chat": {"id": 123456789}, "message_id": 42},
            "from": {"id": 123456789},
        })

        # Verify Alex Petrov was enriched into target
        t = next(t for t in cm.get_watched_targets() if t.get("name") == "Алексей")
        assert t.get("chat_id") == 111002
        assert t.get("username") == "alex_petrov"

    def test_5_cross_loop_and_thread_safety_stress(self, temp_config_dir):
        """Stress-test thread safety: concurrent enrich_target_metadata and is_message_watched."""
        cm = ConfigManager(custom_base_dir=str(temp_config_dir))
        cm.add_watched_target(name="СтрессКонтакт", username="", chat_type="user")

        errors = []

        def worker(thread_idx):
            try:
                for i in range(20):
                    cm.enrich_target_metadata(
                        target_id="СтрессКонтакт",
                        chat_id=1000 + thread_idx,
                        username=f"user_{thread_idx}_{i}",
                        full_name=f"Полное Имя {thread_idx}",
                    )
                    cm.is_message_watched(
                        chat_id=1000 + thread_idx,
                        username=f"user_{thread_idx}_{i}",
                        text="сообщение",
                    )
            except Exception as e:
                errors.append(e)

        threads = [threading.Thread(target=worker, args=(i,)) for i in range(10)]
        for t in threads:
            t.start()
        for t in threads:
            t.join()

        assert len(errors) == 0

    @pytest.mark.anyio
    async def test_6_resilience_on_floodwait_and_offline_client(self, temp_config_dir):
        """Resilience when get_dialogs raises FloodWait."""
        cm = ConfigManager(custom_base_dir=str(temp_config_dir))
        watcher = UserbotWatcher(config_manager=cm)
        watcher.client = MagicMock()
        watcher.client.is_connected = True

        async def raise_floodwait(limit=200):
            raise FloodWait(12)
            yield None

        watcher.client.get_dialogs = raise_floodwait

        # Should not raise exception
        dialogs = await watcher._collect_dialogs(limit=200)
        assert dialogs == []  # Handled safely without crash!
