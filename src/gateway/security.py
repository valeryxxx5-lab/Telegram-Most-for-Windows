"""
Security guard for Telegram Most v1.0 local gateway.
Protects against DNS Rebinding, CSRF, Cross-Origin WebSocket Hijacking,
unauthorized Bearer token access, path traversal, and sensitive file exfiltration.
"""

import hmac
import time
import hashlib
import threading
from pathlib import Path
from typing import Set, List, Tuple, Dict, Any, Optional

FORBIDDEN_FILE_PATTERNS = (
    ".session", ".session-journal", ".env", "settings.json",
    "agent_env", ".pem", ".key", ".pfx", ".p12", ".kdbx",
    "id_rsa", "id_ed25519", ".db", ".sqlite", "token.json", "credentials"
)

ALLOWED_MEDIA_EXTENSIONS = {
    # Images
    '.jpg', '.jpeg', '.png', '.webp', '.gif', '.bmp', '.ico', '.svg',
    # Audio & Voice
    '.ogg', '.oga', '.opus', '.mp3', '.wav', '.m4a', '.aac', '.flac',
    # Video
    '.mp4', '.mov', '.avi', '.mkv', '.webm',
    # Documents & Data
    '.pdf', '.txt', '.csv', '.tsv', '.json', '.xml', '.yaml', '.yml',
    '.docx', '.doc', '.xlsx', '.xls', '.pptx', '.ppt', '.rtf',
    '.md', '.html',
    # Archives (non-executable)
    '.zip', '.tar', '.gz', '.7z'
}


class GatewaySecurityGuard:
    """Security guard for local loopback REST/WebSocket gateway."""

    def __init__(self, bearer_token: str, port: int, allowed_media_dirs: Optional[List[Path]] = None):
        if not bearer_token or len(bearer_token) < 32:
            raise ValueError("Bearer token must be at least 32 characters long.")
        self._token_bytes = bearer_token.encode("utf-8")
        self._lock = threading.Lock()
        self.port = port
        self.update_bound_port(port)
        self._allowed_dirs: List[Path] = [Path(d).resolve() for d in (allowed_media_dirs or [])]
        self._dedup_cache: Dict[str, float] = {}
        self._dedup_ttl = 15.0

    def update_bound_port(self, port: int) -> None:
        """Updates port and allowed Host header set atomically."""
        with self._lock:
            self.port = port
            self._allowed_hosts: Set[str] = {
                f"127.0.0.1:{port}",
                f"localhost:{port}",
                f"[::1]:{port}",
                "127.0.0.1",
                "localhost",
                "[::1]",
            }

    def add_allowed_dir(self, directory: Path) -> None:
        """Dynamically add an allowed media directory (e.g. outbox or temp)."""
        resolved = Path(directory).resolve()
        with self._lock:
            if resolved not in self._allowed_dirs:
                self._allowed_dirs.append(resolved)

    def verify_request_headers(self, headers: Any) -> Tuple[bool, int, str]:
        """
        Validates Host (DNS Rebinding), Origin/Sec-Fetch-Site (CSRF), and Bearer token.
        Accepts any dict-like or multidict structure.
        """
        norm_headers = {str(k).lower(): str(v) for k, v in headers.items()}

        # 1. DNS Rebinding protection: case-insensitive Host verification
        host = norm_headers.get("host", "").strip().lower()
        with self._lock:
            allowed = set(self._allowed_hosts)
        if not host or host not in allowed:
            return False, 403, "Forbidden: invalid Host header (DNS Rebinding protection)."

        # 2. Browser CSRF & Cross-Origin WebSocket Hijacking protection
        if "origin" in norm_headers or "sec-fetch-site" in norm_headers:
            return False, 403, "Forbidden: browser cross-origin requests are not permitted."

        # 3. Constant-time Bearer token verification
        auth = norm_headers.get("authorization", "").strip()
        if not auth.startswith("Bearer "):
            return False, 401, "Unauthorized: missing Bearer token."

        candidate = auth[7:].strip().encode("utf-8")
        if not hmac.compare_digest(candidate, self._token_bytes):
            return False, 401, "Unauthorized: invalid Bearer token."

        return True, 200, "OK"

    def is_media_path_allowed(self, file_path: str) -> bool:
        """Sandbox validation: prevents path traversal and sensitive file exfiltration."""
        if not file_path:
            return False
        try:
            p = Path(file_path).resolve(strict=True)
            if not p.is_file():
                return False

            name_lower = p.name.lower()
            if any(pat in name_lower for pat in FORBIDDEN_FILE_PATTERNS):
                return False

            if p.suffix.lower() not in ALLOWED_MEDIA_EXTENSIONS:
                return False

            with self._lock:
                allowed_snapshot = list(self._allowed_dirs)

            for allowed in allowed_snapshot:
                try:
                    rel = p.relative_to(allowed)
                    if any(
                        any(pat in part.lower() for pat in FORBIDDEN_FILE_PATTERNS)
                        for part in rel.parts
                    ):
                        return False
                    return True
                except ValueError:
                    continue
            return False
        except Exception:
            return False

    def is_duplicate_dispatch(
        self, bridge_id: str, chat_id: int, text: str, media_path: Optional[str] = None
    ) -> bool:
        """Thread-safe deduplication across text AND media_path within 15s window."""
        now = time.monotonic()
        normalized_text = (text or "").strip()
        normalized_media = str(Path(media_path).resolve()) if media_path else ""
        raw_key = f"{bridge_id}:{chat_id}:{normalized_text}:{normalized_media}".encode("utf-8")
        digest = hashlib.sha256(raw_key).hexdigest()

        with self._lock:
            self._dedup_cache = {
                k: ts for k, ts in self._dedup_cache.items() if now - ts < self._dedup_ttl
            }
            if digest in self._dedup_cache:
                return True
            self._dedup_cache[digest] = now
            return False

    def release_dedup_key(
        self, bridge_id: str, chat_id: int, text: str, media_path: Optional[str] = None
    ) -> None:
        """Removes key from dedup cache if downstream dispatch failed so retries succeed immediately."""
        normalized_text = (text or "").strip()
        normalized_media = str(Path(media_path).resolve()) if media_path else ""
        raw_key = f"{bridge_id}:{chat_id}:{normalized_text}:{normalized_media}".encode("utf-8")
        digest = hashlib.sha256(raw_key).hexdigest()

        with self._lock:
            self._dedup_cache.pop(digest, None)
