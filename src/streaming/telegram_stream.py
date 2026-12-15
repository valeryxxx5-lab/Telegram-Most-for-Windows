"""
Adaptive Token Streaming Session for Telegram Most v1.0.
Buffers tokens from AI agents and streams updates to Telegram using adaptive debounce
intervals (0.7s -> 1.2s -> 2.2s), automatic markdown code-fence balancing and continuity,
and safe message rollover at <= 3800 characters to strictly avoid Telegram FloodWait (429)
and Bad Request (400) entity errors.
"""

import re
import time
import asyncio
import logging
from typing import Optional, Callable, Awaitable, Tuple

logger = logging.getLogger("TelegramMost.Streaming")

_FENCE_RE = re.compile(r"```([a-zA-Z0-9_+-]*)")


class TelegramStreamSession:
    """Delivers streaming LLM tokens to Telegram with adaptive rate limits."""

    MAX_MESSAGE_LEN = 3800
    MIN_CHARS_DELTA = 120

    def __init__(
        self,
        chat_id: int,
        send_fn: Callable[[int, str], Awaitable[Optional[int]]],
        edit_fn: Callable[[int, int, str], Awaitable[Tuple[bool, Optional[int]]]],
    ):
        self.chat_id = chat_id
        self._send_fn = send_fn
        self._edit_fn = edit_fn
        self._buffer = ""
        self._last_sent_text = ""
        self._current_msg_id: Optional[int] = None
        self._edit_count = 0
        self._last_edit_ts = 0.0
        self._created_ts = time.monotonic()
        self._lock = asyncio.Lock()

    @staticmethod
    def _get_unclosed_fence_lang(text: str) -> Optional[str]:
        """Returns the code language identifier if there is an unclosed code block, else None."""
        matches = list(_FENCE_RE.finditer(text))
        if len(matches) % 2 != 0:
            return matches[-1].group(1)
        return None

    @classmethod
    def _balance_code_fences(cls, text: str) -> str:
        """Balances unclosed ``` markdown code fences for safe intermediate rendering."""
        if cls._get_unclosed_fence_lang(text) is not None:
            return text + "\n```"
        return text

    @staticmethod
    def _find_safe_split_index(text: str, limit: int = 3800) -> int:
        """Finds safe split position near limit, preferring newlines and avoiding cutting fences."""
        if len(text) <= limit:
            return len(text)

        # Look for newline in the trailing 400 chars window before limit
        window_start = max(0, limit - 400)
        slice_window = text[window_start:limit]
        last_nl = slice_window.rfind("\n")
        if last_nl != -1:
            split_pos = window_start + last_nl + 1
        else:
            split_pos = limit

        # Ensure split doesn't cut inside a sequence of backticks
        while split_pos > 0 and text[split_pos - 1] == '`':
            split_pos -= 1

        return split_pos if split_pos > 0 else limit

    def _current_interval(self) -> float:
        """Adaptive interval to prevent Telegram Flood Control (429 Too Many Requests)."""
        if self._edit_count < 3:
            return 0.7
        if self._edit_count < 10:
            return 1.2
        return 2.2

    async def push_chunk(self, chunk: str, is_final: bool = False) -> None:
        """Appends a new token chunk and flushes when adaptive thresholds are met."""
        async with self._lock:
            self._buffer += chunk

            # Rollover to a new message if buffer exceeds maximum allowed length
            while len(self._buffer) > self.MAX_MESSAGE_LEN:
                split_idx = self._find_safe_split_index(self._buffer, self.MAX_MESSAGE_LEN)
                head = self._buffer[:split_idx]
                remainder = self._buffer[split_idx:]

                unclosed_lang = self._get_unclosed_fence_lang(head)
                if unclosed_lang is not None:
                    head_to_send = head + "\n```"
                    # Reopen the exact same fence for continuous syntax highlighting
                    self._buffer = f"```{unclosed_lang}\n" + remainder
                else:
                    head_to_send = head
                    self._buffer = remainder

                await self._flush_frame(head_to_send, force=True)
                self._current_msg_id = None
                self._last_sent_text = ""
                self._edit_count = 0

            now = time.monotonic()
            delta_chars = len(self._buffer) - len(self._last_sent_text)
            is_new_msg = (self._current_msg_id is None)
            time_elapsed = (now - self._last_edit_ts) >= self._current_interval()
            should_flush = is_final or (
                delta_chars >= self.MIN_CHARS_DELTA and (is_new_msg or time_elapsed)
            )

            if should_flush and self._buffer.strip():
                suffix = "" if is_final else " ▍"
                rendered = self._balance_code_fences(self._buffer + suffix)
                await self._flush_frame(rendered, force=is_final)

    async def _flush_frame(self, text: str, force: bool = False) -> None:
        """Sends or updates the message frame in Telegram."""
        if text == self._last_sent_text and not force:
            return

        if self._current_msg_id is None:
            try:
                new_id = await self._send_fn(self.chat_id, text)
                if new_id is not None:
                    self._current_msg_id = new_id
                    self._last_sent_text = text
                    self._last_edit_ts = time.monotonic()
            except Exception as ex:
                logger.exception(f"Stream initial send failed: {ex}")
            return

        try:
            ok, retry_after = await self._edit_fn(self.chat_id, self._current_msg_id, text)
            if ok:
                self._last_sent_text = text
                self._edit_count += 1
                self._last_edit_ts = time.monotonic()
            elif retry_after:
                self._last_edit_ts = time.monotonic() + float(retry_after)
                # Guaranteed delivery for final chunk on 429
                if force and float(retry_after) <= 30.0:
                    logger.warning(f"Final chunk 429 rate limited, waiting {retry_after}s for retry...")
                    await asyncio.sleep(float(retry_after))
                    retry_ok, _ = await self._edit_fn(self.chat_id, self._current_msg_id, text)
                    if retry_ok:
                        self._last_sent_text = text
                        self._edit_count += 1
                        self._last_edit_ts = time.monotonic()
        except Exception as ex:
            logger.exception(f"Stream edit frame failed: {ex}")
