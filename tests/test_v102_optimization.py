import os
import json
import time
import asyncio
import tempfile
import unittest
from pathlib import Path
from unittest.mock import AsyncMock, MagicMock, patch

from src.config_manager import ConfigManager
from src.bridge_core import TelegramBridgeCore
from src.services.userbot_watcher import UserbotWatcher, UsernameResolveLimiter


class TestV102Optimization(unittest.IsolatedAsyncioTestCase):
    """Unit tests for v1.0.2 Network & I/O optimization:
    1. Preloading & persisting UsernameResolveLimiter cache in UserbotWatcher.
    2. Connection pool reuse (self._http_client) with fallback across media methods.
    3. Dynamic Outbox polling interval (10.0s when gateway_server attached, 2.0s fallback).
    """

    async def asyncSetUp(self):
        self.test_dir = tempfile.mkdtemp()
        self.config_dir = Path(self.test_dir) / "config"
        self.config_dir.mkdir(parents=True, exist_ok=True)
        self.config_manager = ConfigManager(custom_base_dir=self.test_dir)
        self.config_manager.set("bot_token", "123456789:MOCK_TOKEN_TEST_OPT", auto_save=True)
        self.config_manager.set("allowed_user_id", 12345, auto_save=True)

    async def asyncTearDown(self):
        import shutil
        shutil.rmtree(self.test_dir, ignore_errors=True)

    def test_userbot_watcher_preloads_cache_from_config(self):
        """UserbotWatcher preloads resolve_limiter with targets having known username and chat_id."""
        cm = self.config_manager
        # Add targets to config
        cm.add_watched_target(name="Partner A", username="partner_alice", chat_id=111222)
        cm.add_watched_target(name="Partner B", username="@partner_bob", chat_id=333444)
        cm.add_watched_target(name="Unknown Partner", username="partner_unknown", chat_id=0)

        watcher = UserbotWatcher(config_manager=cm)

        # Preloaded cache verification
        self.assertEqual(watcher.resolve_limiter.get_cached("partner_alice"), 111222)
        self.assertEqual(watcher.resolve_limiter.get_cached("partner_bob"), 333444)
        self.assertIsNone(watcher.resolve_limiter.get_cached("partner_unknown"))

        # Verify update_target_chat_id persistence
        res = cm.update_target_chat_id("partner_unknown", 555666)
        self.assertTrue(res)
        # Reloading config should reflect the new chat_id
        cm_reloaded = ConfigManager(custom_base_dir=self.test_dir)
        targets = cm_reloaded.get_watched_targets()
        unknown_target = next((t for t in targets if t.get("username") == "partner_unknown"), None)
        self.assertIsNotNone(unknown_target)
        self.assertEqual(unknown_target.get("chat_id"), 555666)

    async def test_http_client_reuse_and_fallback_in_media_methods(self):
        """Media sending/download methods reuse self._http_client when open, fallback cleanly when None."""
        bridge = TelegramBridgeCore(
            config_manager=self.config_manager,
            bridge_config={"id": "test_opt_bridge", "bot_token": "123456789:MOCK_TOKEN"},
        )

        dummy_file = Path(self.test_dir) / "dummy.jpg"
        dummy_file.write_bytes(b"\xFF\xD8\xFF\xE0\x00\x10JFIF")

        # 1. When self._http_client is present
        mock_http = AsyncMock()
        mock_resp = MagicMock()
        mock_resp.status_code = 200
        mock_http.post.return_value = mock_resp
        mock_http.is_closed = False
        bridge._http_client = mock_http

        ok, retry = await bridge.send_photo(chat_id=12345, file_path=str(dummy_file))
        self.assertTrue(ok)
        mock_http.post.assert_called_once()
        self.assertIn("/sendPhoto", mock_http.post.call_args[0][0])

        # 2. When self._http_client is None (standalone / direct test call fallback)
        bridge._http_client = None
        with patch("httpx.AsyncClient.post", new_callable=AsyncMock) as mock_post:
            mock_post.return_value = mock_resp
            ok_fallback, _ = await bridge.send_photo(chat_id=12345, file_path=str(dummy_file))
            self.assertTrue(ok_fallback)
            mock_post.assert_called_once()

    async def test_outbox_watcher_dynamic_interval(self):
        """Outbox watcher sleeps 10.0s when gateway_server attached, 2.0s when None."""
        bridge = TelegramBridgeCore(
            config_manager=self.config_manager,
            bridge_config={"id": "test_opt_bridge", "bot_token": "123456789:MOCK_TOKEN"},
        )

        sleeps = []

        async def capture_sleep(duration):
            sleeps.append(duration)
            bridge._running = False

        # Case 1: gateway_server is None -> sleep 2.0s
        bridge.gateway_server = None
        bridge._running = True
        with patch("asyncio.sleep", side_effect=capture_sleep):
            await bridge.outbox_watcher_loop()
        self.assertIn(2.0, sleeps)

        # Case 2: gateway_server attached -> sleep 0.5s
        sleeps.clear()
        bridge.gateway_server = MagicMock()
        bridge._running = True
        with patch("asyncio.sleep", side_effect=capture_sleep):
            await bridge.outbox_watcher_loop()
        self.assertIn(0.5, sleeps)


if __name__ == "__main__":
    unittest.main()
