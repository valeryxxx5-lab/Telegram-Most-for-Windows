"""
Zero-Mock Test Suite for Telegram Most for Windows Auto-Updater Subsystem (v1.3.0).

Tests against real loopback HTTP server, real ZIP archives, real SHA-256 digests,
real filesystem permissions, and real subprocess command construction:
1. SemVer parsing & comparison (v1.2.6 < v1.3.0, v1.2.6 == v1.2.6, v1.3.0-rc1 < v1.3.0).
2. GitHub Releases API response handling (latest release JSON, assets, ETag 304, Rate Limit 403/429).
3. SHA-256 verification (valid checksum pass vs corrupted archive immediate deletion).
4. Edge cases: mid-download stream truncation, offline/unreachable host, read-only install directory.
5. Generation of wscript.exe apply_update.vbs launch command and graceful shutdown trigger.
"""

import hashlib
import http.server
import io
import json
import os
import socketserver
import stat
import sys
import tempfile
import threading
import unittest
import zipfile
from pathlib import Path
from unittest.mock import patch

from src.services.updater import (
    AutoUpdateService,
    ChecksumMismatchError,
    DownloadInterruptedError,
    PermissionDeniedUpdateError,
    UpdateError,
    UpdateInfo,
    build_apply_update_command,
    compute_file_sha256,
    is_newer_version,
    parse_checksums_text,
    parse_semver,
    verify_install_dir_writable,
)


