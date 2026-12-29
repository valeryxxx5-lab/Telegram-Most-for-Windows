"""Tests for v1.7.0 updater backup rotation (keep=1) and deterministic post-update notification routing."""

import asyncio
import os
import shutil
import sys
import tempfile
import threading
import time
import unittest
from pathlib import Path
from unittest.mock import AsyncMock, MagicMock

sys.path.insert(0, os.path.abspath(os.path.join(os.path.dirname(__file__), "..")))

from src.app_main import TelegramMostApplication
from src.bridge_core import BridgeStatus, TelegramBridgeCore
from src.config_manager import ConfigManager
from src.services.updater import AutoUpdateService


class TestV170UpdaterRoutingAndBackups(unittest.IsolatedAsyncioTestCase):
    def setUp(self):
        self.tmp_dir = Path(tempfile.mkdtemp(prefix="tm_v170_upd_"))
        self.install_dir = self.tmp_dir / "install"
        self.cfg_dir = self.tmp_dir / "config"
        self.install_dir.mkdir(parents=True, exist_ok=True)
        self.cfg_dir.mkdir(parents=True, exist_ok=True)

        self.cfg = ConfigManager(custom_base_dir=str(self.cfg_dir))
        self.cfg._config["allowed_user_id"] = 100200300
        self.cfg._config["bridges"] = [
            {
                "id": "alpha",
                "name": "Alpha",
                "enabled": True,
                "bot_token": "123456:ALPHA",
                "backend_type": "antigravity",
                "outbox_dir": str(self.tmp_dir / "out_alpha"),
            },
            {
                "id": "beta",
                "name": "Beta",
                "enabled": True,
                "bot_token": "123456:BETA",
                "backend_type": "hermes",
                "outbox_dir": str(self.tmp_dir / "out_beta"),
            },
        ]
        self.updater = AutoUpdateService(
            current_version="1.7.0",
            config_manager=self.cfg,
            install_dir=self.install_dir,
            temp_update_dir=self.tmp_dir / "temp_upd",
        )

    def tearDown(self):
        shutil.rmtree(self.tmp_dir, ignore_errors=True)

    def test_cleanup_old_backups_keeps_only_one_and_preserves_preferred(self):
        old1 = self.install_dir / "backup_v1.4.0"
        old2 = self.install_dir / "backup_v1.5.12"
        pref = self.install_dir / "backup_v1.6.7"
        other = self.install_dir / "assets"
        for d in (old1, old2, pref, other):
            d.mkdir(parents=True, exist_ok=True)
            (d / "f.txt").write_text(d.name, encoding="utf-8")

        now = time.time()
        os.utime(old1, (now - 300, now - 300))
        os.utime(pref, (now - 200, now - 200))
        os.utime(old2, (now - 10, now - 10))  # newer mtime than pref, but keep_version=1.6.7 must win

        removed = self.updater.cleanup_old_backups(keep=1, keep_version="1.6.7")
        self.assertEqual(set(removed), {"backup_v1.4.0", "backup_v1.5.12"})
        self.assertTrue(pref.exists())
        self.assertTrue(other.exists())
        self.assertFalse(old1.exists())
        self.assertFalse(old2.exists())

    def test_marker_roundtrip_and_cleanup_only_on_updated(self):
        old_b = self.install_dir / "backup_v1.5.0"
        cur_b = self.install_dir / "backup_v1.6.7"
        old_b.mkdir(parents=True)
        cur_b.mkdir(parents=True)

        # Rollback scenario: target 1.8.0 > current 1.7.0 -> must NOT delete old backups
        self.updater.current_version = "1.6.7"
        self.updater.write_post_update_marker(
            target_version="1.8.0",
            notify_chat_id=100200300,
            notify_bridge_id="beta",
            notify_thread_id=50020,
        )
        self.updater.current_version = "1.7.0"
        mk_rb = self.updater.consume_post_update_marker()
        self.assertEqual(mk_rb["status"], "rollback")
        self.assertEqual(mk_rb["bridge_id"], "beta")
        self.assertEqual(mk_rb["message_thread_id"], 50020)
        self.assertTrue(old_b.exists())
        self.assertTrue(cur_b.exists())

        # Success scenario: target 1.7.0 <= current 1.7.0 -> must prune backup_v1.5.0 and keep backup_v1.6.7
        self.updater.current_version = "1.6.7"
        self.updater.write_post_update_marker(
            target_version="1.7.0",
            notify_chat_id=100200300,
            notify_bridge_id="beta",
            notify_thread_id=50020,
        )
        self.updater.current_version = "1.7.0"
        mk_ok = self.updater.consume_post_update_marker()
        self.assertEqual(mk_ok["status"], "updated")
        self.assertEqual(mk_ok["bridge_id"], "beta")
        self.assertEqual(mk_ok["message_thread_id"], 50020)
        self.assertFalse(old_b.exists())
        self.assertTrue(cur_b.exists())

    def test_apply_update_vbs_rotates_backups_on_success(self):
        vbs_path = Path(__file__).resolve().parent.parent / "tools" / "apply_update.vbs"
        text = vbs_path.read_text(encoding="utf-8")
        self.assertIn("backup_v", text)
        self.assertIn("Removed old backup:", text)
        self.assertIn("If Not updateFailed Then", text)
        self.assertIn("keepBackupName", text)

    def _make_stub_app(self, bridges_dict):
        app = TelegramMostApplication.__new__(TelegramMostApplication)
        app.config_manager = self.cfg
        app.bridges = bridges_dict
        app.updater = self.updater
        app.tray = MagicMock()
        app._shutdown_event = threading.Event()
        return app

    async def test_get_primary_bridge_follows_config_order(self):
        loop = asyncio.get_running_loop()
        br_beta = MagicMock(bridge_id="beta", loop=loop, status=BridgeStatus.ACTIVE)
        br_alpha = MagicMock(bridge_id="alpha", loop=loop, status=BridgeStatus.ACTIVE)
        # Inserted in reverse order intentionally
        app = self._make_stub_app({"beta": br_beta, "alpha": br_alpha})
        self.assertIs(app._get_primary_bridge(require_active=True), br_alpha)

        # If alpha is not ACTIVE yet, require_active picks beta; require_active=False still picks alpha
        br_alpha.status = BridgeStatus.CONNECTING
        self.assertIs(app._get_primary_bridge(require_active=True), br_beta)
        self.assertIs(app._get_primary_bridge(require_active=False), br_alpha)

    async def test_post_update_notifier_targets_origin_bridge_and_thread(self):
        loop = asyncio.get_running_loop()
        sent = []

        def make_bridge(bid):
            br = MagicMock(bridge_id=bid, loop=loop, status=BridgeStatus.ACTIVE)
            br._thread_kw = lambda tid: {"message_thread_id": int(tid)} if tid else {}

            async def _send(chat_id, text, **kw):
                sent.append((bid, chat_id, text, kw))
                return True

            br.send_telegram_message = _send
            return br

        br_alpha = make_bridge("alpha")
        br_beta = make_bridge("beta")
        app = self._make_stub_app({"alpha": br_alpha, "beta": br_beta})

        self.updater.write_post_update_marker(
            target_version="1.7.0",
            notify_chat_id=100200300,
            notify_bridge_id="beta",
            notify_thread_id=50020,
        )
        app._start_post_update_notifier()
        for _ in range(40):
            if sent:
                break
            await asyncio.sleep(0.05)

        self.assertEqual(len(sent), 1)
        bid, cid, _txt, kw = sent[0]
        self.assertEqual(bid, "beta")
        self.assertEqual(cid, 100200300)
        self.assertEqual(kw.get("message_thread_id"), 50020)

    async def test_post_update_notifier_does_not_leak_thread_id_on_fallback(self):
        loop = asyncio.get_running_loop()
        sent = []

        br_alpha = MagicMock(bridge_id="alpha", loop=loop, status=BridgeStatus.ACTIVE)
        br_alpha._thread_kw = lambda tid: {"message_thread_id": int(tid)} if tid else {}

        async def _send(chat_id, text, **kw):
            sent.append(("alpha", chat_id, kw))
            return True

        br_alpha.send_telegram_message = _send
        app = self._make_stub_app({"alpha": br_alpha})

        # Origin bridge "deleted_bridge" no longer exists -> fallback to alpha WITHOUT foreign thread_id
        self.updater.write_post_update_marker(
            target_version="1.7.0",
            notify_chat_id=100200300,
            notify_bridge_id="deleted_bridge",
            notify_thread_id=99999,
        )
        app._start_post_update_notifier()
        for _ in range(40):
            if sent:
                break
            await asyncio.sleep(0.05)

        self.assertEqual(len(sent), 1)
        bid, cid, kw = sent[0]
        self.assertEqual(bid, "alpha")
        self.assertEqual(cid, 100200300)
        self.assertNotIn("message_thread_id", kw)

    async def test_upd_apply_passes_bridge_and_thread_to_updater(self):
        bc = self.cfg._config["bridges"][1]
        br = TelegramBridgeCore(self.cfg, bridge_config=bc)
        br.answer_callback_query = AsyncMock(return_value=True)
        br.edit_telegram_message = AsyncMock(return_value=True)
        br.edit_message_reply_markup = AsyncMock(return_value=True)
        br.send_telegram_message = AsyncMock(return_value=True)

        fake_updater = MagicMock()
        fake_info = MagicMock(version="1.7.1")
        fake_updater.get_cached_update.return_value = fake_info
        fake_updater.download_and_verify_async = AsyncMock(return_value=self.tmp_dir / "upd.zip")
        fake_updater.launch_installer_and_shutdown = MagicMock()
        br.app = MagicMock(updater=fake_updater)

        await br.handle_callback_query(
            {
                "id": "cb_upd",
                "from": {"id": 100200300},
                "message": {"message_id": 12, "message_thread_id": 50020, "chat": {"id": 100200300}},
                "data": "upd_apply:1.7.1",
            }
        )
        fake_updater.launch_installer_and_shutdown.assert_called_once()
        kw = fake_updater.launch_installer_and_shutdown.call_args.kwargs
        self.assertEqual(kw["notify_chat_id"], 100200300)
        self.assertEqual(kw["notify_bridge_id"], "beta")
        self.assertEqual(kw["notify_thread_id"], 50020)


if __name__ == "__main__":
    unittest.main()
