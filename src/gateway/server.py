"""
Local Gateway Server for Telegram Most v1.0.
Provides an authenticated, loopback-only REST API for agent environments
(Antigravity, Cursor, Claude Code, CLI) eliminating brittle private IPC.
"""

import logging
import asyncio
import threading
import time
from typing import Dict, Any, Callable, Awaitable, Optional, List, Tuple, Set
from pathlib import Path
from aiohttp import web

from .security import GatewaySecurityGuard

logger = logging.getLogger("TelegramMost.GatewayServer")


class LocalGatewayServer:
    """Master application-level HTTP gateway bound strictly to 127.0.0.1."""

    def __init__(
        self,
        bearer_token: str,
        initial_port: int = 41782,
        max_port_attempts: int = 15,
        allowed_media_dirs: Optional[List[Path]] = None,
    ):
        self.initial_port = initial_port
        self.max_port_attempts = max_port_attempts
        self.bound_port: Optional[int] = None
        self.bearer_token = bearer_token
        self.guard = GatewaySecurityGuard(
            bearer_token=bearer_token,
            port=initial_port,
            allowed_media_dirs=allowed_media_dirs,
        )

        self._lock = threading.Lock()
        self._app = web.Application(middlewares=[self._auth_middleware])
        self._runner: Optional[web.AppRunner] = None
        self._site: Optional[web.TCPSite] = None

        # Registry for bridges: bridge_id -> dict of handler callbacks + loop
        self._bridge_handlers: Dict[str, Dict[str, Any]] = {}
        # Inbound history & waiting long-poll listeners
        self._inbound_history: Dict[str, List[Dict[str, Any]]] = {}
        self._waiters: Dict[str, List[Tuple[asyncio.Future, Optional[int]]]] = {}
        self._server_loop: Optional[asyncio.AbstractEventLoop] = None

        self._setup_routes()

    @staticmethod
    def _chat_forbidden(entry: Dict[str, Any], chat_id: int) -> bool:
        """Fail-closed verification: blocks dispatch if chat_id is not authorized."""
        prov = entry.get("allowed_chats")
        allowed: Set[int] = set()
        if callable(prov):
            try:
                allowed = set(prov()) - {0, None}
            except Exception:
                allowed = set()
        elif entry.get("authorized_chat_ids"):
            allowed = set(entry["authorized_chat_ids"]) - {0, None}
        elif entry.get("allowed_user_id"):
            allowed = {entry["allowed_user_id"]} - {0, None}
        return not allowed or chat_id not in allowed

    def register_bridge_handler(
        self,
        bridge_id: str,
        outbox_handler: Callable[[Dict[str, Any]], Awaitable[Dict[str, Any]]],
        stream_handler: Optional[Callable[[Dict[str, Any]], Awaitable[Dict[str, Any]]]] = None,
        loop: Optional[asyncio.AbstractEventLoop] = None,
        confirmation_handler: Optional[Callable[[Dict[str, Any]], Awaitable[Dict[str, Any]]]] = None,
        allowed_user_id: Optional[int] = None,
        authorized_chat_ids: Optional[Set[int]] = None,
        allowed_chat_ids_provider: Optional[Callable[[], Set[int]]] = None,
    ) -> None:
        """Registers async dispatch handlers for a specific bridge ID."""
        with self._lock:
            self._bridge_handlers[bridge_id] = {
                "outbox": outbox_handler,
                "stream": stream_handler,
                "confirmation": confirmation_handler,
                "loop": loop,
                "allowed_user_id": allowed_user_id,
                "authorized_chat_ids": authorized_chat_ids or ({allowed_user_id} if allowed_user_id else None),
                "allowed_chats": allowed_chat_ids_provider or (
                    (lambda u=allowed_user_id, s=authorized_chat_ids: (s or ({u} if u else set())))
                ),
            }
        logger.info(f"Registered gateway route for bridge: {bridge_id}")

    def unregister_bridge_handler(self, bridge_id: str) -> None:
        """Unregisters handlers for a bridge."""
        with self._lock:
            if bridge_id in self._bridge_handlers:
                del self._bridge_handlers[bridge_id]
                logger.info(f"Unregistered gateway route for bridge: {bridge_id}")

    async def _invoke_bridge_callable(
        self,
        fn: Callable[..., Any],
        payload: Dict[str, Any],
        target_loop: Optional[asyncio.AbstractEventLoop] = None,
        timeout: float = 35.0,
    ) -> Any:
        """Invokes bridge handler, safely bridging event loops across threads if needed."""
        current_loop = asyncio.get_running_loop()
        if target_loop and target_loop is not current_loop and target_loop.is_running():
            future = asyncio.run_coroutine_threadsafe(fn(payload), target_loop)
            return await asyncio.wait_for(asyncio.wrap_future(future), timeout=timeout)
        res = fn(payload)
        if asyncio.iscoroutine(res):
            return await asyncio.wait_for(res, timeout=timeout)
        return res

    @web.middleware
    async def _auth_middleware(self, request: web.Request, handler: Callable) -> web.Response:
        """Validates DNS Rebinding, Origin CSRF and Bearer token on every request."""
        valid, status, msg = self.guard.verify_request_headers(request.headers)
        if not valid:
            return web.json_response({"error": msg, "status": "forbidden"}, status=status)
        return await handler(request)

    def _setup_routes(self) -> None:
        """Configures HTTP endpoints."""
        self._app.router.add_get("/health", self._handle_health)
        self._app.router.add_post("/api/v1/bridges/{bridge_id}/outbox", self._handle_outbox)
        self._app.router.add_post("/api/v1/bridges/{bridge_id}/stream", self._handle_stream)
        self._app.router.add_post("/api/v1/bridges/{bridge_id}/ask_confirmation", self._handle_ask_confirmation)
        self._app.router.add_post("/api/v1/bridges/{bridge_id}/inbound", self._handle_inbound)
        self._app.router.add_post("/api/v1/bridges/{bridge_id}/wait_message", self._handle_wait_message)
        self._app.router.add_get("/api/v1/bridges/{bridge_id}/wait_message", self._handle_wait_message)

    async def _handle_health(self, request: web.Request) -> web.Response:
        """Health check endpoint."""
        with self._lock:
            active = list(self._bridge_handlers.keys())
        return web.json_response({
            "status": "ok",
            "version": "1.2.0",
            "port": self.bound_port,
            "active_bridges": active,
        })

    async def _handle_outbox(self, request: web.Request) -> web.Response:
        """Dispatches an outbound message to Telegram."""
        bridge_id = request.match_info.get("bridge_id", "")
        with self._lock:
            bridge_entry = self._bridge_handlers.get(bridge_id)

        if not bridge_entry:
            return web.json_response(
                {"error": f"Bridge '{bridge_id}' not found or inactive.", "status": "not_found"},
                status=404,
            )

        try:
            payload = await request.json()
        except Exception:
            return web.json_response({"error": "Invalid JSON body.", "status": "bad_request"}, status=400)

        if not isinstance(payload, dict):
            return web.json_response({"error": "Payload must be a JSON object.", "status": "bad_request"}, status=400)

        raw_chat_id = payload.get("chat_id")
        if raw_chat_id is None:
            return web.json_response({"error": "Missing required field: chat_id", "status": "bad_request"}, status=400)

        try:
            chat_id = int(raw_chat_id)
        except (ValueError, TypeError):
            return web.json_response({"error": "Invalid chat_id: must be an integer.", "status": "bad_request"}, status=400)

        text = str(payload.get("text", ""))
        # F-01: Multi-key sandbox validation for all media fields
        media_keys = ("media_path", "photo", "video", "voice", "document")
        for m_key in media_keys:
            val = payload.get(m_key)
            if not val:
                continue
            if not isinstance(val, str) or not self.guard.is_media_path_allowed(val):
                return web.json_response(
                    {"error": f"Media path in '{m_key}' is denied by security sandbox.", "status": "forbidden"},
                    status=403,
                )

        # F-05 / R-3: Enforce fail-closed chat_id verification
        if self._chat_forbidden(bridge_entry, chat_id):
            logger.warning(f"Gateway: unauthorized target chat_id {chat_id} rejected for bridge '{bridge_id}'")
            return web.json_response({"error": "Unauthorized target chat_id.", "status": "forbidden"}, status=403)

        media_path = payload.get("media_path")

        # Deduplicate check
        if self.guard.is_duplicate_dispatch(bridge_id, chat_id, text, media_path=media_path):
            logger.info(f"Gateway: suppressed duplicate message for bridge {bridge_id}, chat {chat_id}")
            return web.json_response({
                "status": "duplicate_suppressed",
                "message": "Duplicate dispatch within TTL suppressed.",
            })

        handler = bridge_entry.get("outbox")
        if not handler:
            self.guard.release_dedup_key(bridge_id, chat_id, text, media_path=media_path)
            return web.json_response({"error": "Outbox handler not implemented.", "status": "not_implemented"}, status=501)

        target_loop = bridge_entry.get("loop")
        try:
            result = await self._invoke_bridge_callable(handler, payload, target_loop)
            return web.json_response({"status": "dispatched", "result": result})
        except Exception as ex:
            self.guard.release_dedup_key(bridge_id, chat_id, text, media_path=media_path)
            logger.exception(f"Bridge dispatch failed: {ex}")
            return web.json_response(
                {"error": "Bridge outbox dispatch failed.", "status": "dispatch_error"},
                status=502,
            )

    async def _handle_stream(self, request: web.Request) -> web.Response:
        """Handles streaming chunks to Telegram via active streaming session."""
        bridge_id = request.match_info.get("bridge_id", "")
        with self._lock:
            bridge_entry = self._bridge_handlers.get(bridge_id)

        if not bridge_entry:
            return web.json_response(
                {"error": f"Bridge '{bridge_id}' not found or inactive.", "status": "not_found"},
                status=404,
            )

        try:
            payload = await request.json()
        except Exception:
            return web.json_response({"error": "Invalid JSON body.", "status": "bad_request"}, status=400)

        if not isinstance(payload, dict):
            return web.json_response({"error": "Payload must be a JSON object.", "status": "bad_request"}, status=400)

        raw_chat_id = payload.get("chat_id")
        if raw_chat_id is None:
            return web.json_response({"error": "Missing required field: chat_id", "status": "bad_request"}, status=400)

        try:
            chat_id = int(raw_chat_id)
        except (ValueError, TypeError):
            return web.json_response({"error": "Invalid chat_id: must be an integer.", "status": "bad_request"}, status=400)

        # F-05 / R-3: Enforce fail-closed chat_id verification
        if self._chat_forbidden(bridge_entry, chat_id):
            logger.warning(f"Gateway stream: unauthorized target chat_id {chat_id} rejected for bridge '{bridge_id}'")
            return web.json_response({"error": "Unauthorized target chat_id.", "status": "forbidden"}, status=403)

        handler = bridge_entry.get("stream")
        if not handler:
            return web.json_response(
                {"error": "Streaming handler not implemented for this bridge.", "status": "not_implemented"},
                status=501,
            )

        target_loop = bridge_entry.get("loop")
        try:
            result = await self._invoke_bridge_callable(handler, payload, target_loop)
            return web.json_response({"status": "chunk_accepted", "result": result})
        except Exception as ex:
            logger.exception(f"Bridge stream dispatch failed: {ex}")
            return web.json_response(
                {"error": "Bridge stream dispatch failed.", "status": "dispatch_error"},
                status=502,
            )

    async def _handle_ask_confirmation(self, request: web.Request) -> web.Response:
        """Human-in-the-Loop approval gate endpoint (v1.2.0)."""
        bridge_id = request.match_info.get("bridge_id", "")
        with self._lock:
            bridge_entry = self._bridge_handlers.get(bridge_id)

        if not bridge_entry:
            return web.json_response(
                {"error": f"Bridge '{bridge_id}' not found.", "status": "not_found"},
                status=404,
            )

        handler = bridge_entry.get("confirmation")
        if not handler:
            return web.json_response(
                {"error": f"Confirmation handler not registered for bridge '{bridge_id}'.", "status": "not_implemented"},
                status=501,
            )

        try:
            payload = await request.json()
        except Exception:
            return web.json_response({"error": "Malformed JSON payload.", "status": "bad_request"}, status=400)

        if not isinstance(payload, dict):
            return web.json_response({"error": "Payload must be a JSON object.", "status": "bad_request"}, status=400)

        raw_chat_id = payload.get("chat_id")
        if raw_chat_id is not None:
            try:
                chat_id = int(raw_chat_id)
                if self._chat_forbidden(bridge_entry, chat_id):
                    logger.warning(f"Gateway confirmation: unauthorized target chat_id {chat_id} rejected for bridge '{bridge_id}'")
                    return web.json_response({"error": "Unauthorized target chat_id.", "status": "forbidden"}, status=403)
            except (ValueError, TypeError):
                return web.json_response({"error": "Invalid chat_id: must be an integer.", "status": "bad_request"}, status=400)

        try:
            timeout_sec = max(1.0, min(600.0, float(payload.get("timeout_sec", 180.0))))
        except (ValueError, TypeError):
            timeout_sec = 180.0
        target_loop = bridge_entry.get("loop")

        try:
            result = await self._invoke_bridge_callable(
                handler,
                payload,
                target_loop=target_loop,
                timeout=timeout_sec + 10.0,
            )
            return web.json_response(result)
        except asyncio.TimeoutError:
            return web.json_response({
                "status": "timeout",
                "approved": False,
                "timed_out": True,
                "message": "Confirmation timed out without user interaction."
            })
        except Exception as ex:
            logger.exception(f"Bridge confirmation dispatch failed: {ex}")
            return web.json_response(
                {"error": "Bridge confirmation dispatch failed.", "status": "dispatch_error"},
                status=502,
            )

    def notify_inbound(self, bridge_id: str, message: Dict[str, Any]) -> None:
        """Thread-safe notification of inbound messages from Telegram to long-poll waiters."""
        with self._lock:
            if bridge_id not in self._inbound_history:
                self._inbound_history[bridge_id] = []

            now = time.time()
            if "timestamp" not in message:
                message["timestamp"] = now

            # Retain up to 50 recent messages within 300 seconds TTL
            self._inbound_history[bridge_id] = [
                m for m in self._inbound_history[bridge_id]
                if now - m.get("timestamp", now) < 300.0
            ]
            self._inbound_history[bridge_id].append(message)
            if len(self._inbound_history[bridge_id]) > 50:
                self._inbound_history[bridge_id] = self._inbound_history[bridge_id][-50:]

            target_chat_id = message.get("chat_id")
            waiters = self._waiters.get(bridge_id, [])
            remaining_waiters = []

            for fut, filter_chat_id in waiters:
                if fut.done():
                    continue
                if filter_chat_id is None or filter_chat_id == target_chat_id:
                    if self._server_loop and self._server_loop.is_running():
                        self._server_loop.call_soon_threadsafe(
                            lambda f=fut, m=message: not f.done() and f.set_result(m)
                        )
                    else:
                        if not fut.done():
                            fut.set_result(message)
                else:
                    remaining_waiters.append((fut, filter_chat_id))

            self._waiters[bridge_id] = remaining_waiters

    async def _handle_wait_message(self, request: web.Request) -> web.Response:
        """Long-polls for the next inbound Telegram message."""
        bridge_id = request.match_info.get("bridge_id", "")
        with self._lock:
            bridge_entry = self._bridge_handlers.get(bridge_id)

        if not bridge_entry:
            return web.json_response(
                {"error": f"Bridge '{bridge_id}' not found or inactive.", "status": "not_found"},
                status=404,
            )

        payload: Dict[str, Any] = {}
        if request.can_read_body:
            try:
                payload = await request.json()
            except Exception:
                payload = {}

        timeout_sec = 300
        chat_id_filter: Optional[int] = None
        since_ts: Optional[float] = None

        raw_timeout = payload.get("timeout_sec") if isinstance(payload, dict) else None
        if raw_timeout is None:
            raw_timeout = request.query.get("timeout_sec")
        if raw_timeout is not None:
            try:
                timeout_sec = max(1, min(300, int(raw_timeout)))
            except (ValueError, TypeError):
                pass

        raw_chat = payload.get("chat_id") if isinstance(payload, dict) else None
        if raw_chat is None:
            raw_chat = request.query.get("chat_id")
        if raw_chat is not None:
            try:
                chat_id_filter = int(raw_chat)
            except (ValueError, TypeError):
                pass

        raw_since = payload.get("since_ts") if isinstance(payload, dict) else None
        if raw_since is None:
            raw_since = request.query.get("since_ts")
        if raw_since is not None:
            try:
                since_ts = float(raw_since)
            except (ValueError, TypeError):
                pass

        # Check if an unconsumed matching message already exists
        with self._lock:
            history = self._inbound_history.get(bridge_id, [])
            matching = [
                m for m in history
                if (chat_id_filter is None or m.get("chat_id") == chat_id_filter)
                and (since_ts is None or m.get("timestamp", 0) > since_ts)
            ]
            if matching:
                msg = matching[0]
                try:
                    self._inbound_history[bridge_id].remove(msg)
                except ValueError:
                    pass
                return web.json_response({"status": "received", "message": msg})

            current_loop = asyncio.get_running_loop()
            fut = current_loop.create_future()
            if bridge_id not in self._waiters:
                self._waiters[bridge_id] = []
            self._waiters[bridge_id].append((fut, chat_id_filter))

        try:
            msg = await asyncio.wait_for(fut, timeout=float(timeout_sec))
            with self._lock:
                if bridge_id in self._inbound_history and msg in self._inbound_history[bridge_id]:
                    try:
                        self._inbound_history[bridge_id].remove(msg)
                    except ValueError:
                        pass
            return web.json_response({"status": "received", "message": msg})
        except asyncio.TimeoutError:
            return web.json_response({"status": "timeout", "message": None, "note": "No message received within timeout."})
        finally:
            with self._lock:
                if bridge_id in self._waiters:
                    self._waiters[bridge_id] = [w for w in self._waiters[bridge_id] if w[0] is not fut]

    async def _handle_inbound(self, request: web.Request) -> web.Response:
        """Receives incoming message notification or synthetic injection."""
        bridge_id = request.match_info.get("bridge_id", "")
        with self._lock:
            bridge_entry = self._bridge_handlers.get(bridge_id)

        if not bridge_entry:
            return web.json_response({"error": f"Bridge '{bridge_id}' not found.", "status": "not_found"}, status=404)

        try:
            payload = await request.json()
        except Exception:
            return web.json_response({"error": "Invalid JSON body.", "status": "bad_request"}, status=400)

        if isinstance(payload, dict):
            if "timestamp" not in payload:
                payload["timestamp"] = time.time()
            if "bridge_id" not in payload:
                payload["bridge_id"] = bridge_id
            payload["synthetic"] = True
            self.notify_inbound(bridge_id, payload)

        return web.json_response({"status": "accepted", "payload_echo": payload})

    async def start(self) -> int:
        """Starts the server on loopback 127.0.0.1, scanning available ports."""
        self._server_loop = asyncio.get_running_loop()
        self._runner = web.AppRunner(self._app, handle_signals=False)
        await self._runner.setup()

        for port_offset in range(self.max_port_attempts):
            candidate_port = self.initial_port + port_offset
            try:
                self._site = web.TCPSite(self._runner, host="127.0.0.1", port=candidate_port)
                await self._site.start()
                self.bound_port = candidate_port
                self.guard.update_bound_port(candidate_port)
                logger.info(f"LocalGatewayServer successfully bound to 127.0.0.1:{candidate_port}")
                return candidate_port
            except OSError as ex:
                logger.debug(f"Port {candidate_port} busy ({ex}), trying next...")
                continue

        # If all attempts failed, cleanly cleanup runner
        if self._runner:
            await self._runner.cleanup()
            self._runner = None

        raise RuntimeError(f"Failed to bind LocalGatewayServer in port range {self.initial_port}..{self.initial_port + self.max_port_attempts}")

    async def stop(self) -> None:
        """Gracefully shuts down the gateway runner."""
        if self._runner:
            await self._runner.cleanup()
            self._runner = None
            self._site = None
            self.bound_port = None
            logger.info("LocalGatewayServer stopped cleanly.")
