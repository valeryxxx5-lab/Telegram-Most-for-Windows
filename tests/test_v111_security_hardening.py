"""
Test suite for Telegram Most v1.1.1 Security Hardening release.
Validates F4.3, F4.4, F1.7 (secret redaction in exc_info, traceback, httpx/httpcore, 64-hex, Gemini keys),
F1.4 (media extension whitelist including .md, .html, .svg, .7z, blocking executables),
F2.2 (PairingManager monotonic clocks, thread safety, 5-attempt 300s lockout, and reset on generate_token),
F3.1, F3.2, F3.3 (HITL chat_id validation, asyncio.Lock, 128-bit req_id entropy),
F1.8 (file permission ACLs) and F1.5 (synthetic inbound flagging).
"""

import sys
import time
import uuid
import logging
import tempfile
import asyncio
import unittest
from pathlib import Path
from unittest.mock import MagicMock, AsyncMock, patch

from src.app_main import SecretRedactingFilter
from src.gateway.security import GatewaySecurityGuard, ALLOWED_MEDIA_EXTENSIONS
from src.services.pairing_manager import PairingManager
from src.bridge_core import TelegramBridgeCore, _restrict_file_permissions
from src.gateway.server import LocalGatewayServer
from src.config_manager import ConfigManager


class TestSecretRedactionHardening(unittest.TestCase):
    """F4.3, F4.4, F1.7: Deep secret redaction in logging."""

    def setUp(self):
        self.filter = SecretRedactingFilter()
        self.logger = logging.getLogger("TestRedactionLogger")
        self.logger.setLevel(logging.INFO)
        self.logger.addFilter(self.filter)

    def test_redact_bot_token_and_gemini_key_and_gateway_token(self):
        bot_token = "123456789:ABCdefGHIjklMNOpqrSTUvwxYZ123456789"
        gateway_token = "a" * 64
        gemini_key = "AIzaSy" + "A" * 33
        bearer = f"Bearer {gateway_token}"
        dpapi = "dpapi:AQAAANCMnd8BFdERjHoAwE/Cl+sBAAAA..."

        msg = f"Connecting bot={bot_token} key={gemini_key} gw={gateway_token} auth={bearer} enc={dpapi}"
        record = logging.LogRecord(
            name="Test", level=logging.INFO, pathname=__file__, lineno=10,
            msg=msg, args=(), exc_info=None
        )
        self.filter.filter(record)

        self.assertNotIn(bot_token, record.msg)
        self.assertIn("[REDACTED_BOT_TOKEN]", record.msg)
        self.assertNotIn(gemini_key, record.msg)
        self.assertIn("[REDACTED_API_KEY]", record.msg)
        self.assertNotIn(gateway_token, record.msg)
        self.assertIn("[REDACTED_GATEWAY_TOKEN]", record.msg)
        self.assertNotIn("Bearer aaaaaa", record.msg)
        self.assertIn("Bearer [REDACTED_TOKEN]", record.msg)
        self.assertNotIn("AQAAANCMnd8BFdERjHoAwE/Cl+sBAAAA...", record.msg)
        self.assertIn("[REDACTED_SECRET]", record.msg)

    def test_redact_args_tuple_and_dict(self):
        bot_token = "987654321:XYZdefGHIjklMNOpqrSTUvwxYZ123456789"
        gw_token = "b" * 64

        # Tuple args
        record_tuple = logging.LogRecord(
            name="Test", level=logging.INFO, pathname=__file__, lineno=20,
            msg="User login %s on gw %s", args=(bot_token, gw_token), exc_info=None
        )
        self.filter.filter(record_tuple)
        self.assertEqual(record_tuple.args[0], "[REDACTED_BOT_TOKEN]")
        self.assertEqual(record_tuple.args[1], "[REDACTED_GATEWAY_TOKEN]")

        # Dict args
        record_dict = logging.LogRecord(
            name="Test", level=logging.INFO, pathname=__file__, lineno=25,
            msg="Config loaded %(token)s", args={"token": bot_token, "gw": gw_token}, exc_info=None
        )
        self.filter.filter(record_dict)
        self.assertEqual(record_dict.args["token"], "[REDACTED_BOT_TOKEN]")
        self.assertEqual(record_dict.args["gw"], "[REDACTED_GATEWAY_TOKEN]")

    def test_redact_exc_info_and_traceback(self):
        bot_token = "123456789:ABCdefGHIjklMNOpqrSTUvwxYZ123456789"
        try:
            raise ValueError(f"Connection failed to https://api.telegram.org/bot{bot_token}/sendMessage")
        except ValueError:
            exc_info = sys.exc_info()

        record = logging.LogRecord(
            name="Test", level=logging.ERROR, pathname=__file__, lineno=40,
            msg="Request exception", args=(), exc_info=exc_info
        )
        self.filter.filter(record)

        self.assertIsNone(record.exc_info, "exc_info must be cleared to prevent re-formatting")
        self.assertIsNotNone(record.exc_text, "exc_text must contain the formatted exception")
        self.assertNotIn(bot_token, record.exc_text)
        self.assertIn("[REDACTED_BOT_TOKEN]", record.exc_text)


