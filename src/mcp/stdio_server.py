#!/usr/bin/env python3
"""
Thin STDIO Proxy for Model Context Protocol (MCP) v1.0 / v1.1.
Enables AI agent environments (Google Antigravity, Cursor, Claude Code, Windsurf)
to communicate with Telegram Most via standard I/O JSON-RPC 2.0 without
violating single-instance locks or needing direct repository/disk access.
"""

import sys
import os
import json
import logging
import argparse
import urllib.request
import urllib.error
from pathlib import Path
from typing import Dict, Any, Optional, List, Tuple

# Module logger (configured in main() to prevent side effects on module import)
logger = logging.getLogger("TelegramMost.McpProxy")


class StdioMcpServer:
    """
    Stateless, lightweight MCP stdio proxy communicating with LocalGatewayServer
    via loopback REST API (127.0.0.1).
    """

    PROTOCOL_VERSION = "2024-11-05"
    SERVER_NAME = "telegram-most-mcp"
    SERVER_VERSION = "1.2.0"

    def __init__(
        self,
        port: Optional[int] = None,
        token: Optional[str] = None,
        bridge_id: Optional[str] = None,
        agent_env_path: Optional[Path] = None,
        timeout: float = 30.0,
    ):
        self.port = port
        self.token = token
        self.bridge_id = bridge_id or os.environ.get("TELEGRAM_BRIDGE_ID", "default")
        self.agent_env_path = agent_env_path
        self.default_timeout = timeout

        # Resolve credentials if not provided explicitly
        self._resolve_credentials()

    def _resolve_credentials(self) -> None:
        """Resolves gateway port and token from CLI, env vars, or agent_env.json."""
        if not self.port and "GATEWAY_PORT" in os.environ:
            try:
                self.port = int(os.environ["GATEWAY_PORT"])
            except ValueError:
                pass

        if not self.token and "GATEWAY_TOKEN" in os.environ:
            self.token = os.environ["GATEWAY_TOKEN"].strip()

        # If still missing, discover from candidate agent_env files
        if not self.port or not self.token:
            candidate_files = []
            if self.agent_env_path:
                candidate_files.append(Path(self.agent_env_path))

            # Candidate paths
            candidate_files.extend([
                Path.cwd() / f"agent_env_{self.bridge_id}.json",
                Path.cwd() / "agent_env.json",
                Path.home() / ".gemini" / "antigravity" / "agent_env.json",
                Path(os.environ.get("LOCALAPPDATA", "")) / "TelegramMost" / "config" / "agent_env.json",
                Path(os.environ.get("LOCALAPPDATA", "")) / "TelegramMost" / f"agent_env_{self.bridge_id}.json",
                Path(os.environ.get("APPDATA", "")) / "TelegramMost" / f"agent_env_{self.bridge_id}.json",
                Path(os.environ.get("APPDATA", "")) / "TelegramMost" / "agent_env.json",
            ])

            for cand in candidate_files:
                if cand and cand.is_file():
                    try:
                        with open(cand, "r", encoding="utf-8") as f:
                            data = json.load(f)
                            if not self.port and "GATEWAY_PORT" in data:
                                self.port = int(data["GATEWAY_PORT"])
                            if not self.token and "GATEWAY_TOKEN" in data:
                                self.token = str(data["GATEWAY_TOKEN"]).strip()
                            if self.port and self.token:
                                self.agent_env_path = cand
                                logger.info(f"Loaded credentials from: {cand}")
                                break
                    except Exception as e:
                        logger.debug(f"Failed to read credentials from {cand}: {e}")

        if not self.port:
            self.port = 41782  # default fallback
        if not self.token:
            logger.warning("No GATEWAY_TOKEN found. Local gateway requests will likely fail authentication.")

    def _send_gateway_request(
        self,
        method: str,
        path: str,
        payload: Optional[Dict[str, Any]] = None,
        timeout: Optional[float] = None,
    ) -> Tuple[bool, Any]:
        """
        Executes HTTP request to LocalGatewayServer using urllib (zero external dependencies).
        Returns (success, parsed_json_or_error_string).
        """
        req_timeout = timeout or self.default_timeout

        for attempt in (1, 2):
            url = f"http://127.0.0.1:{self.port}{path}"
            headers = {
                "Host": f"127.0.0.1:{self.port}",
                "Content-Type": "application/json",
            }
            if self.token:
                headers["Authorization"] = f"Bearer {self.token}"

            data_bytes = None
            if payload is not None:
                data_bytes = json.dumps(payload).encode("utf-8")

            req = urllib.request.Request(url, data=data_bytes, headers=headers, method=method)

            try:
                with urllib.request.urlopen(req, timeout=req_timeout) as resp:
                    resp_bytes = resp.read()
                    try:
                        return True, json.loads(resp_bytes.decode("utf-8"))
                    except Exception:
                        return True, resp_bytes.decode("utf-8")
            except urllib.error.HTTPError as he:
                err_body = he.read().decode("utf-8", errors="replace")
                try:
                    err_json = json.loads(err_body)
                    err_msg = err_json.get("error", err_body)
                except Exception:
                    err_msg = err_body

                if he.code == 401 and attempt == 1:
                    logger.warning("Gateway returned 401 Unauthorized. Reloading credentials and retrying...")
                    self.token = None
                    self._resolve_credentials()
                    continue

                return False, f"HTTP {he.code} Error: {err_msg}"
            except urllib.error.URLError as ue:
                if attempt == 1 and "refused" in str(ue).lower():
                    logger.warning("Connection refused on current port. Re-discovering credentials...")
                    self.port = None
                    self._resolve_credentials()
                    continue
                return False, f"Gateway connection error: {ue.reason}. Ensure Telegram Most is running on 127.0.0.1:{self.port}."
            except Exception as ex:
                return False, f"Unexpected request exception: {ex}"

        return False, "Failed to reach Telegram Most gateway after retry."

    def get_tools_manifest(self) -> List[Dict[str, Any]]:
        """Returns MCP tool definitions."""
        return [
            {
                "name": "telegram_send_message",
                "description": "Send a text message to a Telegram chat via Telegram Most gateway.",
                "inputSchema": {
                    "type": "object",
                    "properties": {
                        "chat_id": {
                            "type": ["integer", "string"],
                            "description": "Target Telegram chat ID.",
                        },
                        "text": {
                            "type": "string",
                            "description": "The message text to send.",
                        },
                        "reply_to_message_id": {
                            "type": "integer",
                            "description": "Optional Telegram message ID to reply to.",
                        },
                        "bridge_id": {
                            "type": "string",
                            "description": "Optional bridge ID (defaults to active bridge).",
                        },
                    },
                    "required": ["chat_id", "text"],
                },
            },
            {
                "name": "telegram_send_media",
                "description": "Send a media file (photo, video, voice, audio, document) to a Telegram chat via Telegram Most gateway.",
                "inputSchema": {
                    "type": "object",
                    "properties": {
                        "chat_id": {
                            "type": ["integer", "string"],
                            "description": "Target Telegram chat ID.",
                        },
                        "media_path": {
                            "type": "string",
                            "description": "Absolute path to media file (must reside in allowed outbox/temp directory).",
                        },
                        "caption": {
                            "type": "string",
                            "description": "Optional caption for the media.",
                        },
                        "media_type": {
                            "type": "string",
                            "description": "Optional media type: 'photo', 'video', 'voice', 'document'.",
                        },
                        "bridge_id": {
                            "type": "string",
                            "description": "Optional bridge ID (defaults to active bridge).",
                        },
                    },
                    "required": ["chat_id", "media_path"],
                },
            },
            {
                "name": "telegram_stream_token",
                "description": "Stream an incremental token or text chunk in real-time to a Telegram message with adaptive debouncing and code-fence balancing.",
                "inputSchema": {
                    "type": "object",
                    "properties": {
                        "chat_id": {
                            "type": ["integer", "string"],
                            "description": "Target Telegram chat ID.",
                        },
                        "chunk": {
                            "type": "string",
                            "description": "Incremental text chunk to stream.",
                        },
                        "is_final": {
                            "type": "boolean",
                            "description": "True if this is the final chunk that seals the message.",
                            "default": False,
                        },
                        "bridge_id": {
                            "type": "string",
                            "description": "Optional bridge ID (defaults to active bridge).",
                        },
                    },
                    "required": ["chat_id", "chunk"],
                },
            },
            {
                "name": "telegram_wait_next_message",
                "description": "Wait (long-poll) for the next inbound message from Telegram. Essential for inbound wake-up and interactive multi-turn agent conversations without polling.",
                "inputSchema": {
                    "type": "object",
                    "properties": {
                        "timeout_sec": {
                            "type": "integer",
                            "description": "Long-poll timeout in seconds (default: 300, max: 300).",
                            "default": 300,
                        },
                        "chat_id": {
                            "type": ["integer", "string"],
                            "description": "Optional Telegram chat ID filter.",
                        },
                        "bridge_id": {
                            "type": "string",
                            "description": "Optional bridge ID (defaults to active bridge).",
                        },
                    },
                },
            },
            {
                "name": "telegram_ask_confirmation",
                "description": "Request interactive Human-in-the-Loop (HITL) approval from user in Telegram with inline buttons [✅ Разрешить] / [❌ Отклонить]. Awaits user decision asynchronously.",
                "inputSchema": {
                    "type": "object",
                    "properties": {
                        "prompt": {
                            "type": "string",
                            "description": "Text prompt or question describing the action requiring user approval.",
                        },
                        "action_details": {
                            "type": "string",
                            "description": "Optional detailed technical context, command or parameters for the action.",
                        },
                        "timeout_sec": {
                            "type": "integer",
                            "description": "Waiting timeout in seconds before auto-expiring (default: 180, min: 10, max: 600).",
                            "default": 180,
                        },
                        "chat_id": {
                            "type": ["integer", "string"],
                            "description": "Optional Telegram chat ID (defaults to paired user).",
                        },
                        "bridge_id": {
                            "type": "string",
                            "description": "Optional bridge ID (defaults to active bridge).",
                        },
                    },
                    "required": ["prompt"],
                },
            },
            {
                "name": "telegram_get_status",
                "description": "Get health status, active bridges and bound port of the Telegram Most master gateway.",
                "inputSchema": {
                    "type": "object",
                    "properties": {
                        "bridge_id": {
                            "type": "string",
                            "description": "Optional bridge ID to inspect.",
                        },
                    },
                },
            },
        ]

    def handle_tool_call(self, name: str, arguments: Dict[str, Any]) -> Dict[str, Any]:
        """Executes tool call and formats into MCP standard result."""
        bridge = arguments.get("bridge_id") or self.bridge_id

        if name == "telegram_send_message":
            chat_id = arguments.get("chat_id")
            text = arguments.get("text", "")
            payload: Dict[str, Any] = {"chat_id": chat_id, "text": text}
            if "reply_to_message_id" in arguments:
                payload["reply_to_message_id"] = arguments["reply_to_message_id"]

            ok, res = self._send_gateway_request(
                "POST", f"/api/v1/bridges/{bridge}/outbox", payload=payload
            )
            if ok:
                return {
                    "content": [{"type": "text", "text": f"Message sent successfully: {json.dumps(res, ensure_ascii=False)}"}],
                    "isError": False,
                }
            return {"content": [{"type": "text", "text": str(res)}], "isError": True}

        elif name == "telegram_send_media":
            chat_id = arguments.get("chat_id")
            media_path = arguments.get("media_path")
            caption = arguments.get("caption", "")
            media_type = arguments.get("media_type")

            payload = {
                "chat_id": chat_id,
                "media_path": media_path,
                "caption": caption,
            }
            if media_type:
                payload["type"] = media_type

            ok, res = self._send_gateway_request(
                "POST", f"/api/v1/bridges/{bridge}/outbox", payload=payload
            )
            if ok:
                return {
                    "content": [{"type": "text", "text": f"Media dispatched successfully: {json.dumps(res, ensure_ascii=False)}"}],
                    "isError": False,
                }
            return {"content": [{"type": "text", "text": str(res)}], "isError": True}

        elif name == "telegram_stream_token":
            chat_id = arguments.get("chat_id")
            chunk = arguments.get("chunk", "")
            is_final = bool(arguments.get("is_final", False))

            payload = {
                "chat_id": chat_id,
                "chunk": chunk,
                "is_final": is_final,
            }

            ok, res = self._send_gateway_request(
                "POST", f"/api/v1/bridges/{bridge}/stream", payload=payload
            )
            if ok:
                return {
                    "content": [{"type": "text", "text": f"Stream chunk accepted: {json.dumps(res, ensure_ascii=False)}"}],
                    "isError": False,
                }
            return {"content": [{"type": "text", "text": str(res)}], "isError": True}

        elif name == "telegram_wait_next_message":
            timeout_sec = arguments.get("timeout_sec", 300)
            chat_id = arguments.get("chat_id")
            payload = {"timeout_sec": timeout_sec}
            if chat_id is not None:
                payload["chat_id"] = chat_id

            # Request timeout should be slightly longer than long-poll timeout
            req_timeout = float(timeout_sec) + 10.0
            ok, res = self._send_gateway_request(
                "POST",
                f"/api/v1/bridges/{bridge}/wait_message",
                payload=payload,
                timeout=req_timeout,
            )
            if ok:
                return {
                    "content": [{"type": "text", "text": json.dumps(res, ensure_ascii=False, indent=2)}],
                    "isError": False,
                }
            return {"content": [{"type": "text", "text": str(res)}], "isError": True}

        elif name == "telegram_ask_confirmation":
            prompt = arguments.get("prompt", "")
            action_details = arguments.get("action_details")
            timeout_sec = arguments.get("timeout_sec", 180)
            chat_id = arguments.get("chat_id")

            payload = {
                "prompt": prompt,
                "timeout_sec": timeout_sec,
            }
            if action_details is not None:
                payload["action_details"] = action_details
            if chat_id is not None:
                payload["chat_id"] = chat_id

            req_timeout = float(timeout_sec) + 10.0
            ok, res = self._send_gateway_request(
                "POST",
                f"/api/v1/bridges/{bridge}/ask_confirmation",
                payload=payload,
                timeout=req_timeout,
            )
            if ok:
                return {
                    "content": [{"type": "text", "text": json.dumps(res, ensure_ascii=False, indent=2)}],
                    "isError": False,
                }
            return {"content": [{"type": "text", "text": str(res)}], "isError": True}

        elif name == "telegram_get_status":
            ok, res = self._send_gateway_request("GET", "/health")
            if ok:
                return {
                    "content": [{"type": "text", "text": json.dumps(res, ensure_ascii=False, indent=2)}],
                    "isError": False,
                }
            return {"content": [{"type": "text", "text": str(res)}], "isError": True}

        else:
            return {
                "content": [{"type": "text", "text": f"Unknown tool: '{name}'"}],
                "isError": True,
            }

    def dispatch_json_rpc(self, request: Dict[str, Any]) -> Optional[Dict[str, Any]]:
        """Processes a single JSON-RPC 2.0 message."""
        req_id = request.get("id")
        method = request.get("method")
        params = request.get("params", {})

        if method == "initialize":
            return {
                "jsonrpc": "2.0",
                "id": req_id,
                "result": {
                    "protocolVersion": self.PROTOCOL_VERSION,
                    "serverInfo": {
                        "name": self.SERVER_NAME,
                        "version": self.SERVER_VERSION,
                    },
                    "capabilities": {
                        "tools": {},
                    },
                },
            }

        elif method == "notifications/initialized":
            # Client acknowledgement notification; no response needed
            logger.info("Client MCP session initialized.")
            return None

        elif method == "ping":
            return {
                "jsonrpc": "2.0",
                "id": req_id,
                "result": {},
            }

        elif method == "tools/list":
            return {
                "jsonrpc": "2.0",
                "id": req_id,
                "result": {
                    "tools": self.get_tools_manifest(),
                },
            }

        elif method == "tools/call":
            tool_name = params.get("name", "")
            tool_args = params.get("arguments", {})
            call_result = self.handle_tool_call(tool_name, tool_args)
            return {
                "jsonrpc": "2.0",
                "id": req_id,
                "result": call_result,
            }

        else:
            if req_id is not None:
                return {
                    "jsonrpc": "2.0",
                    "id": req_id,
                    "error": {
                        "code": -32601,
                        "message": f"Method not found: '{method}'",
                    },
                }
            return None

    def run_stdio_loop(self) -> None:
        """Runs the main stdio loop reading JSON-RPC requests from stdin."""
        logger.info(f"Starting {self.SERVER_NAME} v{self.SERVER_VERSION} on stdio (target gateway 127.0.0.1:{self.port})...")

        stdin = sys.stdin
        stdout = sys.stdout

        while True:
            try:
                line = stdin.readline()
                if not line:
                    logger.info("Stdin EOF encountered. Exiting stdio loop.")
                    break

                line_str = line.strip()
                if not line_str:
                    continue

                # Handle LSP / Content-Length header framing if present
                if line_str.startswith("Content-Length:"):
                    try:
                        content_len = int(line_str.split(":", 1)[1].strip())
                        # Read empty line delimiter
                        empty_line = stdin.readline()
                        body = stdin.read(content_len)
                        req_data = json.loads(body)
                    except Exception as e:
                        logger.error(f"Failed parsing Content-Length frame: {e}")
                        continue
                else:
                    try:
                        req_data = json.loads(line_str)
                    except Exception as pe:
                        logger.warning(f"Malformed JSON on stdin: {pe}")
                        continue

                response = self.dispatch_json_rpc(req_data)
                if response is not None:
                    out_line = json.dumps(response, ensure_ascii=False)
                    stdout.write(out_line + "\n")
                    stdout.flush()

            except (KeyboardInterrupt, BrokenPipeError):
                logger.info("Interrupted. Exiting stdio loop.")
                break
            except Exception as ex:
                logger.exception(f"Unhandled error in stdio loop: {ex}")

    @classmethod
    def main(cls) -> None:
        """CLI entry point."""
        # Log all diagnostic output strictly to stderr so stdout remains clean JSON-RPC
        logging.basicConfig(
            level=logging.INFO,
            format="[%(asctime)s] [MCP-Proxy] [%(levelname)s]: %(message)s",
            stream=sys.stderr,
        )

        parser = argparse.ArgumentParser(description="Telegram Most MCP Thin STDIO Proxy")
        parser.add_argument("--port", type=int, default=None, help="Local gateway server port")
        parser.add_argument("--token", type=str, default=None, help="Bearer authorization token")
        parser.add_argument("--bridge-id", type=str, default=None, help="Target bridge ID")
        parser.add_argument("--agent-env", type=str, default=None, help="Path to agent_env.json")
        parser.add_argument("--timeout", type=float, default=30.0, help="HTTP request timeout in seconds")

        args = parser.parse_args()

        env_path = Path(args.agent_env) if args.agent_env else None
        server = cls(
            port=args.port,
            token=args.token,
            bridge_id=args.bridge_id,
            agent_env_path=env_path,
            timeout=args.timeout,
        )
        server.run_stdio_loop()


if __name__ == "__main__":
    StdioMcpServer.main()
