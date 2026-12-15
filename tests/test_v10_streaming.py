"""
Unit tests for Telegram Most v1.0 Sprint 2:
- TelegramStreamSession (adaptive debounce, code-fence balancing, rollover, fence continuity, 429 backoff)
"""

import sys
import unittest
import asyncio
from pathlib import Path
from typing import List, Tuple, Optional

sys.path.insert(0, str(Path(__file__).resolve().parent.parent))

from src.streaming.telegram_stream import TelegramStreamSession


class TestTelegramStreamSession(unittest.IsolatedAsyncioTestCase):
    """Test suite for TelegramStreamSession."""

    def setUp(self):
        self.sent_messages: List[Tuple[int, str]] = []
        self.edited_messages: List[Tuple[int, int, str]] = []
        self.msg_counter = 100
        self.edit_fail_retry_after: Optional[int] = None
        self.edit_attempt_count = 0

    async def mock_send(self, chat_id: int, text: str) -> Optional[int]:
        self.msg_counter += 1
        self.sent_messages.append((chat_id, text))
        return self.msg_counter

    async def mock_edit(self, chat_id: int, msg_id: int, text: str) -> Tuple[bool, Optional[int]]:
        self.edit_attempt_count += 1
        if self.edit_fail_retry_after is not None:
            retry = self.edit_fail_retry_after
            self.edit_fail_retry_after = None
            return False, retry
        self.edited_messages.append((chat_id, msg_id, text))
        return True, None

    def test_balance_code_fences(self):
        """Unclosed triple backticks must have closing backticks appended."""
        open_code = "Here is Python:\n```python\nprint('hello')"
        balanced = TelegramStreamSession._balance_code_fences(open_code)
        self.assertTrue(balanced.endswith("\n```"))
        self.assertEqual(balanced.count("```"), 2)

        closed_code = "```python\nprint(1)\n```"
        self.assertEqual(TelegramStreamSession._balance_code_fences(closed_code), closed_code)

    def test_get_unclosed_fence_lang(self):
        """Identifies language tag in unclosed code fence."""
        self.assertIsNone(TelegramStreamSession._get_unclosed_fence_lang("No code here"))
        self.assertIsNone(TelegramStreamSession._get_unclosed_fence_lang("```python\nprint(1)\n```"))
        self.assertEqual(TelegramStreamSession._get_unclosed_fence_lang("```bash\nls -la"), "bash")
        self.assertEqual(TelegramStreamSession._get_unclosed_fence_lang("```\nsome code"), "")

    def test_safe_split_index(self):
        """Ensures safe split index respects newlines and avoids cutting backticks."""
        text = ("line\n" * 1000) + "```python\ncode"
        split_idx = TelegramStreamSession._find_safe_split_index(text, limit=3800)
        self.assertLessEqual(split_idx, 3800)
        self.assertEqual(text[split_idx - 1], "\n")

    async def test_initial_send_and_final_flush(self):
        """Streaming session creates an initial message and finalizes cleanly without cursor."""
        session = TelegramStreamSession(
            chat_id=111,
            send_fn=self.mock_send,
            edit_fn=self.mock_edit,
        )

        # Push first chunk that meets min chars delta
        first_chunk = "A" * 150
        await session.push_chunk(first_chunk, is_final=False)

        self.assertEqual(len(self.sent_messages), 1)
        self.assertEqual(self.sent_messages[0][0], 111)
        self.assertIn(" ▍", self.sent_messages[0][1])

        # Push final chunk
        await session.push_chunk(" done.", is_final=True)
        self.assertEqual(len(self.edited_messages), 1)
        # Final message must not have cursor
        self.assertFalse(self.edited_messages[0][2].endswith(" ▍"))
        self.assertIn("done.", self.edited_messages[0][2])

    async def test_adaptive_interval_progression(self):
        """Interval scales from 0.7s to 1.2s to 2.2s as edits accumulate."""
        session = TelegramStreamSession(
            chat_id=222,
            send_fn=self.mock_send,
            edit_fn=self.mock_edit,
        )

        session._edit_count = 0
        self.assertEqual(session._current_interval(), 0.7)

        session._edit_count = 5
        self.assertEqual(session._current_interval(), 1.2)

        session._edit_count = 12
        self.assertEqual(session._current_interval(), 2.2)

    async def test_message_rollover_with_fence_continuity(self):
        """When a code fence crosses 3800 chars, it closes cleanly on chunk 1 and reopens on chunk 2."""
        session = TelegramStreamSession(
            chat_id=333,
            send_fn=self.mock_send,
            edit_fn=self.mock_edit,
        )

        # Generate a code block exceeding 3800 characters
        code_body = "x = 1\n" * 700
        stream_input = f"```python\n{code_body}print('done')\n```"
        await session.push_chunk(stream_input, is_final=False)

        # Must have sent first part (message 1) and reopened in message 2
        self.assertEqual(len(self.sent_messages), 2)

        msg1 = self.sent_messages[0][1]
        self.assertTrue(msg1.startswith("```python\n"))
        self.assertTrue(msg1.endswith("\n```"))
        # Fences in msg1 must be balanced
        self.assertEqual(msg1.count("```"), 2)

        msg2 = self.sent_messages[1][1]
        # msg2 must reopen with ```python
        self.assertTrue(msg2.startswith("```python\n"))

    async def test_flood_wait_backoff_handling(self):
        """429 Too Many Requests sets backoff delay on session."""
        session = TelegramStreamSession(
            chat_id=444,
            send_fn=self.mock_send,
            edit_fn=self.mock_edit,
        )

        # Initial message
        await session.push_chunk("First frame content " * 10, is_final=False)
        self.assertEqual(len(self.sent_messages), 1)

        # Configure mock_edit to fail with retry_after = 5s
        self.edit_fail_retry_after = 5
        session._last_edit_ts = 0.0  # Force should_flush

        await session.push_chunk("More content that triggers edit " * 10, is_final=False)
        # Edit was attempted, failed, and retry timestamp was set in future
        self.assertGreater(session._last_edit_ts, 0.0)

    async def test_final_frame_retry_on_429(self):
        """Final chunk waits and retries edit when encountering 429."""
        session = TelegramStreamSession(
            chat_id=555,
            send_fn=self.mock_send,
            edit_fn=self.mock_edit,
        )

        await session.push_chunk("Hello initial message " * 10, is_final=False)
        self.assertEqual(len(self.sent_messages), 1)

        # Fail first edit with retry_after = 0.05 seconds
        self.edit_fail_retry_after = 0.05
        await session.push_chunk(" Final answer.", is_final=True)

        # Both attempts happened, and final message was delivered
        self.assertEqual(self.edit_attempt_count, 2)
        self.assertEqual(len(self.edited_messages), 1)
        self.assertIn("Final answer.", self.edited_messages[0][2])


if __name__ == "__main__":
    unittest.main()
