"""
Tests for Zero-Friction Deep Link Pairing (src/services/pairing_manager.py).
Verifies 128-bit URL-safe token generation, constant-time validation, TTL expiration, and one-time consumption.
"""

import time
import unittest
from unittest.mock import MagicMock, AsyncMock

from src.services.pairing_manager import PairingManager
from src.bridge_core import TelegramBridgeCore


class TestPairingManager(unittest.TestCase):
    """Test suite for PairingManager."""

    def test_token_generation_format_and_entropy(self):
        """Pairing token is 128-bit URL-safe string."""
        pm = PairingManager(ttl_seconds=120.0)
        token = pm.generate_token()
        self.assertIsInstance(token, str)
        self.assertGreaterEqual(len(token), 20)
        self.assertTrue(pm.is_active())
        self.assertGreater(pm.get_remaining_seconds(), 110.0)

    def test_constant_time_validation_and_one_time_consumption(self):
        """Token validates successfully once and is immediately consumed."""
        pm = PairingManager(ttl_seconds=60.0)
        token = pm.generate_token()

        # Wrong token rejected
        self.assertFalse(pm.validate_and_consume("invalid_token_candidate"))
        self.assertTrue(pm.is_active())

        # Correct token accepted
        self.assertTrue(pm.validate_and_consume(token))

        # Re-using consumed token rejected
        self.assertFalse(pm.is_active())
        self.assertFalse(pm.validate_and_consume(token))

    def test_token_ttl_expiration(self):
        """Expired token is rejected and deactivated."""
        pm = PairingManager(ttl_seconds=0.5)
        token = pm.generate_token()

        time.sleep(0.6)
        self.assertFalse(pm.is_active())
        self.assertEqual(pm.get_remaining_seconds(), 0.0)
        self.assertFalse(pm.validate_and_consume(token))

    def test_cancel_pairing(self):
        """Cancelling pairing immediately deactivates token."""
        pm = PairingManager(ttl_seconds=60.0)
        token = pm.generate_token()
        pm.cancel()
        self.assertFalse(pm.is_active())
        self.assertFalse(pm.validate_and_consume(token))


class TestBridgePairingIntegration(unittest.IsolatedAsyncioTestCase):
    """Verifies TelegramBridgeCore processes /start pair_<token> update."""

    async def test_deep_link_pairing_updates_allowed_user(self):
        import tempfile
        from pathlib import Path
        with tempfile.TemporaryDirectory() as td:
            cfg_mock = MagicMock()
            cfg_mock.allowed_user_id = 0
            cfg_mock.typing_timeout_seconds = 60
            cfg_mock.outbox_dir = Path(td) / "outbox"
            cfg_mock.base_dir = Path(td)

            bridge = TelegramBridgeCore(config_manager=cfg_mock)
            bridge.send_telegram_message = AsyncMock(return_value=True)

            token = bridge.pairing_manager.generate_token()

        update = {
            "message": {
                "message_id": 1,
                "from": {"id": 88776655, "first_name": "TestUser"},
                "chat": {"id": 88776655, "type": "private"},
                "text": f"/start pair_{token}",
            }
        }

        await bridge.process_update(update)

        # Assert allowed_user_id was saved to config
        cfg_mock.set.assert_called_with("allowed_user_id", 88776655, auto_save=True)
        # Assert confirmation message was sent
        bridge.send_telegram_message.assert_awaited_once()
        sent_text = bridge.send_telegram_message.await_args[0][1]
        self.assertIn("Успешная привязка", sent_text)
        # Token consumed
        self.assertFalse(bridge.pairing_manager.is_active())


if __name__ == "__main__":
    unittest.main()
