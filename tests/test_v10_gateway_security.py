"""
Unit tests for Telegram Most v1.0 Sprint 1:
- GatewaySecurityGuard (DNS Rebinding, CSRF, Constant-time Bearer, Media Sandbox, Dedup, Lock)
- LocalGatewayServer (REST dispatch, multi-bridge routing, cross-thread loop dispatch, stream endpoint, error codes)
"""

import sys
import tempfile
import unittest
import asyncio
import threading
from pathlib import Path
from typing import Dict, Any

sys.path.insert(0, str(Path(__file__).resolve().parent.parent))

from src.gateway.security import GatewaySecurityGuard, FORBIDDEN_FILE_PATTERNS
from src.gateway.server import LocalGatewayServer
import aiohttp


class TestGatewaySecurityGuard(unittest.TestCase):
    """Test suite for GatewaySecurityGuard."""

    def setUp(self):
        self.valid_token = "a" * 32
        self.port = 41782
        self.temp_dir = tempfile.TemporaryDirectory()
        self.allowed_dir = Path(self.temp_dir.name)
        self.guard = GatewaySecurityGuard(
            bearer_token=self.valid_token,
            port=self.port,
            allowed_media_dirs=[self.allowed_dir],
        )

    def tearDown(self):
        self.temp_dir.cleanup()

    def test_token_min_length_validation(self):
        """Token shorter than 32 characters or empty must raise ValueError."""
        with self.assertRaises(ValueError):
            GatewaySecurityGuard(bearer_token="", port=41782)
        with self.assertRaises(ValueError):
            GatewaySecurityGuard(bearer_token="short_token_123", port=41782)

    def test_verify_headers_valid_request(self):
        """Valid Host and Bearer token returns 200 OK."""
        headers = {
            "Host": f"127.0.0.1:{self.port}",
            "Authorization": f"Bearer {self.valid_token}",
        }
        ok, status, msg = self.guard.verify_request_headers(headers)
        self.assertTrue(ok)
        self.assertEqual(status, 200)

    def test_verify_headers_case_insensitive_host(self):
        """Host header must be checked case-insensitively."""
        headers = {
            "host": f"127.0.0.1:{self.port}",
            "Authorization": f"Bearer {self.valid_token}",
        }
        ok, status, _ = self.guard.verify_request_headers(headers)
        self.assertTrue(ok)
        self.assertEqual(status, 200)

    def test_dns_rebinding_rejected(self):
        """Requests with unauthorized Host header are rejected with 403."""
        headers = {
            "Host": "attacker.com",
            "Authorization": f"Bearer {self.valid_token}",
        }
        ok, status, msg = self.guard.verify_request_headers(headers)
        self.assertFalse(ok)
        self.assertEqual(status, 403)
        self.assertIn("DNS Rebinding", msg)

    def test_browser_csrf_origin_rejected(self):
        """Requests with Origin header (browser AJAX / fetch) are rejected with 403."""
        headers = {
            "Host": f"127.0.0.1:{self.port}",
            "Origin": "http://evil-website.com",
            "Authorization": f"Bearer {self.valid_token}",
        }
        ok, status, msg = self.guard.verify_request_headers(headers)
        self.assertFalse(ok)
        self.assertEqual(status, 403)
        self.assertIn("browser cross-origin", msg)

    def test_sec_fetch_site_rejected(self):
        """Requests with Sec-Fetch-Site are rejected with 403."""
        headers = {
            "Host": f"localhost:{self.port}",
            "Sec-Fetch-Site": "cross-site",
            "Authorization": f"Bearer {self.valid_token}",
        }
        ok, status, msg = self.guard.verify_request_headers(headers)
        self.assertFalse(ok)
        self.assertEqual(status, 403)

    def test_missing_or_invalid_bearer_token(self):
        """Missing or wrong Bearer token returns 401 Unauthorized."""
        # Missing Authorization
        headers = {"Host": f"127.0.0.1:{self.port}"}
        ok, status, _ = self.guard.verify_request_headers(headers)
        self.assertFalse(ok)
        self.assertEqual(status, 401)

        # Non-Bearer scheme
        headers["Authorization"] = "Basic 123456"
        ok, status, _ = self.guard.verify_request_headers(headers)
        self.assertFalse(ok)
        self.assertEqual(status, 401)

        # Incorrect token
        headers["Authorization"] = f"Bearer {'b' * 32}"
        ok, status, _ = self.guard.verify_request_headers(headers)
        self.assertFalse(ok)
        self.assertEqual(status, 401)

    def test_media_sandbox_allowed_files(self):
        """Files inside allowed media dir with safe names are permitted."""
        valid_file = self.allowed_dir / "voice_reply.ogg"
        valid_file.write_text("audio data")
        self.assertTrue(self.guard.is_media_path_allowed(str(valid_file)))

    def test_media_sandbox_forbidden_patterns(self):
        """Sensitive files matching forbidden patterns are blocked even inside allowed dir."""
        for pattern in [".env", "settings.json", "account.session", "id_rsa", "data.sqlite"]:
            bad_file = self.allowed_dir / f"test_{pattern}"
            bad_file.write_text("secret")
            self.assertFalse(self.guard.is_media_path_allowed(str(bad_file)))

    def test_media_sandbox_path_traversal(self):
        """Files outside allowed directory are blocked."""
        outside_file = Path(tempfile.gettempdir()) / "outside_test.txt"
        outside_file.write_text("outside data")
        self.assertFalse(self.guard.is_media_path_allowed(str(outside_file)))

    def test_duplicate_dispatch_cache_and_release(self):
        """Duplicate dispatch with same bridge, chat, text, and media is suppressed, release unsuppresses."""
        bridge_id = "jarvis"
        chat_id = 9990001
        text = "Hello from agent"
        media = str(self.allowed_dir / "voice.ogg")

        # First dispatch -> not duplicate
        self.assertFalse(self.guard.is_duplicate_dispatch(bridge_id, chat_id, text, media_path=media))
        # Second immediate dispatch -> duplicate!
        self.assertTrue(self.guard.is_duplicate_dispatch(bridge_id, chat_id, text, media_path=media))

        # Releasing key allows immediate retry
        self.guard.release_dedup_key(bridge_id, chat_id, text, media_path=media)
        self.assertFalse(self.guard.is_duplicate_dispatch(bridge_id, chat_id, text, media_path=media))


