"""
Auto-Updater Subsystem for Telegram Most for Windows (v1.3.0).

Provides:
- Strict SemVer parsing and comparison (including pre-release suffixes like -rc1, -beta.2).
- GitHub Releases API polling with ETag caching (304 Not Modified) and Rate-Limit resilience.
- Streaming ZIP download to %TEMP%\\TelegramMost_Update with Content-Length & SHA-256 verification.
- Fail-Closed pre-flight write-permission check on the target installation directory.
- Out-of-process Windows update handoff via tools/apply_update.vbs + graceful app.trigger_shutdown().
"""

import asyncio
import dataclasses
import hashlib
import hmac
import json
import logging
import os
import re
import shutil
import subprocess
import sys
import tempfile
import threading
import time
import urllib.error
import urllib.parse
import urllib.request
import zipfile
from pathlib import Path
from typing import Any, Callable, Dict, List, Optional, Tuple

from src.i18n import t

logger = logging.getLogger("TelegramMost.Updater")

__version__ = "1.7.0"

DEFAULT_GITHUB_REPO = "valeryxxx5-lab/Telegram-Most-for-Windows"
GITHUB_API_TEMPLATE = "https://api.github.com/repos/{repo}/releases/latest"
CHECK_INTERVAL_SECONDS = 24 * 3600  # 24 hours
DOWNLOAD_CHUNK_SIZE = 64 * 1024     # 64 KB
_ALLOWED_UPDATE_HOSTS = ("api.github.com", "github.com", "githubusercontent.com")
_SAFE_REPO_RE = re.compile(r"^[A-Za-z0-9_.-]+/[A-Za-z0-9_.-]+$")
_SAFE_ASSET_NAME_RE = re.compile(r"^[A-Za-z0-9][A-Za-z0-9._-]{0,199}$")
_SAFE_VERSION_RE = re.compile(r"^\d+\.\d+\.\d+(?:[A-Za-z0-9._-]*)?$")

_SEMVER_RE = re.compile(
    r"^\s*[vV]?(?P<major>0|[1-9]\d*)\.(?P<minor>0|[1-9]\d*)\.(?P<patch>0|[1-9]\d*)"
    r"(?:-(?P<prerelease>[0-9A-Za-z.-]+))?"
    r"(?:\+(?P<build>[0-9A-Za-z.-]+))?\s*$"
)
_SHA256_LINE_RE = re.compile(r"^([0-9a-fA-F]{64})\s+\*?(.+)$")


class UpdateError(Exception):
    """Base exception for Auto-Updater errors."""


class ChecksumMismatchError(UpdateError):
    """Raised when the downloaded archive SHA-256 does not match SHA256_CHECKSUMS.txt."""


def sanitize_asset_filename(name: str) -> str:
    """Validates and returns safe basename for update asset filenames (H-02)."""
    raw = str(name or "").strip()
    if not raw or "/" in raw or "\\" in raw or ".." in raw or not _SAFE_ASSET_NAME_RE.match(raw):
        raise UpdateError(f"Unsafe update asset filename: {name!r}")
    return raw


def validate_update_url(url: str, allow_loopback: bool = False) -> str:
    """Enforces HTTPS and trusted GitHub hosts for update API & asset URLs (H-02)."""
    raw = str(url or "").strip()
    parsed = urllib.parse.urlparse(raw)
    scheme = (parsed.scheme or "").lower()
    host = (parsed.hostname or "").lower()
    if parsed.username or parsed.password or not host:
        raise UpdateError(f"Unsafe update URL: {url!r}")
    if allow_loopback and host in ("127.0.0.1", "localhost", "::1"):
        if scheme not in ("http", "https"):
            raise UpdateError(f"Unsafe scheme for loopback update URL: {url!r}")
        return raw
    if scheme != "https":
        raise UpdateError(f"Insecure update URL scheme (HTTPS required): {url!r}")
    if not (host in _ALLOWED_UPDATE_HOSTS or host.endswith(".githubusercontent.com")):
        raise UpdateError(f"Untrusted update host {host!r} in URL: {url!r}")
    return raw