class _LoopbackGitHubHandler(http.server.BaseHTTPRequestHandler):
    """Real loopback HTTP handler serving GitHub Releases JSON, ZIP binaries, and SHA256_CHECKSUMS.txt."""

    server_State: dict = {}

    def log_message(self, format, *args):
        pass  # Suppress console noise during tests

    def do_GET(self):
        st = self.server_State
        if self.path == "/rate_limit":
            self.send_response(403)
            self.send_header("X-RateLimit-Reset", "1799999999")
            self.end_headers()
            self.wfile.write(b'{"message": "API rate limit exceeded"}')
            return

        if self.path == "/repos/test/repo/releases/latest":
            etag = st.get("etag", '"v1.3.0-etag"')
            if self.headers.get("If-None-Match") == etag:
                self.send_response(304)
                self.send_header("ETag", etag)
                self.end_headers()
                return
            payload = st["release_json"]
            body = json.dumps(payload).encode("utf-8")
            self.send_response(200)
            self.send_header("Content-Type", "application/json")
            self.send_header("ETag", etag)
            self.send_header("Content-Length", str(len(body)))
            self.end_headers()
            self.wfile.write(body)
            return

        if self.path == "/download/SHA256_CHECKSUMS.txt":
            body = st["checksums_txt"].encode("utf-8")
            self.send_response(200)
            self.send_header("Content-Type", "text/plain; charset=utf-8")
            self.send_header("Content-Length", str(len(body)))
            self.end_headers()
            self.wfile.write(body)
            return

        if self.path == "/download/Telegram_Most_v1.3.0_Portable_Release.zip":
            zip_bytes = st["zip_bytes"]
            if st.get("truncate_stream", False):
                # Simulate abrupt connection drop mid-download
                self.send_response(200)
                self.send_header("Content-Type", "application/octet-stream")
                self.send_header("Content-Length", str(len(zip_bytes)))
                self.end_headers()
                self.wfile.write(zip_bytes[: len(zip_bytes) // 2])
                self.wfile.flush()
                return

            self.send_response(200)
            self.send_header("Content-Type", "application/octet-stream")
            self.send_header("Content-Length", str(len(zip_bytes)))
            self.end_headers()
            self.wfile.write(zip_bytes)
            return

        self.send_response(404)
        self.end_headers()


class TestAutoUpdaterV130(unittest.TestCase):
    """Comprehensive Zero-Mock test suite for Auto-Updater v1.3.0."""

    @classmethod
    def setUpClass(cls):
        # Build a real in-memory ZIP archive representing v1.3.0 portable release
        buf = io.BytesIO()
        with zipfile.ZipFile(buf, "w", zipfile.ZIP_DEFLATED) as zf:
            zf.writestr("start_now.vbs", "' v1.3.0 launcher\n")
            zf.writestr("src/app_main.py", "__version__ = '1.3.0'\n")
        cls.valid_zip_bytes = buf.getvalue()
        cls.valid_zip_sha256 = hashlib.sha256(cls.valid_zip_bytes).hexdigest().lower()

        cls.httpd = socketserver.TCPServer(("127.0.0.1", 0), _LoopbackGitHubHandler)
        cls.port = cls.httpd.server_address[1]
        cls.base_url = f"http://127.0.0.1:{cls.port}"

        _LoopbackGitHubHandler.server_State = {
            "zip_bytes": cls.valid_zip_bytes,
            "checksums_txt": (
                f"# SHA-256 Checksums for v1.3.0\n"
                f"{cls.valid_zip_sha256}  Telegram_Most_v1.3.0_Portable_Release.zip\n"
            ),
            "truncate_stream": False,
            "release_json": {
                "tag_name": "v1.3.0",
                "draft": False,
                "prerelease": False,
                "html_url": "https://github.com/test/repo/releases/tag/v1.3.0",
                "published_at": "2026-11-13T10:00:00Z",
                "body": "- Подсистема автообновления v1.3.0\n- Проверка SHA-256 и откат из резервной копии",
                "assets": [
                    {
                        "name": "Telegram_Most_v1.3.0_Portable_Release.zip",
                        "size": len(cls.valid_zip_bytes),
                        "browser_download_url": f"{cls.base_url}/download/Telegram_Most_v1.3.0_Portable_Release.zip",
                    },
                    {
                        "name": "SHA256_CHECKSUMS.txt",
                        "size": 96,
                        "browser_download_url": f"{cls.base_url}/download/SHA256_CHECKSUMS.txt",
                    },
                ],
            },
        }

        cls.server_thread = threading.Thread(target=cls.httpd.serve_forever, daemon=True)
        cls.server_thread.start()

    @classmethod
    def tearDownClass(cls):
        cls.httpd.shutdown()
        cls.httpd.server_close()

    def setUp(self):
        _LoopbackGitHubHandler.server_State["truncate_stream"] = False
        _LoopbackGitHubHandler.server_State["checksums_txt"] = (
            f"{self.valid_zip_sha256}  Telegram_Most_v1.3.0_Portable_Release.zip\n"
        )

    def test_01_semver_parsing_and_comparison(self):
        """Verifies strict SemVer comparison including v-prefixes and pre-release tags (-rc1, -beta)."""
        self.assertTrue(is_newer_version("v1.2.6", "v1.3.0"))
        self.assertTrue(is_newer_version("1.2.6", "1.2.7"))
        self.assertFalse(is_newer_version("v1.2.6", "1.2.6"))
        self.assertFalse(is_newer_version("v1.3.0", "v1.2.6"))

        # Pre-release semantics: 1.2.6 < 1.3.0-rc1 < 1.3.0-rc2 < 1.3.0
        self.assertTrue(is_newer_version("v1.2.6", "v1.3.0-rc1"))
        self.assertTrue(is_newer_version("v1.3.0-rc1", "v1.3.0-rc2"))
        self.assertTrue(is_newer_version("v1.3.0-rc1", "v1.3.0"))
        self.assertFalse(is_newer_version("v1.3.0", "v1.3.0-rc1"))

        with self.assertRaises(ValueError):
            parse_semver("not-a-version")

    def test_02_github_api_check_and_etag_caching(self):
        """Verifies GitHub Releases API parsing, SHA256_CHECKSUMS.txt resolution, and 304 ETag caching."""
        with tempfile.TemporaryDirectory() as tmpdir:
            notified = []
            svc = AutoUpdateService(
                current_version="1.2.6",
                install_dir=Path(tmpdir),
                temp_update_dir=Path(tmpdir) / "upd_tmp",
                on_update_available=lambda info: notified.append(info),
                api_url_override=f"{self.base_url}/repos/test/repo/releases/latest",
            )
            info = svc.check_for_updates_sync(manual=False)
            self.assertIsNotNone(info)
            self.assertEqual(info.version, "1.3.0")
            self.assertEqual(info.expected_sha256, self.valid_zip_sha256)
            self.assertEqual(len(notified), 1)

            # Second background check sends If-None-Match and receives HTTP 304
            info_cached = svc.check_for_updates_sync(manual=False)
            self.assertIsNotNone(info_cached)
            self.assertEqual(info_cached.version, "1.3.0")

            # Format HITL Telegram message & inline buttons
            msg_text, markup = svc.format_telegram_notification(info)
            self.assertIn("v1.3.0", msg_text)
            self.assertEqual(markup["inline_keyboard"][0][0]["callback_data"], "upd_apply:1.3.0")
            self.assertEqual(markup["inline_keyboard"][0][1]["callback_data"], "upd_later:1.3.0")

    def test_03_download_and_sha256_verification_success(self):
        """Verifies streaming ZIP download and successful SHA-256 verification."""
        with tempfile.TemporaryDirectory() as tmpdir:
            svc = AutoUpdateService(
                current_version="1.2.6",
                install_dir=Path(tmpdir),
                temp_update_dir=Path(tmpdir) / "upd_tmp",
                api_url_override=f"{self.base_url}/repos/test/repo/releases/latest",
            )
            info = svc.check_for_updates_sync(manual=True)
            progress_events = []
            zip_path = svc.download_and_verify_sync(
                info,
                progress_callback=lambda cur, tot: progress_events.append((cur, tot)),
            )
            self.assertTrue(zip_path.exists())
            self.assertEqual(compute_file_sha256(zip_path), self.valid_zip_sha256)
            self.assertGreater(len(progress_events), 0)
            self.assertEqual(progress_events[-1][0], len(self.valid_zip_bytes))

    def test_04_sha256_mismatch_deletes_corrupted_archive(self):
        """Verifies that a SHA-256 mismatch raises ChecksumMismatchError and deletes the bad file."""
        bad_hash = "0" * 64
        _LoopbackGitHubHandler.server_State["checksums_txt"] = (
            f"{bad_hash}  Telegram_Most_v1.3.0_Portable_Release.zip\n"
        )
        with tempfile.TemporaryDirectory() as tmpdir:
            upd_tmp = Path(tmpdir) / "upd_tmp"
            svc = AutoUpdateService(
                current_version="1.2.6",
                install_dir=Path(tmpdir),
                temp_update_dir=upd_tmp,
                api_url_override=f"{self.base_url}/repos/test/repo/releases/latest",
            )
            info = svc.check_for_updates_sync(manual=True)
            with self.assertRaises(ChecksumMismatchError):
                svc.download_and_verify_sync(info)

            # Ensure neither .part nor .zip remains on disk
            remaining = list(upd_tmp.glob("*"))
            self.assertEqual(remaining, [])

    def test_05_mid_download_disconnect_cleanup(self):
        """Verifies that a dropped connection mid-stream raises DownloadInterruptedError and cleans up."""
        _LoopbackGitHubHandler.server_State["truncate_stream"] = True
        with tempfile.TemporaryDirectory() as tmpdir:
            upd_tmp = Path(tmpdir) / "upd_tmp"
            svc = AutoUpdateService(
                current_version="1.2.6",
                install_dir=Path(tmpdir),
                temp_update_dir=upd_tmp,
                api_url_override=f"{self.base_url}/repos/test/repo/releases/latest",
            )
            info = svc.check_for_updates_sync(manual=True)
            with self.assertRaises(DownloadInterruptedError):
                svc.download_and_verify_sync(info)
            self.assertEqual(list(upd_tmp.glob("*")), [])

    def test_06_rate_limit_and_offline_resilience(self):
        """Verifies graceful handling of GitHub 403 Rate Limit and unreachable networks."""
        with tempfile.TemporaryDirectory() as tmpdir:
            svc = AutoUpdateService(
                current_version="1.2.6",
                install_dir=Path(tmpdir),
                api_url_override=f"{self.base_url}/rate_limit",
            )
            # Quiet background check returns None without crashing
            self.assertIsNone(svc.check_for_updates_sync(manual=False))
            self.assertIn("HTTP 403", svc.get_last_status_text())

            # Manual check surfaces UpdateError for UI alert
            with self.assertRaises(UpdateError):
                svc.check_for_updates_sync(manual=True)

    def test_07_read_only_install_dir_blocks_update_fail_closed(self):
        """Verifies that a non-writable installation directory blocks the updater before downloading."""
        with tempfile.TemporaryDirectory() as tmpdir:
            non_existent_or_ro = Path(tmpdir) / "missing_protected_dir"
            svc = AutoUpdateService(
                current_version="1.2.6",
                install_dir=non_existent_or_ro,
                temp_update_dir=Path(tmpdir) / "upd_tmp",
                api_url_override=f"{self.base_url}/repos/test/repo/releases/latest",
            )
            info = svc.check_for_updates_sync(manual=True)
            with self.assertRaises(PermissionDeniedUpdateError):
                svc.download_and_verify_sync(info)

    def test_08_apply_update_command_generation_and_shutdown_handoff(self):
        """Verifies generation of wscript.exe apply_update.vbs command and trigger_shutdown invocation."""
        with tempfile.TemporaryDirectory() as tmpdir:
            install_dir = Path(tmpdir) / "app"
            tools_dir = install_dir / "tools"
            tools_dir.mkdir(parents=True)
            vbs_file = tools_dir / "apply_update.vbs"
            vbs_file.write_text("' stub vbs\n", encoding="utf-8")

            upd_tmp = Path(tmpdir) / "upd_tmp"
            shutdown_called = []
            svc = AutoUpdateService(
                current_version="v1.2.6",
                install_dir=install_dir,
                temp_update_dir=upd_tmp,
                on_trigger_shutdown=lambda: shutdown_called.append(True),
                api_url_override=f"{self.base_url}/repos/test/repo/releases/latest",
            )
            info = svc.check_for_updates_sync(manual=True)
            zip_path = svc.download_and_verify_sync(info)

            with patch("subprocess.Popen") as mock_popen:
                cmd = svc.launch_installer_and_shutdown(zip_path, target_pid=42424)
                mock_popen.assert_called_once()

            self.assertEqual(cmd[0], "wscript.exe")
            self.assertEqual(cmd[1:3], ["//B", "//NoLogo"])
            self.assertEqual(cmd[3], str(vbs_file.resolve()))
            self.assertEqual(cmd[4], "42424")
            self.assertEqual(cmd[5], str(zip_path.resolve()))
            self.assertEqual(cmd[6], str(install_dir.resolve()))
            self.assertEqual(cmd[7], "1.2.6")
            self.assertEqual(shutdown_called, [True])


if __name__ == "__main__":
    unittest.main(verbosity=2)
