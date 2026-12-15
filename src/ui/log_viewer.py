"""
Log Viewer & In-Memory Logging Handler for Telegram Most.
Provides thread-safe log streaming, log formatting, filtering, and export.
"""

import os
import sys
import logging
import collections
from datetime import datetime
from pathlib import Path
from typing import List, Dict, Optional, Callable

class MemoryLogHandler(logging.Handler):
    """Thread-safe logging handler that buffers recent log entries in memory."""

    def __init__(self, capacity: int = 1000):
        super().__init__()
        self.capacity = capacity
        self.records: collections.deque = collections.deque(maxlen=capacity)
        self.listeners: List[Callable[[Dict[str, str]], None]] = []

    def emit(self, record: logging.LogRecord) -> None:
        try:
            msg = self.format(record)
            entry = {
                "timestamp": datetime.fromtimestamp(record.created).strftime("%Y-%m-%d %H:%M:%S"),
                "level": record.levelname,
                "name": record.name,
                "message": msg
            }
            self.records.append(entry)
            for listener in list(self.listeners):
                try:
                    listener(entry)
                except Exception:
                    pass
        except Exception:
            self.handleError(record)

    def add_listener(self, callback: Callable[[Dict[str, str]], None]) -> None:
        if callback not in self.listeners:
            self.listeners.append(callback)

    def remove_listener(self, callback: Callable[[Dict[str, str]], None]) -> None:
        if callback in self.listeners:
            self.listeners.remove(callback)

    def get_entries(self) -> List[Dict[str, str]]:
        return list(self.records)

    def clear(self) -> None:
        self.records.clear()

    def export_to_file(self, filepath: str) -> bool:
        """Exports in-memory log buffer to a text file."""
        try:
            out_path = Path(filepath)
            out_path.parent.mkdir(parents=True, exist_ok=True)
            with open(out_path, "w", encoding="utf-8") as f:
                for entry in self.records:
                    f.write(f"[{entry['timestamp']}] [{entry['level']}] {entry['message']}\n")
            return True
        except Exception as e:
            logging.getLogger("TelegramMost.LogViewer").error(f"Failed to export logs: {e}")
            return False

# Global shared log handler
GLOBAL_LOG_HANDLER = MemoryLogHandler(capacity=2000)
GLOBAL_LOG_HANDLER.setFormatter(logging.Formatter("[%(levelname)s] %(name)s: %(message)s"))
logging.getLogger("TelegramMost").addHandler(GLOBAL_LOG_HANDLER)