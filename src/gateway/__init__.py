"""
Gateway package for Telegram Most v1.0.
Provides secure local REST/WebSocket API and IPC bridging.
"""

from .security import GatewaySecurityGuard, FORBIDDEN_FILE_PATTERNS
from .server import LocalGatewayServer

__all__ = [
    "GatewaySecurityGuard",
    "FORBIDDEN_FILE_PATTERNS",
    "LocalGatewayServer",
]
