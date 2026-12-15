"""
MCP (Model Context Protocol) package for Telegram Most.
Provides a thin STDIO proxy connecting AI agent environments (Antigravity, Cursor, Claude Code)
to the local Telegram Most master gateway.
"""

from .stdio_server import StdioMcpServer

__all__ = ["StdioMcpServer"]