def validate_zip_members_safe(zip_path: Path) -> None:
    """Rejects Zip Slip path traversal, drive-letter paths, and symlinks inside update ZIP (S1)."""
    sentinel_root = Path(tempfile.gettempdir()).resolve() / "__tgmost_zip_check__"
    try:
        with zipfile.ZipFile(zip_path, "r") as zf:
            for member in zf.infolist():
                raw_name = member.filename
                if not raw_name:
                    continue
                if raw_name.startswith(("/", "\\")) or ":" in raw_name:
                    raise UpdateError(f"Unsafe absolute path in ZIP archive: {raw_name!r}")
                parts = raw_name.replace("\\", "/").split("/")
                if ".." in parts:
                    raise UpdateError(f"Path traversal in ZIP archive: {raw_name!r}")
                # Check POSIX symlink mode bits (0o120000) stored in external_attr
                if ((member.external_attr >> 16) & 0o170000) == 0o120000:
                    raise UpdateError(f"Symlink entry forbidden in ZIP archive: {raw_name!r}")
                resolved = (sentinel_root / Path(*[p for p in parts if p])).resolve()
                if resolved != sentinel_root and not resolved.is_relative_to(sentinel_root):
                    raise UpdateError(f"ZIP entry escapes staging directory: {raw_name!r}")
    except zipfile.BadZipFile as exc:
        raise UpdateError(f"Corrupted ZIP archive: {exc}") from exc


class PermissionDeniedUpdateError(UpdateError):
    """Raised when the target installation directory is not writable."""


class DownloadInterruptedError(UpdateError):
    """Raised when the download stream is truncated or interrupted before completion."""


@dataclasses.dataclass(frozen=True)
class UpdateInfo:
    """Metadata describing an available GitHub release."""
    version: str
    tag_name: str
    release_notes: str
    html_url: str
    zip_asset_name: str
    zip_download_url: str
    zip_size: int = 0
    checksums_url: Optional[str] = None
    expected_sha256: Optional[str] = None
    published_at: str = ""


def parse_semver(version_str: str) -> Tuple[int, int, int, int, Tuple[Any, ...]]:
    """
    Parses a semantic version string (e.g. 'v1.2.6', '1.3.0', 'v1.3.0-rc1') into a comparable tuple:
    (major, minor, patch, is_final_release, prerelease_parts).
    Final releases have is_final_release=1 so that '1.3.0-rc1' < '1.3.0'.
    """
    if not isinstance(version_str, str):
        raise ValueError(f"Invalid version type: {type(version_str)!r}")
    match = _SEMVER_RE.match(version_str)
    if not match:
        raise ValueError(f"Invalid SemVer string: {version_str!r}")

    major = int(match.group("major"))
    minor = int(match.group("minor"))
    patch = int(match.group("patch"))
    prerelease = match.group("prerelease")

    if not prerelease:
        return (major, minor, patch, 1, ())

    parts: List[Any] = []
    for token in re.split(r"[.-]", prerelease):
        if token.isdigit():
            parts.append((0, int(token)))
        else:
            # Separate trailing digits inside tokens like 'rc1' -> ('rc', 1)
            sub = re.match(r"^([A-Za-z]+)(\d+)$", token)
            if sub:
                parts.append((1, sub.group(1).lower(), int(sub.group(2))))
            else:
                parts.append((1, token.lower()))
    return (major, minor, patch, 0, tuple(parts))


def is_newer_version(current_ver: str, remote_ver: str) -> bool:
    """Returns True strictly if remote_ver is semantically greater than current_ver."""
    return parse_semver(remote_ver) > parse_semver(current_ver)


def parse_checksums_text(checksums_text: str, target_filename: str) -> Optional[str]:
    """
    Extracts the 64-character hex SHA-256 digest for target_filename from SHA256_CHECKSUMS.txt content.
    Supports both standard `sha256sum` format (`<hash>  <filename>`) and tabular/key-value formats.
    """
    target_basename = os.path.basename(target_filename).strip().lower()
    for raw_line in checksums_text.splitlines():
        line = raw_line.strip()
        if not line or line.startswith("#"):
            continue
        m = _SHA256_LINE_RE.match(line)
        if m:
            digest, fname = m.group(1).lower(), os.path.basename(m.group(2).strip()).lower()
            if fname == target_basename:
                return digest
        # Fallback: line containing both target filename and a 64-hex token
        if target_basename in line.lower():
            hex_match = re.search(r"\b([0-9a-fA-F]{64})\b", line)
            if hex_match:
                return hex_match.group(1).lower()
    return None


def compute_file_sha256(file_path: Path) -> str:
    """Computes lowercase hex SHA-256 of a file on disk in chunks."""
    h = hashlib.sha256()
    with open(file_path, "rb") as f:
        while True:
            chunk = f.read(DOWNLOAD_CHUNK_SIZE)
            if not chunk:
                break
            h.update(chunk)
    return h.hexdigest().lower()


def verify_install_dir_writable(install_dir: Path) -> bool:
    """
    Fail-Closed check verifying that the process has write/create/delete permissions
    in the target installation directory before attempting an update.
    """
    try:
        install_path = Path(install_dir).resolve()
        if not install_path.exists() or not install_path.is_dir():
            return False
        probe_file = install_path / f".update_write_probe_{os.getpid()}_{int(time.time() * 1000)}.tmp"
        with open(probe_file, "w", encoding="utf-8") as f:
            f.write("probe")
        probe_file.unlink()
        return True
    except Exception as e:
        logger.warning(f"Install directory '{install_dir}' is not writable: {e}")
        return False