class TestLocalGatewayServer(unittest.IsolatedAsyncioTestCase):
    """Integration test suite for LocalGatewayServer HTTP endpoints."""

    async def asyncSetUp(self):
        self.token = "c" * 32
        self.temp_dir = tempfile.TemporaryDirectory()
        self.allowed_dir = Path(self.temp_dir.name)
        # Use initial port in 48100+ range for tests to avoid collision
        self.server = LocalGatewayServer(
            bearer_token=self.token,
            initial_port=48100,
            allowed_media_dirs=[self.allowed_dir],
        )
        self.bound_port = await self.server.start()
        self.base_url = f"http://127.0.0.1:{self.bound_port}"
        self.auth_headers = {
            "Host": f"127.0.0.1:{self.bound_port}",
            "Authorization": f"Bearer {self.token}",
        }

    async def asyncTearDown(self):
        await self.server.stop()
        self.temp_dir.cleanup()

    async def test_server_binds_and_health_check(self):
        """GET /health returns 200 with valid headers."""
        async with aiohttp.ClientSession() as session:
            async with session.get(f"{self.base_url}/health", headers=self.auth_headers) as resp:
                self.assertEqual(resp.status, 200)
                data = await resp.json()
                self.assertEqual(data["status"], "ok")
                self.assertIn(data["version"], ["1.0.0", "1.1.0", "1.1.1", "1.1.2", "1.1.3", "1.2.0"])

    async def test_health_check_unauthorized(self):
        """GET /health without token returns 401."""
        async with aiohttp.ClientSession() as session:
            headers = {"Host": f"127.0.0.1:{self.bound_port}"}
            async with session.get(f"{self.base_url}/health", headers=headers) as resp:
                self.assertEqual(resp.status, 401)

    async def test_outbox_routing_success(self):
        """POST /api/v1/bridges/{bridge_id}/outbox dispatches to registered handler."""
        received_payloads = []

        async def mock_handler(payload: Dict[str, Any]) -> Dict[str, Any]:
            received_payloads.append(payload)
            return {"telegram_message_id": 101}

        self.server.register_bridge_handler("antigravity", mock_handler, allowed_chat_ids_provider=lambda: {123456})

        payload = {"chat_id": 123456, "text": "Testing REST bridge"}
        async with aiohttp.ClientSession() as session:
            async with session.post(
                f"{self.base_url}/api/v1/bridges/antigravity/outbox",
                json=payload,
                headers=self.auth_headers,
            ) as resp:
                self.assertEqual(resp.status, 200)
                data = await resp.json()
                self.assertEqual(data["status"], "dispatched")
                self.assertEqual(data["result"]["telegram_message_id"], 101)

        self.assertEqual(len(received_payloads), 1)
        self.assertEqual(received_payloads[0]["chat_id"], 123456)

    async def test_outbox_payload_validation(self):
        """Invalid JSON, non-dict payload or non-int chat_id returns 400 Bad Request."""
        self.server.register_bridge_handler("val", lambda p: asyncio.sleep(0, result={"ok": True}), allowed_chat_ids_provider=lambda: {123456})
        async with aiohttp.ClientSession() as session:
            # Non-dict payload
            async with session.post(
                f"{self.base_url}/api/v1/bridges/val/outbox",
                json=["not", "a", "dict"],
                headers=self.auth_headers,
            ) as resp:
                self.assertEqual(resp.status, 400)

            # Missing chat_id
            async with session.post(
                f"{self.base_url}/api/v1/bridges/val/outbox",
                json={"text": "hello"},
                headers=self.auth_headers,
            ) as resp:
                self.assertEqual(resp.status, 400)

            # Invalid non-int chat_id
            async with session.post(
                f"{self.base_url}/api/v1/bridges/val/outbox",
                json={"chat_id": "not_an_int", "text": "hello"},
                headers=self.auth_headers,
            ) as resp:
                self.assertEqual(resp.status, 400)

    async def test_outbox_media_keys_sandbox_validation_f01(self):
        """F-01: Verifies multi-key sandbox validation (photo, video, voice, document) blocks path traversal."""
        self.server.register_bridge_handler("sandbox_test", lambda p: asyncio.sleep(0, result={"ok": True}), allowed_chat_ids_provider=lambda: {123456})
        async with aiohttp.ClientSession() as session:
            for key in ("photo", "video", "voice", "document", "media_path"):
                payload = {"chat_id": 123456, "text": "test", key: "C:\\Windows\\System32\\cmd.exe"}
                async with session.post(
                    f"{self.base_url}/api/v1/bridges/sandbox_test/outbox",
                    json=payload,
                    headers=self.auth_headers,
                ) as resp:
                    self.assertEqual(resp.status, 403, f"Expected 403 Forbidden for unsafe path in '{key}'")
                    data = await resp.json()
                    self.assertEqual(data["status"], "forbidden")

    async def test_outbox_duplicate_suppression(self):
        """Sending the identical message twice triggers duplicate suppression."""
        async def mock_handler(payload: Dict[str, Any]) -> Dict[str, Any]:
            return {"status": "sent"}

        self.server.register_bridge_handler("bridge1", mock_handler, allowed_chat_ids_provider=lambda: {123})
        payload = {"chat_id": 123, "text": "Same text"}

        async with aiohttp.ClientSession() as session:
            # First send
            async with session.post(
                f"{self.base_url}/api/v1/bridges/bridge1/outbox",
                json=payload,
                headers=self.auth_headers,
            ) as r1:
                d1 = await r1.json()
                self.assertEqual(d1["status"], "dispatched")

            # Second send
            async with session.post(
                f"{self.base_url}/api/v1/bridges/bridge1/outbox",
                json=payload,
                headers=self.auth_headers,
            ) as r2:
                d2 = await r2.json()
                self.assertEqual(d2["status"], "duplicate_suppressed")

    async def test_outbox_dispatch_failure_releases_dedup_and_returns_502(self):
        """When bridge handler raises an exception, 502 is returned and dedup key is released for retry."""
        fail_count = 0

        async def failing_handler(payload: Dict[str, Any]) -> Dict[str, Any]:
            nonlocal fail_count
            fail_count += 1
            if fail_count == 1:
                raise ConnectionResetError("Telegram Bot API network timeout")
            return {"status": "success_on_retry"}

        self.server.register_bridge_handler("retry_bridge", failing_handler, allowed_chat_ids_provider=lambda: {777})
        payload = {"chat_id": 777, "text": "Retry message"}

        async with aiohttp.ClientSession() as session:
            # First attempt fails -> 502
            async with session.post(
                f"{self.base_url}/api/v1/bridges/retry_bridge/outbox",
                json=payload,
                headers=self.auth_headers,
            ) as r1:
                self.assertEqual(r1.status, 502)
                d1 = await r1.json()
                self.assertEqual(d1["status"], "dispatch_error")

            # Second attempt succeeds (NOT suppressed by dedup because it was released on failure!)
            async with session.post(
                f"{self.base_url}/api/v1/bridges/retry_bridge/outbox",
                json=payload,
                headers=self.auth_headers,
            ) as r2:
                self.assertEqual(r2.status, 200)
                d2 = await r2.json()
                self.assertEqual(d2["status"], "dispatched")
                self.assertEqual(d2["result"]["status"], "success_on_retry")

    async def test_stream_routing_and_not_implemented(self):
        """POST /api/v1/bridges/{bridge_id}/stream routes chunk or returns 501 if unsupported."""
        # 1. Bridge without streaming handler
        self.server.register_bridge_handler("no_stream", lambda p: asyncio.sleep(0, result={"ok": True}), allowed_chat_ids_provider=lambda: {123})

        payload = {"chat_id": 123, "chunk": "token", "is_final": False}
        async with aiohttp.ClientSession() as session:
            async with session.post(
                f"{self.base_url}/api/v1/bridges/no_stream/stream",
                json=payload,
                headers=self.auth_headers,
            ) as r1:
                self.assertEqual(r1.status, 501)

            # 2. Bridge with streaming handler
            received_chunks = []

            async def stream_handler(chunk_payload: Dict[str, Any]) -> Dict[str, Any]:
                received_chunks.append(chunk_payload["chunk"])
                return {"buffered_len": len(chunk_payload["chunk"])}

            self.server.register_bridge_handler(
                "has_stream",
                outbox_handler=lambda p: asyncio.sleep(0, result={"ok": True}),
                stream_handler=stream_handler,
                allowed_chat_ids_provider=lambda: {123, 456},
            )

            async with session.post(
                f"{self.base_url}/api/v1/bridges/has_stream/stream",
                json=payload,
                headers=self.auth_headers,
            ) as r2:
                self.assertEqual(r2.status, 200)
                d2 = await r2.json()
                self.assertEqual(d2["status"], "chunk_accepted")
                self.assertEqual(received_chunks, ["token"])

    async def test_cross_thread_loop_dispatch(self):
        """Bridge handler registered with an external worker thread's event loop dispatches without loop conflict."""
        worker_loop = asyncio.new_event_loop()
        worker_thread = threading.Thread(target=worker_loop.run_forever, daemon=True)
        worker_thread.start()

        try:
            executed_in_thread = None

            async def foreign_loop_handler(payload: Dict[str, Any]) -> Dict[str, Any]:
                nonlocal executed_in_thread
                executed_in_thread = threading.current_thread().name
                return {"received": payload["text"]}

            self.server.register_bridge_handler(
                "threaded_bridge",
                outbox_handler=foreign_loop_handler,
                loop=worker_loop,
                allowed_chat_ids_provider=lambda: {888},
            )

            payload = {"chat_id": 888, "text": "cross-thread payload"}
            async with aiohttp.ClientSession() as session:
                async with session.post(
                    f"{self.base_url}/api/v1/bridges/threaded_bridge/outbox",
                    json=payload,
                    headers=self.auth_headers,
                ) as resp:
                    self.assertEqual(resp.status, 200)
                    data = await resp.json()
                    self.assertEqual(data["result"]["received"], "cross-thread payload")
                    # Verified execution happened inside the worker thread
                    self.assertEqual(executed_in_thread, worker_thread.name)
        finally:
            worker_loop.call_soon_threadsafe(worker_loop.stop)
            worker_thread.join(timeout=2.0)

    async def test_outbox_forbidden_media_denied(self):
        """Attempting to dispatch a forbidden media path returns 403."""
        secret_file = self.allowed_dir / "secret.env"
        secret_file.write_text("KEY=123")

        self.server.register_bridge_handler("bridge2", lambda p: asyncio.sleep(0, result={"ok": True}), allowed_chat_ids_provider=lambda: {123})

        payload = {"chat_id": 123, "text": "Here is secret", "media_path": str(secret_file)}
        async with aiohttp.ClientSession() as session:
            async with session.post(
                f"{self.base_url}/api/v1/bridges/bridge2/outbox",
                json=payload,
                headers=self.auth_headers,
            ) as resp:
                self.assertEqual(resp.status, 403)
                data = await resp.json()
                self.assertIn("denied by security sandbox", data["error"])

    async def test_unknown_bridge_returns_404(self):
        """Requests to unregistered bridge returns 404."""
        payload = {"chat_id": 123, "text": "msg"}
        async with aiohttp.ClientSession() as session:
            async with session.post(
                f"{self.base_url}/api/v1/bridges/nonexistent/outbox",
                json=payload,
                headers=self.auth_headers,
            ) as resp:
                self.assertEqual(resp.status, 404)


if __name__ == "__main__":
    unittest.main()
