"""
Streaming package for Telegram Most v1.0.
Provides responsive token streaming over Telegram Bot API with adaptive rate limits,
code fence auto-closing, and automatic message rollover.
"""

from .telegram_stream import TelegramStreamSession

__all__ = ["TelegramStreamSession"]
