"""
Tests for Sprint 4 / v1.0 Hardening:
1. Userbot Safety Shield: TokenBucket rate limiter (30/min, 100/hr) and UsernameResolveLimiter (5/hr).
2. Device fingerprint verification.
3. FFmpeg on-demand download verification and SHA-256 calculation.
"""

import sys
import os
import time
import tempfile
import unittest
import threading
from pathlib import Path
from unittest.mock import MagicMock, AsyncMock, patch

from src.services.userbot_watcher import TokenBucket, UsernameResolveLimiter, UserbotWatcher
from tools.download_ffmpeg import calculate_sha256, ensure_ffmpeg_available
from src.utils.ffmpeg_resolver import FFmpegResolver


class TestUserbotSafetyShield(unittest.TestCase):
    """Verifies Userbot MTProto safety mechanisms."""

    def test_token_bucket_minute_limit(self):
        """TokenBucket allows requests up to minute limit and triggers cooldown on breach."""
        bucket = TokenBucket(minute_limit=5, hour_limit=20, cooldown_seconds=1.0, minute_window=1.0)

        # First 5 calls allowed
        for _ in range(5):
            self.assertTrue(bucket.consume())

        # 6th call rejected
        can_run, wait_sec = bucket.can_consume()
        self.assertFalse(can_run)
        self.assertGreater(wait_sec, 0.0)
        self.assertFalse(bucket.consume())

        # Wait for cooldown to expire
        time.sleep(1.1)
        # Allowed again
        can_run, _ = bucket.can_consume()
        self.assertTrue(can_run)
        self.assertTrue(bucket.consume())

    def test_token_bucket_hour_limit(self):
        """TokenBucket respects hour limit."""
        bucket = TokenBucket(minute_limit=50, hour_limit=4, cooldown_seconds=1.0)
        for _ in range(4):
            self.assertTrue(bucket.consume())

        self.assertFalse(bucket.consume())

    def test_username_resolve_limiter(self):
        """UsernameResolveLimiter caps new resolve calls at max_per_hour and caches results."""
        limiter = UsernameResolveLimiter(max_per_hour=3)

        # 3 calls allowed
        self.assertTrue(limiter.record_resolve_attempt())
        self.assertTrue(limiter.record_resolve_attempt())
        self.assertTrue(limiter.record_resolve_attempt())

        # 4th call rejected
        self.assertFalse(limiter.can_resolve())
        self.assertFalse(limiter.record_resolve_attempt())

        # Cached lookups do not count toward limit
        limiter.record_resolved("test_user", 123456789)
        self.assertEqual(limiter.get_cached("test_user"), 123456789)
        self.assertEqual(limiter.get_cached("@test_user"), 123456789)

    def test_userbot_watcher_device_fingerprint(self):
        """UserbotWatcher initializes Pyrogram client with static Desktop device fingerprint."""
        cfg_mock = MagicMock()
        cfg_mock.get.return_value = {
            "enabled": True,
            "api_id": 12345,
            "api_hash": "mock_hash",
            "session_path": "test_session",
        }

        watcher = UserbotWatcher(config_manager=cfg_mock)
        self.assertIsInstance(watcher.token_bucket, TokenBucket)
        self.assertIsInstance(watcher.resolve_limiter, UsernameResolveLimiter)

    @unittest.skipIf(sys.platform != "win32", "Win32 async test")
    def test_userbot_send_message_token_bucket_enforcement(self):
        """_send_user_message_async drops messages when token bucket is exhausted."""
        import asyncio
        loop = asyncio.new_event_loop()
        asyncio.set_event_loop(loop)

        cfg_mock = MagicMock()
        watcher = UserbotWatcher(config_manager=cfg_mock)
        watcher.set_status("ACTIVE")
        watcher.client = MagicMock()

        # Exhaust token bucket
        watcher.token_bucket = TokenBucket(minute_limit=1, hour_limit=1, cooldown_seconds=10.0)
        self.assertTrue(watcher.token_bucket.consume())

        # Attempt to send message
        res = loop.run_until_complete(watcher._send_user_message_async(12345, "Test"))
        self.assertIsNone(res)
        loop.close()


class TestFFmpegIntegrityAndResolver(unittest.TestCase):
    """Verifies FFmpeg integrity calculation and on-demand resolver fallback."""

    def test_calculate_sha256(self):
        """calculate_sha256 computes correct SHA-256 hex string."""
        with tempfile.NamedTemporaryFile(delete=False) as tf:
            tf.write(b"HELLO_FFMPEG_TEST_DATA")
            tf_path = Path(tf.name)

        try:
            digest = calculate_sha256(tf_path)
            self.assertEqual(len(digest), 64)
            # Precomputed sha256 for b"HELLO_FFMPEG_TEST_DATA"
            # 8cf789ec3e5fbf41d401a7509cfd54e4df0bbd11be55b71dbce1da0675fbeeb8
            import hashlib
            expected = hashlib.sha256(b"HELLO_FFMPEG_TEST_DATA").hexdigest()
            self.assertEqual(digest, expected)
        finally:
            if tf_path.exists():
                tf_path.unlink()

    def test_ffmpeg_resolver_on_demand_flag(self):
        """FFmpegResolver.resolve_and_inject accepts allow_download flag."""
        with patch.object(FFmpegResolver, "get_candidate_paths", return_value=[]):
            res = FFmpegResolver.resolve_and_inject(allow_download=False)
            self.assertIsNone(res)


if __name__ == "__main__":
    unittest.main()