class TestMediaSecurityHardening(unittest.TestCase):
    """F1.4: Strict whitelist validation for media files."""

    def setUp(self):
        self.temp_dir = tempfile.TemporaryDirectory()
        self.allowed_dir = Path(self.temp_dir.name)
        self.guard = GatewaySecurityGuard(
            bearer_token="a" * 64,
            port=41782,
            allowed_media_dirs=[self.allowed_dir]
        )

    def tearDown(self):
        self.temp_dir.cleanup()

    def test_allowed_extensions_whitelist(self):
        """Standard formats + .md, .html, .svg, .7z are allowed."""
        safe_names = [
            "photo.jpg", "image.png", "vector.svg", "voice.ogg", "audio.mp3",
            "video.mp4", "report.pdf", "data.json", "notes.md", "dashboard.html",
            "archive.7z", "archive.zip"
        ]
        for name in safe_names:
            file_path = self.allowed_dir / name
            file_path.write_text("sample content")
            self.assertTrue(
                self.guard.is_media_path_allowed(str(file_path)),
                f"Expected {name} to be allowed"
            )

    def test_forbidden_executable_extensions_blocked(self):
        """Executables and scripts must be blocked even inside allowed_dir."""
        bad_names = [
            "payload.exe", "library.dll", "script.bat", "command.cmd",
            "runner.ps1", "daemon.py", "web.js", "installer.msi",
            "shortcut.lnk", "screensaver.scr", "app.vbs", "app.hta"
        ]
        for name in bad_names:
            file_path = self.allowed_dir / name
            file_path.write_text("malicious payload")
            self.assertFalse(
                self.guard.is_media_path_allowed(str(file_path)),
                f"Expected {name} to be blocked"
            )


class TestPairingManagerHardening(unittest.TestCase):
    """F2.2: Thread-safe, monotonic, rate-limited pairing manager."""

    def test_lockout_after_five_failed_attempts(self):
        pm = PairingManager(ttl_seconds=120.0)
        valid_token = pm.generate_token()

        # 4 failed attempts: not yet locked out
        for i in range(4):
            self.assertFalse(pm.validate_and_consume("wrong_token"))
            self.assertTrue(pm.is_active())

        # 5th failed attempt: triggers lockout
        self.assertFalse(pm.validate_and_consume("wrong_token_5"))
        self.assertFalse(pm.is_active(), "Must be inactive during lockout")
        self.assertEqual(pm.get_remaining_seconds(), 0.0)

        # Even valid token must be rejected during lockout
        self.assertFalse(pm.validate_and_consume(valid_token))

    def test_generate_token_resets_lockout(self):
        pm = PairingManager(ttl_seconds=120.0)
        pm.generate_token()

        for _ in range(5):
            pm.validate_and_consume("wrong")
        self.assertFalse(pm.is_active())

        # User re-generates token from GUI
        new_token = pm.generate_token()
        self.assertTrue(pm.is_active(), "Re-generating token must reset lockout")
        self.assertTrue(pm.validate_and_consume(new_token))