def build_apply_update_command(
    vbs_script_path: Path,
    target_pid: int,
    zip_path: Path,
    install_dir: Path,
    current_version: str,
) -> List[str]:
    """
    Builds the out-of-process Windows command line to execute tools/apply_update.vbs silently.
    """
    clean_ver = str(current_version).lstrip("vV").strip() or "0.0.0"
    if not _SAFE_VERSION_RE.match(clean_ver):
        raise ValueError(f"Unsafe version string: {current_version!r}")
    return [
        "wscript.exe",
        "//B",
        "//NoLogo",
        str(Path(vbs_script_path).resolve()),
        str(int(target_pid)),
        str(Path(zip_path).resolve()),
        str(Path(install_dir).resolve()),
        clean_ver,
    ]


class AutoUpdateService:
    """
    Asynchronous & thread-safe Auto-Updater service for Telegram Most for Windows.
    Handles periodic GitHub Release checks, HITL notifications, verified downloads, and VBS handoff.
    """

    def __init__(
        self,
        config_manager: Any = None,
        current_version: str = __version__,
        github_repo: Optional[str] = None,
        install_dir: Optional[Path] = None,
        temp_update_dir: Optional[Path] = None,
        on_update_available: Optional[Callable[[UpdateInfo], None]] = None,
        on_trigger_shutdown: Optional[Callable[[], None]] = None,
        api_url_override: Optional[str] = None,
        app: Optional[Any] = None,
    ):
        self.app = app
        self.config_manager = config_manager
        self.current_version = current_version
        self._allow_loopback = bool(api_url_override)
        self.github_repo = github_repo or self._resolve_configured_repo()
        if not self._allow_loopback and not _SAFE_REPO_RE.match(str(self.github_repo or "")):
            raise UpdateError(f"Invalid GitHub repository slug: {self.github_repo!r}")
        self.api_url = validate_update_url(
            api_url_override or GITHUB_API_TEMPLATE.format(repo=self.github_repo),
            allow_loopback=self._allow_loopback,
        )

        if install_dir is not None:
            self.install_dir = Path(install_dir).resolve()
        elif getattr(sys, "frozen", False):
            self.install_dir = Path(sys.executable).resolve().parent
        else:
            self.install_dir = Path(__file__).resolve().parent.parent.parent

        self.temp_update_dir = (
            Path(temp_update_dir).resolve()
            if temp_update_dir is not None
            else Path(tempfile.gettempdir()) / "TelegramMost_Update"
        )

        self.on_update_available = on_update_available
        self.on_trigger_shutdown = on_trigger_shutdown

        self._lock = threading.Lock()
        self._stop_event = threading.Event()
        self._bg_thread: Optional[threading.Thread] = None
        self._last_etag: Optional[str] = None
        self._cached_update: Optional[UpdateInfo] = None
        self._ignored_versions: set = set()
        self._last_check_ts: float = 0.0
        self._last_status_text: str = "Проверка не выполнялась"

    def _resolve_configured_repo(self) -> str:
        raw_repo = None
        if self.config_manager and hasattr(self.config_manager, "get"):
            try:
                upd_cfg = self.config_manager.get("updater", {}) or {}
                if isinstance(upd_cfg, dict) and upd_cfg.get("github_repo"):
                    raw_repo = str(upd_cfg["github_repo"]).strip()
            except Exception:
                pass
        if not raw_repo:
            raw_repo = os.environ.get("TELEGRAM_MOST_GITHUB_REPO", DEFAULT_GITHUB_REPO).strip()
        if not _SAFE_REPO_RE.match(raw_repo):
            logger.warning(f"Ignoring invalid github_repo '{raw_repo}', falling back to {DEFAULT_GITHUB_REPO}")
            return DEFAULT_GITHUB_REPO
        return raw_repo

    def is_auto_check_enabled(self) -> bool:
        if self.config_manager and hasattr(self.config_manager, "get"):
            try:
                upd_cfg = self.config_manager.get("updater", {})
                if isinstance(upd_cfg, dict) and "auto_check_enabled" in upd_cfg:
                    return bool(upd_cfg["auto_check_enabled"])
                val = self.config_manager.get("auto_check_updates")
                if val is not None:
                    return bool(val)
            except Exception:
                pass
        return True

    def set_auto_check_enabled(self, enabled: bool) -> None:
        if self.config_manager and hasattr(self.config_manager, "set"):
            try:
                upd_cfg = self.config_manager.get("updater", {})
                if not isinstance(upd_cfg, dict):
                    upd_cfg = {}
                upd_cfg["auto_check_enabled"] = bool(enabled)
                self.config_manager.set("updater", upd_cfg)
            except Exception as e:
                logger.warning(f"Failed to persist auto_check_enabled setting: {e}")

    def ignore_version_for_session(self, version: str) -> None:
        with self._lock:
            self._ignored_versions.add(version.lstrip("vV"))

    def get_last_status_text(self) -> str:
        with self._lock:
            return self._last_status_text

    def get_cached_update(self) -> Optional[UpdateInfo]:
        with self._lock:
            return self._cached_update

    def _http_get_bytes(self, url: str, headers: Optional[Dict[str, str]] = None, timeout: float = 15.0) -> Tuple[int, Dict[str, str], bytes]:
        safe_url = validate_update_url(url, allow_loopback=self._allow_loopback)
        req_headers = {
            "User-Agent": f"TelegramMost-Updater/{self.current_version}",
            "Accept": "application/vnd.github+json",
        }
        if headers:
            req_headers.update(headers)
        req = urllib.request.Request(safe_url, headers=req_headers, method="GET")
        try:
            with urllib.request.urlopen(req, timeout=timeout) as resp:
                final_url = getattr(resp, "geturl", lambda: "")()
                if isinstance(final_url, str) and final_url:
                    validate_update_url(final_url, allow_loopback=self._allow_loopback)
                status = getattr(resp, "status", 200)
                resp_headers = {k.lower(): v for k, v in resp.headers.items()}
                body = resp.read()
                return status, resp_headers, body
        except urllib.error.HTTPError as he:
            resp_headers = {k.lower(): v for k, v in (he.headers.items() if he.headers else [])}
            if he.code == 304:
                return 304, resp_headers, b""
            if he.code in (403, 429):
                reset_ts = resp_headers.get("x-ratelimit-reset")
                logger.warning(f"GitHub API rate limit reached (HTTP {he.code}, reset={reset_ts}).")
                raise UpdateError(f"Превышен лимит запросов GitHub API (HTTP {he.code}). Повторите позже.") from he
            raise UpdateError(f"Ошибка сервера обновлений (HTTP {he.code}).") from he
        except (urllib.error.URLError, TimeoutError, OSError) as net_err:
            logger.warning(f"Network error during update check ({url}): {net_err}")
            raise UpdateError("Сервер обновлений недоступен (проверьте подключение к интернету).") from net_err

    def check_for_updates_sync(self, manual: bool = False, timeout: float = 15.0) -> Optional[UpdateInfo]:
        """
        Synchronously queries GitHub Releases API, compares SemVer, and resolves SHA256_CHECKSUMS.txt if present.
        Returns UpdateInfo if a newer version is available, or None if already up to date.
        """
        headers: Dict[str, str] = {}
        with self._lock:
            if self._last_etag and not manual:
                headers["If-None-Match"] = self._last_etag

        try:
            status, resp_headers, raw_body = self._http_get_bytes(self.api_url, headers=headers, timeout=timeout)
            with self._lock:
                self._last_check_ts = time.time()
                if "etag" in resp_headers:
                    self._last_etag = resp_headers["etag"]

            if status == 304:
                with self._lock:
                    if self._cached_update and is_newer_version(self.current_version, self._cached_update.version):
                        return self._cached_update
                    self._last_status_text = f"У вас установлена последняя версия (v{self.current_version})"
                return None

            payload = json.loads(raw_body.decode("utf-8"))
        except UpdateError as ue:
            with self._lock:
                self._last_status_text = str(ue)
            if manual:
                raise
            return None
        except Exception as e:
            msg = f"Некорректный ответ сервера обновлений: {e}"
            logger.warning(msg)
            with self._lock:
                self._last_status_text = msg
            if manual:
                raise UpdateError(msg) from e
            return None

        if payload.get("draft") or payload.get("prerelease"):
            # Skip draft/prerelease unless explicitly desired
            with self._lock:
                self._last_status_text = f"У вас установлена последняя версия (v{self.current_version})"
            return None

        tag_name = str(payload.get("tag_name") or "").strip()
        if not tag_name:
            with self._lock:
                self._last_status_text = f"У вас установлена последняя версия (v{self.current_version})"
            return None

        try:
            newer = is_newer_version(self.current_version, tag_name)
        except ValueError as ve:
            logger.warning(f"Skipping release with non-SemVer tag {tag_name!r}: {ve}")
            return None

        if not newer:
            with self._lock:
                self._cached_update = None
                self._last_status_text = f"У вас установлена последняя версия (v{self.current_version})"
            return None

        clean_ver = tag_name.lstrip("vV")
        assets = payload.get("assets") or []
        portable_zip_asset: Optional[Dict[str, Any]] = None
        preferred_zip_asset: Optional[Dict[str, Any]] = None
        fallback_zip_asset: Optional[Dict[str, Any]] = None
        checksums_asset: Optional[Dict[str, Any]] = None

        for asset in assets:
            name = str(asset.get("name") or "")
            lower_name = name.lower()
            if lower_name.endswith(".zip"):
                if "source" in lower_name:
                    continue
                if "portable" in lower_name:
                    if portable_zip_asset is None:
                        portable_zip_asset = asset
                elif "release" in lower_name or "telegram_most" in lower_name:
                    if preferred_zip_asset is None:
                        preferred_zip_asset = asset
                elif fallback_zip_asset is None:
                    fallback_zip_asset = asset
            elif lower_name == "sha256_checksums.txt" or "sha256" in lower_name or "checksum" in lower_name:
                checksums_asset = asset

        zip_asset = portable_zip_asset or preferred_zip_asset or fallback_zip_asset

        if not zip_asset or not zip_asset.get("browser_download_url"):
            logger.warning(f"Release {tag_name} has no downloadable ZIP asset.")
            with self._lock:
                self._last_status_text = f"Релиз {tag_name} не содержит ZIP-архива"
            return None

        zip_name = sanitize_asset_filename(str(zip_asset["name"]))
        zip_url = validate_update_url(str(zip_asset["browser_download_url"]), allow_loopback=self._allow_loopback)
        zip_size = int(zip_asset.get("size") or 0)
        raw_checksums_url = str(checksums_asset["browser_download_url"]) if checksums_asset and checksums_asset.get("browser_download_url") else None
        checksums_url = validate_update_url(raw_checksums_url, allow_loopback=self._allow_loopback) if raw_checksums_url else None

        expected_sha256: Optional[str] = None
        # Check if GitHub API v2022-11-28 provides digest field directly (`sha256:...`)
        raw_digest = str(zip_asset.get("digest") or "")
        if raw_digest.lower().startswith("sha256:") and len(raw_digest) == 71:
            expected_sha256 = raw_digest.split(":", 1)[1].lower()

        if not expected_sha256 and checksums_url:
            try:
                _, _, chk_bytes = self._http_get_bytes(checksums_url, headers={"Accept": "text/plain"}, timeout=timeout)
                expected_sha256 = parse_checksums_text(chk_bytes.decode("utf-8", errors="ignore"), zip_name)
            except Exception as ce:
                logger.warning(f"Could not fetch SHA256_CHECKSUMS.txt from {checksums_url}: {ce}")

        # Also check release body for inline SHA-256 table/line
        body_text = str(payload.get("body") or "").strip()
        if not expected_sha256 and body_text:
            expected_sha256 = parse_checksums_text(body_text, zip_name)

        info = UpdateInfo(
            version=clean_ver,
            tag_name=tag_name,
            release_notes=body_text or f"Обновление Telegram Most до версии v{clean_ver}.",
            html_url=str(payload.get("html_url") or ""),
            zip_asset_name=zip_name,
            zip_download_url=zip_url,
            zip_size=zip_size,
            checksums_url=checksums_url,
            expected_sha256=expected_sha256,
            published_at=str(payload.get("published_at") or ""),
        )

        with self._lock:
            self._cached_update = info
            self._last_status_text = f"Найдена версия v{clean_ver}"
            should_notify = (clean_ver not in self._ignored_versions) or manual

        if should_notify and self.on_update_available:
            try:
                self.on_update_available(info)
            except Exception as cb_err:
                logger.error(f"Error in on_update_available callback: {cb_err}")

        return info

    async def check_for_updates_async(self, manual: bool = False, timeout: float = 15.0) -> Optional[UpdateInfo]:
        """Async wrapper around check_for_updates_sync."""
        return await asyncio.to_thread(self.check_for_updates_sync, manual, timeout)

    def download_and_verify_sync(
        self,
        update_info: UpdateInfo,
        progress_callback: Optional[Callable[[int, int], None]] = None,
        timeout: float = 60.0,
    ) -> Path:
        """
        Downloads the release ZIP archive to %TEMP%\\TelegramMost_Update, verifies Content-Length
        and SHA-256 checksum, and returns the verified ZIP path.
        Deletes corrupted/partial files immediately on any failure.
        """
        if not verify_install_dir_writable(self.install_dir):
            raise PermissionDeniedUpdateError(
                f"Целевая папка установки '{self.install_dir}' защищена от записи. "
                f"Запустите программу от имени Администратора или перенесите в пользовательскую директорию."
            )

        expected_hash = (update_info.expected_sha256 or "").strip().lower()
        if not expected_hash and update_info.checksums_url:
            _, _, chk_bytes = self._http_get_bytes(update_info.checksums_url, headers={"Accept": "text/plain"}, timeout=15.0)
            expected_hash = parse_checksums_text(chk_bytes.decode("utf-8", errors="ignore"), update_info.zip_asset_name) or ""

        if not expected_hash or len(expected_hash) != 64:
            raise ChecksumMismatchError(
                f"Отсутствует контрольная сумма SHA-256 для архива '{update_info.zip_asset_name}'. "
                f"Обновление заблокировано политикой Fail-Closed."
            )

        safe_asset_name = sanitize_asset_filename(update_info.zip_asset_name)
        safe_download_url = validate_update_url(update_info.zip_download_url, allow_loopback=self._allow_loopback)

        self.temp_update_dir.mkdir(parents=True, exist_ok=True)
        final_zip_path = (self.temp_update_dir / safe_asset_name).resolve()
        part_zip_path = (self.temp_update_dir / f"{safe_asset_name}.part").resolve()
        temp_root = self.temp_update_dir.resolve()
        if not final_zip_path.is_relative_to(temp_root) or not part_zip_path.is_relative_to(temp_root):
            raise UpdateError("Unsafe update destination path outside temp_update_dir")

        for p in (part_zip_path, final_zip_path):
            if p.exists():
                try:
                    p.unlink()
                except OSError:
                    pass

        req = urllib.request.Request(
            safe_download_url,
            headers={
                "User-Agent": f"TelegramMost-Updater/{self.current_version}",
                "Accept": "application/octet-stream",
            },
            method="GET",
        )

        hasher = hashlib.sha256()
        bytes_downloaded = 0

        try:
            with urllib.request.urlopen(req, timeout=timeout) as resp:
                final_url = getattr(resp, "geturl", lambda: "")()
                if isinstance(final_url, str) and final_url:
                    validate_update_url(final_url, allow_loopback=self._allow_loopback)
                content_len_hdr = resp.headers.get("Content-Length")
                expected_size = int(content_len_hdr) if (content_len_hdr and content_len_hdr.isdigit()) else update_info.zip_size

                with open(part_zip_path, "wb") as out_f:
                    while True:
                        chunk = resp.read(DOWNLOAD_CHUNK_SIZE)
                        if not chunk:
                            break
                        out_f.write(chunk)
                        hasher.update(chunk)
                        bytes_downloaded += len(chunk)
                        if progress_callback:
                            try:
                                progress_callback(bytes_downloaded, expected_size)
                            except Exception:
                                pass

                if expected_size > 0 and bytes_downloaded < expected_size:
                    raise DownloadInterruptedError(
                        f"Скачивание прервано: получено {bytes_downloaded} из {expected_size} байт."
                    )
                if bytes_downloaded == 0:
                    raise DownloadInterruptedError("Скачанный архив пуст (0 байт).")

        except DownloadInterruptedError:
            if part_zip_path.exists():
                part_zip_path.unlink(missing_ok=True)
            raise
        except Exception as dl_err:
            if part_zip_path.exists():
                part_zip_path.unlink(missing_ok=True)
            raise DownloadInterruptedError(f"Ошибка при скачивании архива обновления: {dl_err}") from dl_err

        actual_hash = hasher.hexdigest().lower()
        if not hmac.compare_digest(actual_hash, expected_hash):
            if part_zip_path.exists():
                part_zip_path.unlink(missing_ok=True)
            logger.error(
                f"CRITICAL: SHA-256 mismatch for {update_info.zip_asset_name}! "
                f"Expected: {expected_hash}, Actual: {actual_hash}. Corrupted archive deleted."
            )
            raise ChecksumMismatchError(
                f"Несовпадение контрольной суммы SHA-256 (ожидался {expected_hash[:12]}..., получен {actual_hash[:12]}...). "
                f"Повреждённый архив удалён."
            )

        try:
            validate_zip_members_safe(part_zip_path)
        except Exception:
            try:
                part_zip_path.unlink()
            except OSError:
                pass
            raise

        os.replace(part_zip_path, final_zip_path)
        logger.info(
            f"Update archive verified successfully: {final_zip_path} "
            f"({bytes_downloaded} bytes, SHA-256={actual_hash})"
        )
        return final_zip_path

    async def download_and_verify_async(
        self,
        update_info: UpdateInfo,
        progress_callback: Optional[Callable[[int, int], None]] = None,
        timeout: float = 60.0,
    ) -> Path:
        """Async wrapper around download_and_verify_sync."""
        return await asyncio.to_thread(self.download_and_verify_sync, update_info, progress_callback, timeout)

    def resolve_apply_script_path(self) -> Path:
        """Locates tools/apply_update.vbs across source and PyInstaller frozen layouts."""
        candidates = [
            self.install_dir / "tools" / "apply_update.vbs",
            self.install_dir / "_internal" / "tools" / "apply_update.vbs",
            Path(__file__).resolve().parent.parent.parent / "tools" / "apply_update.vbs",
        ]
        for c in candidates:
            if c.exists():
                return c.resolve()
        return candidates[0].resolve()

    def _get_post_update_marker_path(self) -> Path:
        if self.config_manager and getattr(self.config_manager, "base_dir", None):
            return Path(self.config_manager.base_dir) / "update_pending.json"
        return self.temp_update_dir / "update_pending.json"

    def cleanup_old_backups(self, keep: int = 1, keep_version: Optional[str] = None) -> List[str]:
        """Removes stale backup_v* directories in install_dir, keeping at most `keep` backups."""
        removed: List[str] = []
        if keep < 0 or not self.install_dir or not self.install_dir.is_dir():
            return removed
        try:
            candidates: List[Path] = []
            for entry in self.install_dir.iterdir():
                if entry.is_symlink() or not entry.is_dir():
                    continue
                if entry.name.lower().startswith("backup_v"):
                    candidates.append(entry)
        except OSError as err:
            logger.debug(f"Could not scan backup_v* directories in {self.install_dir}: {err}")
            return removed

        if len(candidates) <= keep:
            return removed

        preferred_name = f"backup_v{str(keep_version).lstrip('vV')}".lower() if keep_version else ""
        ordered: List[Path] = []
        for entry in sorted(candidates, key=lambda p: p.stat().st_mtime, reverse=True):
            ordered.append(entry)

        kept: List[Path] = []
        if keep >= 1 and preferred_name:
            for entry in ordered:
                if entry.name.lower() == preferred_name:
                    kept.append(entry)
                    break
        for entry in ordered:
            if len(kept) >= keep:
                break
            if entry not in kept:
                kept.append(entry)

        kept_set = {p.resolve() for p in kept}
        for entry in ordered:
            if entry.resolve() in kept_set:
                continue
            try:
                shutil.rmtree(entry, ignore_errors=True)
                if not entry.exists():
                    removed.append(entry.name)
                    logger.info(f"Removed old backup directory: {entry.name}")
            except Exception as rm_err:
                logger.debug(f"Could not remove old backup directory {entry}: {rm_err}")
        return removed

    def write_post_update_marker(
        self,
        target_version: str,
        notify_chat_id: Optional[int] = None,
        notify_bridge_id: Optional[str] = None,
        notify_thread_id: Optional[int] = None,
    ) -> Path:
        """Persists a marker before shutdown so the restarted app reports update success/rollback."""
        marker_path = self._get_post_update_marker_path()
        marker_path.parent.mkdir(parents=True, exist_ok=True)
        payload = {
            "from_version": str(self.current_version).lstrip("vV"),
            "target_version": str(target_version).lstrip("vV"),
            "ts": time.time(),
            "chat_id": notify_chat_id,
            "bridge_id": notify_bridge_id,
            "message_thread_id": notify_thread_id,
        }
        tmp_path = marker_path.with_suffix(".json.tmp")
        with open(tmp_path, "w", encoding="utf-8") as f:
            json.dump(payload, f, ensure_ascii=False)
            f.flush()
            os.fsync(f.fileno())
        os.replace(tmp_path, marker_path)
        return marker_path

    def consume_post_update_marker(self) -> Optional[Dict[str, Any]]:
        """Reads and deletes the post-update marker on startup; returns status dict or None."""
        marker_path = self._get_post_update_marker_path()
        if not marker_path.exists():
            return None
        try:
            data = json.loads(marker_path.read_text(encoding="utf-8"))
        except Exception as err:
            logger.debug(f"Could not parse post-update marker: {err}")
            data = None
        finally:
            try:
                marker_path.unlink(missing_ok=True)
            except OSError:
                pass
        if not isinstance(data, dict):
            return None
        ts = float(data.get("ts") or 0.0)
        if ts and (time.time() - ts) > 86400.0:
            return None
        target_ver = str(data.get("target_version") or "").lstrip("vV")
        from_ver = str(data.get("from_version") or "").lstrip("vV")
        cur_ver = str(self.current_version).lstrip("vV")
        if not target_ver:
            return None
        try:
            updated_ok = not is_newer_version(cur_ver, target_ver)
        except ValueError:
            updated_ok = (cur_ver == target_ver)
        if updated_ok:
            try:
                self.cleanup_old_backups(keep=1, keep_version=from_ver or None)
            except Exception as cl_err:
                logger.debug(f"Post-update backup cleanup skipped: {cl_err}")
        return {
            "status": "updated" if updated_ok else "rollback",
            "from_version": from_ver,
            "target_version": target_ver,
            "current_version": cur_ver,
            "chat_id": data.get("chat_id"),
            "bridge_id": data.get("bridge_id"),
            "message_thread_id": data.get("message_thread_id"),
        }

    def launch_installer_and_shutdown(
        self,
        verified_zip_path: Path,
        vbs_script_path: Optional[Path] = None,
        target_pid: Optional[int] = None,
        target_version: Optional[str] = None,
        notify_chat_id: Optional[int] = None,
        notify_bridge_id: Optional[str] = None,
        notify_thread_id: Optional[int] = None,
    ) -> List[str]:
        """
        Spawns wscript.exe tools/apply_update.vbs as a detached process and triggers graceful shutdown.
        Returns the executed command list for logging/testing.
        """
        if not verify_install_dir_writable(self.install_dir):
            raise PermissionDeniedUpdateError(f"Целевая папка '{self.install_dir}' недоступна для записи.")

        script_path = Path(vbs_script_path).resolve() if vbs_script_path else self.resolve_apply_script_path()
        if not script_path.exists():
            raise UpdateError(f"Не найден скрипт обновления: {script_path}")

        if not Path(verified_zip_path).exists():
            raise UpdateError(f"Не найден проверенный архив обновления: {verified_zip_path}")

        pid = int(target_pid if target_pid is not None else os.getpid())
        cmd = build_apply_update_command(
            vbs_script_path=script_path,
            target_pid=pid,
            zip_path=Path(verified_zip_path),
            install_dir=self.install_dir,
            current_version=self.current_version,
        )

        creationflags = 0
        if sys.platform == "win32":
            DETACHED_PROCESS = 0x00000008
            CREATE_NEW_PROCESS_GROUP = 0x00000200
            creationflags = DETACHED_PROCESS | CREATE_NEW_PROCESS_GROUP

        resolved_target = target_version
        if not resolved_target:
            cached = self.get_cached_update()
            resolved_target = cached.version if cached else None
        if resolved_target:
            try:
                self.write_post_update_marker(
                    resolved_target,
                    notify_chat_id=notify_chat_id,
                    notify_bridge_id=notify_bridge_id,
                    notify_thread_id=notify_thread_id,
                )
            except Exception as mk_err:
                logger.warning(f"Could not write post-update marker: {mk_err}")

        logger.info(f"Launching external update script: {' '.join(cmd)}")
        subprocess.Popen(
            cmd,
            cwd=str(self.temp_update_dir),
            close_fds=(sys.platform != "win32"),
            creationflags=creationflags,
        )

        if self.on_trigger_shutdown:
            logger.info("Triggering graceful application shutdown for update installation...")
            self.on_trigger_shutdown()

        return cmd

    @staticmethod
    def format_telegram_notification(info: UpdateInfo) -> Tuple[str, Dict[str, Any]]:
        """
        Builds the localized HITL Telegram notification text and inline keyboard markup.
        """
        notes_lines = [line.strip() for line in info.release_notes.splitlines() if line.strip()]
        preview_notes = "\n".join(notes_lines[:10]) if notes_lines else t("updater.default_notes")
        if len(preview_notes) > 800:
            preview_notes = preview_notes[:797] + "..."

        text = t("updater.tg_notify", version=info.version, notes=preview_notes)
        reply_markup = {
            "inline_keyboard": [
                [
                    {"text": t("updater.btn_apply"), "callback_data": f"upd_apply:{info.version}"},
                    {"text": t("updater.btn_later"), "callback_data": f"upd_later:{info.version}"},
                ]
            ]
        }
        return text, reply_markup

    def start_background_checker(self, interval_seconds: float = CHECK_INTERVAL_SECONDS, initial_delay: float = 30.0) -> None:
        """Starts the 24-hour quiet background update check daemon thread."""
        with self._lock:
            if self._bg_thread and self._bg_thread.is_alive():
                return
            self._stop_event.clear()

        def _worker():
            if self._stop_event.wait(timeout=initial_delay):
                return
            while not self._stop_event.is_set():
                if self.is_auto_check_enabled():
                    try:
                        self.check_for_updates_sync(manual=False)
                    except Exception as e:
                        logger.debug(f"Background update check skipped: {e}")
                if self._stop_event.wait(timeout=interval_seconds):
                    break

        self._bg_thread = threading.Thread(target=_worker, name="TelegramMostAutoUpdater", daemon=True)
        self._bg_thread.start()
        logger.info(f"AutoUpdateService background checker started (interval={interval_seconds}s).")

    def stop(self) -> None:
        """Stops the background update checker immediately without blocking shutdown."""
        self._stop_event.set()
        if self._bg_thread and self._bg_thread.is_alive():
            self._bg_thread.join(timeout=2.0)
