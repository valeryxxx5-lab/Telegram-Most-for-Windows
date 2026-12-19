# Security Policy

## Supported Versions

| Version | Supported          |
| ------- | ------------------ |
| 1.6.x   | :white_check_mark: |
| 1.5.x   | :white_check_mark: |
| 1.4.x   | :white_check_mark: |
| 1.3.x   | :white_check_mark: |
| < 1.3.0 | :x:                |

## Security Architecture & Threat Model

Telegram Most for Windows is designed around a **Fail-Closed Local Gateway** architecture:

1. **Localhost Binding**: The internal REST gateway strictly binds to `127.0.0.1:41782` (TCP loopback). External network interfaces (`0.0.0.0`) are never opened.
2. **Access Control**: Requests require a high-entropy Bearer token (`GATEWAY_TOKEN`, 256 bits). Cross-Origin Resource Sharing (CORS) is blocked; requests containing `Origin` or `Sec-Fetch-Site` headers are rejected to prevent DNS rebinding or malicious browser queries.
3. **Defense-in-Depth Media Sandbox**: Both the HTTP gateway layer (`LocalGatewayServer`) and the secondary dispatch core (`TelegramBridgeCore`) enforce strict multi-key sandbox path validation (`media_path`, `photo`, `video`, `voice`, `document`). Files outside authorized directories or containing sensitive signatures (`.session`, `.env`, `.db`, `settings.json`, private keys) are blocked fail-closed with HTTP 403 Forbidden or PermissionError.
4. **Credential Protection**: Bot tokens and persistent credentials in `settings.json` are encrypted at rest using Windows Data Protection API (DPAPI). Plaintext fallback for persistent config storage is strictly disallowed. Ephemeral loopback tokens (`GATEWAY_TOKEN`) for local agent IPC are written to `agent_env*.json` with Windows file ACLs restricted strictly to the current user (`icacls`).
5. **Strict Authorized Chat Verification**: Dispatches across all gateway endpoints (`/outbox`, `/stream`, `/ask_confirmation`) enforce dynamic, fail-closed target `chat_id` verification against authorized user IDs.
6. **Prompt Delimiters & Injection Mitigation**: Inbound Telegram messages forwarded to the AI agent environment are sanitized and encapsulated within explicit `<USER_TELEGRAM_MESSAGE>` / `<UNTRUSTED_EXTERNAL_MESSAGE>` delimiters with attribute breakout escaping to reduce indirect prompt injection risk.
7. **Primary Defense — Human-in-the-Loop (HITL)**: Context delimiters provide defense-in-depth, but the primary security barrier remains mandatory Human-in-the-Loop (HITL) authorization: sensitive system actions require explicit user confirmation via Telegram Inline Buttons before execution.
8. **Cloud Footprint**: Local IPC runs strictly on localhost. Outbound network traffic is strictly confined to official Telegram Bot API HTTPS endpoints, optional Microsoft Edge Neural TTS, and optional Google SpeechRecognition STT.

## Reporting a Vulnerability

If you discover a security vulnerability within Telegram Most for Windows:

1. **Do not open a public issue.**
2. Send an advisory report via private GitHub Security Advisories or contact the project maintainers directly.
3. Please include reproduction steps, environment details (Windows version, Python version), and a proof-of-concept if applicable.

We strive to acknowledge reports within 48 hours and release validated patches within 7 business days.