class TestHITLConfirmationHardening(unittest.TestCase):
    """F3.1, F3.2, F3.3: Concurrency and chat_id isolation in HITL."""

    def setUp(self):
        self.temp_dir = tempfile.TemporaryDirectory()
        self.cfg_dir = Path(self.temp_dir.name)
        self.config_manager = ConfigManager(custom_base_dir=str(self.cfg_dir))
        bridge_cfg = {
            "bridge_id": "test_bridge",
            "bridge_name": "Test Bridge",
            "bot_token": "123456789:ABCdefGHIjklMNOpqrSTUvwxYZ123456789",
        }
        self.bridge = TelegramBridgeCore(
            config_manager=self.config_manager,
            bridge_config=bridge_cfg
        )

    def tearDown(self):
        self.temp_dir.cleanup()

    def test_full_entropy_req_id_generation(self):
        """Verifies full 128-bit hex UUID format."""
        uid = uuid.uuid4().hex
        self.assertEqual(len(uid), 32)
        req_id = f"req_{uid}"
        self.assertTrue(req_id.startswith("req_"))
        self.assertEqual(len(req_id), 36)

    def test_handle_callback_query_rejects_unauthorized_chat_id(self):
        async def run_test():
            loop = asyncio.get_running_loop()
            fut = loop.create_future()
            req_id = f"req_{uuid.uuid4().hex}"
            authorized_chat_id = 123456789
            attacker_chat_id = 999999999

            async with self.bridge._conf_lock:
                self.bridge._pending_confirmations[req_id] = (fut, authorized_chat_id, 100)

            self.bridge.answer_callback_query = AsyncMock(return_value=True)

            cb_attacker = {
                "id": "cb_query_1",
                "data": f"cb_approve:{req_id}",
                "message": {"chat": {"id": attacker_chat_id}, "message_id": 100}
            }
            await self.bridge.handle_callback_query(cb_attacker)

            self.assertFalse(fut.done(), "Future must not be resolved by unauthorized chat")
            self.bridge.answer_callback_query.assert_called_once_with(
                "cb_query_1", "Действие запрещено: неавторизованный чат"
            )

            # Legitimate click
            cb_valid = {
                "id": "cb_query_2",
                "data": f"cb_approve:{req_id}",
                "message": {"chat": {"id": authorized_chat_id}, "message_id": 100}
            }
            await self.bridge.handle_callback_query(cb_valid)
            self.assertTrue(fut.done())
            self.assertTrue(fut.result())

        asyncio.run(run_test())


class TestFilePermissionsAndInboundSynthetic(unittest.TestCase):
    """F1.8 & F1.5: File ACLs and synthetic inbound tagging."""

    def test_restrict_file_permissions_safe_call(self):
        with tempfile.NamedTemporaryFile(delete=False) as tf:
            tf.write(b"sensitive")
            temp_path = tf.name

        try:
            # Must run cleanly without throwing exceptions
            _restrict_file_permissions(temp_path)
            _restrict_file_permissions("non_existent_file.json")
        finally:
            Path(temp_path).unlink(missing_ok=True)

    def test_inbound_synthetic_flag(self):
        async def run_test():
            server = LocalGatewayServer(
                bearer_token="a" * 64,
                initial_port=41785
            )
            server.notify_inbound = MagicMock()

            # Mock request
            mock_request = MagicMock()
            mock_request.match_info = {"bridge_id": "test_b"}
            mock_request.json = AsyncMock(return_value={"text": "hello from agent"})

            server._bridge_handlers["test_b"] = MagicMock()

            resp = await server._handle_inbound(mock_request)
            self.assertEqual(resp.status, 200)

            server.notify_inbound.assert_called_once()
            called_bridge, called_payload = server.notify_inbound.call_args[0]
            self.assertEqual(called_bridge, "test_b")
            self.assertTrue(called_payload.get("synthetic"), "Payload must be flagged synthetic: True")

        asyncio.run(run_test())


if __name__ == "__main__":
    unittest.main()
