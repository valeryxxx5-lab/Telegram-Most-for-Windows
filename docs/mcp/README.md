# Telegram Most — Model Context Protocol (MCP) Integration Guide

## Overview

Telegram Most v1.0 / v1.1 includes a high-performance, stateless **Thin STDIO Proxy** implementing the [Model Context Protocol (MCP)](https://modelcontextprotocol.io/) specification (2024-11-05).

The Thin Proxy allows any modern AI agent environment (**Google Antigravity**, **Cursor IDE**, **Claude Code**, **Windsurf**, etc.) to communicate with Telegram through standard I/O (JSON-RPC 2.0).

### Key Architectural Advantages
1. **Zero-Mock & Zero-Disk Contention:** Stateless proxy communicating directly with the `TelegramMost` master daemon via loopback HTTP (`127.0.0.1`).
2. **Bypasses Single-Instance Locks:** IDEs launch an MCP process per window; the Thin Proxy does not acquire mutexes or open SQLite/session files, completely eliminating lock contention and Telegram 409 errors.
3. **Inbound Wake-Up (`telegram_wait_next_message`):** Resolves MCP protocol asymmetry. Agents can long-poll for inbound Telegram messages without busy-waiting loops.
4. **Resilient Auto-Discovery:** Reads `agent_env.json` dynamically and automatically re-discovers credentials if Telegram Most restarts on a different port.

---

## Available MCP Tools

### 1. `telegram_send_message`
Sends a text message to a Telegram chat.
* **Parameters:**
  * `chat_id` (integer or string, required): Target Telegram chat ID.
  * `text` (string, required): Message text.
  * `reply_to_message_id` (integer, optional): Telegram message ID to reply to.
  * `bridge_id` (string, optional): Target bridge ID (defaults to active bridge).

### 2. `telegram_send_media`
Sends a media file (photo, video, voice, audio, document) to a Telegram chat.
* **Parameters:**
  * `chat_id` (integer or string, required): Target Telegram chat ID.
  * `media_path` (string, required): Absolute path to media file (must reside in allowed `outbox`/`temp` directory).
  * `caption` (string, optional): Media caption.
  * `media_type` (string, optional): `'photo'`, `'video'`, `'voice'`, `'document'`.
  * `bridge_id` (string, optional): Target bridge ID.

### 3. `telegram_stream_token`
Streams incremental tokens or text chunks in real-time with adaptive rate limiting and automatic markdown code-fence balancing.
* **Parameters:**
  * `chat_id` (integer or string, required): Target Telegram chat ID.
  * `chunk` (string, required): Incremental text chunk.
  * `is_final` (boolean, optional, default `false`): True if this chunk seals the message.
  * `bridge_id` (string, optional): Target bridge ID.

### 4. `telegram_wait_next_message`
Waits (long-polls) for the next inbound message from Telegram.
* **Parameters:**
  * `timeout_sec` (integer, optional, default `300`): Long-poll timeout in seconds (1–300).
  * `chat_id` (integer or string, optional): Target chat ID filter.
  * `bridge_id` (string, optional): Target bridge ID.

### 5. `telegram_get_status`
Retrieves gateway health status, active bridges, and port binding.
* **Parameters:**
  * `bridge_id` (string, optional): Target bridge ID.

---

## Configuration

### Google Antigravity
Add to `~/.gemini/antigravity/mcp/telegram-most.json`:
```json
{
  "mcpServers": {
    "telegram-most": {
      "command": "python",
      "args": ["-m", "src.mcp.stdio_server"],
      "env": {
        "TELEGRAM_BRIDGE_ID": "default"
      }
    }
  }
}
```

### Cursor IDE
Add to `.cursor/mcp.json`:
```json
{
  "mcpServers": {
    "telegram-most": {
      "command": "python",
      "args": ["-m", "src.mcp.stdio_server"],
      "env": {
        "TELEGRAM_BRIDGE_ID": "default"
      }
    }
  }
}
```

### Claude Code
Add to `claude_desktop_config.json`:
```json
{
  "mcpServers": {
    "telegram-most": {
      "command": "python",
      "args": ["-m", "src.mcp.stdio_server"]
    }
  }
}
```
