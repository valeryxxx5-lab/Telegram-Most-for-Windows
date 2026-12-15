"""
Cryptographic One-Time Pairing Manager for Zero-Friction Onboarding (v1.2.0 Hardened).
Generates and validates 128-bit URL-safe pairing tokens with 120-second TTL
for Telegram Deep Link pairing (https://t.me/<bot>?start=pair_<token>).
Includes thread-safety, monotonic clocks, and brute-force lockout protection.
"""

import time
import secrets
import hmac
import logging
import threading
from typing import Optional

logger = logging.getLogger("TelegramMost.PairingManager")


class PairingManager:
    """Manages secure pairing token lifecycle and constant-time validation with rate-limiting."""

    def __init__(self, ttl_seconds: float = 120.0):
        self.ttl_seconds = ttl_seconds
        self._lock = threading.Lock()
        self._active_token: Optional[str] = None
        self._created_at: float = 0.0
        self._failed_attempts: int = 0
        self._lockout_until: float = 0.0

    def generate_token(self) -> str:
        """Generates a secure 128-bit URL-safe pairing token and resets failure state."""
        with self._lock:
            self._active_token = secrets.token_urlsafe(16)
            self._created_at = time.monotonic()
            self._failed_attempts = 0
            self._lockout_until = 0.0
            logger.info("Generated pairing token with %ss TTL.", self.ttl_seconds)
            return self._active_token

    def validate_and_consume(self, candidate_token: str) -> bool:
        """Validates token using constant-time comparison, enforces lockout, and consumes on success."""
        with self._lock:
            now = time.monotonic()
            if now < self._lockout_until:
                logger.warning("Pairing attempt rejected: lockout active due to excessive failed attempts.")
                return False

            if not self._active_token or not candidate_token:
                return False

            if now - self._created_at > self.ttl_seconds:
                logger.warning("Pairing attempt rejected: token has expired.")
                self._active_token = None
                return False

            is_valid = hmac.compare_digest(candidate_token.strip(), self._active_token)
            if is_valid:
                logger.info("Pairing token successfully validated and consumed.")
                self._active_token = None
                self._failed_attempts = 0
                self._lockout_until = 0.0
                return True

            self._failed_attempts += 1
            if self._failed_attempts >= 5:
                self._lockout_until = now + 300.0
                logger.warning("SecurityWarning: pairing lockout active for 300s after 5 failed attempts.")
            else:
                logger.warning("Pairing attempt rejected: invalid token (%d/5).", self._failed_attempts)
            return False

    def is_active(self) -> bool:
        """Returns True if a pairing token is currently active, unexpired, and not locked out."""
        with self._lock:
            now = time.monotonic()
            if now < self._lockout_until:
                return False
            return self._active_token is not None and (now - self._created_at <= self.ttl_seconds)

    def get_remaining_seconds(self) -> float:
        """Returns remaining TTL seconds for the active token."""
        with self._lock:
            now = time.monotonic()
            if now < self._lockout_until or self._active_token is None:
                return 0.0
            elapsed = now - self._created_at
            if elapsed > self.ttl_seconds:
                return 0.0
            return max(0.0, self.ttl_seconds - elapsed)

    def cancel(self) -> None:
        """Cancels any active pairing token and resets lockout."""
        with self._lock:
            self._active_token = None
            self._created_at = 0.0
            self._failed_attempts = 0
            self._lockout_until = 0.0
