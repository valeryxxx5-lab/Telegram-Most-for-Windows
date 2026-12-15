import os
import sys
import unittest
import asyncio
from unittest.mock import patch, MagicMock, AsyncMock
from pathlib import Path
from tempfile import TemporaryDirectory
import logging

sys.path.insert(0, os.path.abspath(os.path.join(os.path.dirname(__file__), '..')))

from src.utils.message_splitter import split_telegram_message
from src.utils.dpapi_helper import protect_secret, unprotect_secret
from src.config_manager import ConfigManager
from src.bridge_core import TelegramBridgeCore, BridgeStatus
from src.app_main import TelegramMostApplication

class TestV042Hardening(unittest.TestCase):
    
    def test_message_splitter(self):
        """Test splitting a 10500 char message into 3 chunks < 4000 chars while preserving markdown blocks"""
        text = "A" * 10500
        chunks = split_telegram_message(text, 4000)
        self.assertEqual(len(chunks), 3)
        self.assertTrue(all(len(c) <= 4000 for c in chunks))
        
        # Test preserving code blocks
        code_block = "```python\nprint('hello')\n```"
        text_with_code = "A" * 3990 + code_block + "B" * 100
        chunks = split_telegram_message(text_with_code, 4000)
        self.assertTrue(any("```" in c for c in chunks))
        # Wait, if code block is cut, we should check if it gets closed and reopened
        
        text_cut_code = "A" * 3990 + "```\n" + "B" * 100 + "\n```"
        chunks = split_telegram_message(text_cut_code, 4000)
        
        self.assertTrue(chunks[0].endswith("```") or chunks[0].endswith("```\n") or chunks[1].startswith("```"))
        
    def test_dpapi(self):
        """Test DPAPI encryption and decryption"""
        secret = "my_secret_token"
        encrypted = protect_secret(secret)
        
        if sys.platform == "win32":
            self.assertTrue(encrypted.startswith("dpapi:"))
            self.assertNotEqual(encrypted, secret)
        else:
            self.assertEqual(encrypted, secret)
            
        decrypted = unprotect_secret(encrypted)
        self.assertEqual(decrypted, secret)
        
        # Test backward compatibility (plain text)
        self.assertEqual(unprotect_secret("plain_token"), "plain_token")

    def test_fail_closed_auth(self):
        """Test fail-closed authorization logic with allowed_user_id == 0"""
        with TemporaryDirectory() as temp_dir:
            cm = ConfigManager(custom_base_dir=temp_dir)
            cm.set("allowed_user_id", 0, auto_save=False)
            
            core = TelegramBridgeCore(cm)
            core._running = True
            
            async def run_test():
                core.set_status = MagicMock()
                # Simulate long polling iteration
                task = asyncio.create_task(core.long_polling_loop())
                await asyncio.sleep(0.1)
                core._running = False
                task.cancel()
                try:
                    await task
                except asyncio.CancelledError:
                    pass
                
                core.set_status.assert_called_with(BridgeStatus.ERROR, "Allowed User ID не настроен (0).")
                
            asyncio.run(run_test())
            
    def test_silent_drop_and_callback_auth(self):
        """Test silent drop for unauthorized users on messages and callbacks"""
        with TemporaryDirectory() as temp_dir:
            cm = ConfigManager(custom_base_dir=temp_dir)
            cm.set("allowed_user_id", 12345, auto_save=False)
            
            core = TelegramBridgeCore(cm)
            core.send_telegram_message = AsyncMock()
            core.handle_callback_query = AsyncMock()
            
            unauth_msg = {"message": {"chat": {"id": 111}, "from": {"id": 99999}, "text": "hello"}}
            unauth_cb = {"callback_query": {"from": {"id": 99999}, "data": "c_sw:refresh"}}
            auth_cb = {"callback_query": {"from": {"id": 12345}, "data": "c_sw:refresh"}}
            
            async def run_test():
                await core.process_update(unauth_msg)
                core.send_telegram_message.assert_not_called()  # Silent drop!
                
                await core.process_update(unauth_cb)
                core.handle_callback_query.assert_not_called()  # Silent drop for callback!
                
                await core.process_update(auth_cb)
                core.handle_callback_query.assert_called_once()
                
            asyncio.run(run_test())

    def test_log_rotation(self):
        """Test that RotatingFileHandler is used in app_main"""
        with TemporaryDirectory() as temp_dir:
            app = TelegramMostApplication(start_minimized=True, force_settings=False)
            app.config_manager.logs_dir = Path(temp_dir)
            
            logger = logging.getLogger("TelegramMost")
            try:
                app._setup_logging()
                has_rotating_handler = False
                for h in logger.handlers:
                    if isinstance(h, logging.handlers.RotatingFileHandler):
                        has_rotating_handler = True
                        self.assertEqual(h.maxBytes, 5 * 1024 * 1024)
                        self.assertEqual(h.backupCount, 3)
                        
                self.assertTrue(has_rotating_handler)
            finally:
                for h in list(logger.handlers):
                    h.close()
                    logger.removeHandler(h)

if __name__ == "__main__":
    unittest.main()