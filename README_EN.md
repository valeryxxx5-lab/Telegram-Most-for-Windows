# 🌉 Telegram Most for Windows (v1.5.0)

[English](README_EN.md) | [Deutsch](README_DE.md) | [Українська](README_UK.md) | [Русский](README.md) | [中文](README_ZH.md) | [Español](README_ES.md)

[![Python Version](https://img.shields.io/badge/python-3.11%2B-blue.svg)](https://www.python.org/)
[![Platform](https://img.shields.io/badge/platform-Windows%2010%2F11-lightgrey.svg)](https://microsoft.com)
[![License: MIT](https://img.shields.io/badge/License-MIT-green.svg)](LICENSE)
![Tests](https://img.shields.io/badge/tests-325%20passed-brightgreen.svg)
![Languages](https://img.shields.io/badge/languages-RU%20%7C%20EN%20%7C%20DE%20%7C%20UK%20%7C%20ZH%20%7C%20ES-blueviolet.svg)
[![Security: Fail-Closed](https://img.shields.io/badge/security-DPAPI%20%2B%20Fail--Closed-blue.svg)](SECURITY.md)

> **Telegram Most for Windows** is an autonomous, system-level Windows gateway bridging **Telegram Bot API**, **MTProto Userbot** (personal chat monitoring), a local **fail-closed REST / MCP API** for AI agents and scripts, **PotPlayer** & media library controls, and a built-in **GitHub Releases auto-updater**.

---

## 🏛 System Architecture

```text
 ┌─────────────────────────────────────────────────────────────────────────┐
 │                             TELEGRAM CLOUD                              │
 │   ┌────────────────────────┐             ┌──────────────────────────┐   │
 │   │ Telegram Bot API       │             │ MTProto Personal Chat    │   │
 │   │ (Bot Long Polling)     │             │ (User Account Updates)   │   │
 │   └───────▲────────────────┴─────────────┴─────────▲────────────────┘   │
 └───────────┼────────────────┬───────────────────────┼────────────────────┘
             │ Long Polling   │ Push / Media          │ Reactions / Updates
             │                ▼                       ▼
 ┌───────────┴────────────────┴───────────────────────┴────────────────────┐
 │                       TELEGRAM MOST FOR WINDOWS                         │
 │                                                                         │
 │  ┌───────────────────────────────┐   ┌───────────────────────────────┐  │
 │  │ Telegram Bridge Core          │   │ UserbotWatcher (MTProto)      │  │
 │  │ • Outbox Watcher (JSON files) │   │ • GetDifference + History Sync│  │
 │  │ • Inbound Queue Router        │   │ • MessageBatcher (25s burst)  │  │
 │  │ • Confirmed Draft Delivery    │   │ • Native Reactions (👍/❤️)    │  │
 │  │ • HITL Approval Buttons       │   │ • Anti-Self-Target Guard      │  │
 │  └───────────────┬───────────────┘   └───────────────┬───────────────┘  │
 │                  │                                   │                  │
 │  ┌───────────────▼───────────────────────────────────▼───────────────┐  │
 │  │ Local Gateway Server (127.0.0.1:41782) & Auto-Updater             │  │
 │  │ • Bearer Token & Windows DPAPI Encrypted Storage                  │  │
 │  │ • PotPlayer Remote, System Media & Local Video Library Explorer   │  │
 │  │ • GitHub Releases Auto-Updater (SHA-256 + Rollback Backup)        │  │
 │  └───────────────────────────────┬───────────────────────────────────┘  │
 └──────────────────────────────────┼──────────────────────────────────────┘
                                    │ Loopback REST / MCP stdio / Outbox
 ┌──────────────────────────────────▼──────────────────────────────────────┐
 │ LOCAL AGENTS, IDE & SCRIPTS (Antigravity / Cursor / Claude Code / CLI)  │
 └─────────────────────────────────────────────────────────────────────────┘
```

---

## 🚀 Key Features (v1.5.0)

### 🌐 0. Full Multilingual Support (RU / EN / DE / UK / ZH / ES)
* **6 Built-In Languages:** Complete localization across **🇷🇺 Russian (`ru`)**, **🇬🇧 English (`en`)**, **🇩🇪 German (`de`)**, **🇺🇦 Ukrainian (`uk`)**, **🇨🇳 Chinese (`zh`)**, and **🇪🇸 Spanish (`es`)**.
* **Instant Live Switching from Any Entry Point:**
  * **Desktop Settings Window** (bottom-bar `🌐 Language` selector);
  * **Windows System Tray** (`🌐 Language` radio submenu with live label refresh);
  * **Telegram Bot** (`/lang` command, `🌐 Language` Reply Keyboard button, or inline switcher inside `/status`).
* **Unified Synchronization:** Switching the language immediately updates bot slash commands (`/setMyCommands`), Reply and Inline keyboards, PotPlayer/music remotes, media library explorer, update alerts, tray tooltips, and default STT speech recognition locale (`ru-RU` / `en-US` / `de-DE` / `uk-UA` / `zh-CN` / `es-ES`), persisted as `ui_language` in `settings.json`.

### 🤖 1. Dual-Tier Telegram Engine (Bot API + MTProto Userbot)
* **Confirmed Draft Delivery:** Reply drafts are removed only after real MTProto delivery succeeds (`12s` timeout + double-click `in_flight` guard). On network errors or `TokenBucket` rate limits, drafts are preserved with clear error details so you can retry in 1 click.
* **Defense-in-Depth Anti-Self-Targeting:** Two-stage recipient validation in `BridgeCore` and `UserbotWatcher` prevents messages or reactions from ever being sent to Saved Messages or owner accounts (`me`, `@me`, `self`, `@self`, owner IDs).
* **Resilient Sleep & Disconnect Recovery (Catch-Up):**
  * Atomic `sync.json` persistence (`mkstemp` + `fsync` + 5-attempt `os.replace` retry against Windows file locks).
  * Zero missed messages after laptop sleep: on `DifferenceTooLong` or stale timestamps (`PERSISTENT_TIMESTAMP_INVALID`), state resets via `GetState()` and missed messages are automatically fetched from watched chat histories with `FloodWait` protection.
* **MessageBatcher & Native Reactions:** Coalesces rapid bursts of incoming messages (25s window extended by typing updates), normalizes reaction emojis (`❤️` / `❤`), and uses adaptive `typing` delays scaled to message length.

### 🛡 2. Standalone Autonomy & AI Agent Interoperability
* **24/7 System Tray Operation:** Runs quietly in the Windows notification area without requiring an open terminal or IDE.
* **Universal Outbox, REST & MCP Gateway:** External scripts and AI agents (Antigravity, Cursor, Claude Code) can send messages, media, stream tokens, and request user confirmations via `outbox` JSON files, the loopback REST API, or the MCP stdio proxy (`src/mcp/stdio_server.py`).
* **Multi-Bridge Support:** Run multiple isolated Telegram bots concurrently inside a single host process.
* **Human-in-the-Loop (HITL):** Inline confirmation buttons in Telegram before executing sensitive actions on your PC.

### 🎬 3. PotPlayer Remote & Windows Multimedia Control
* **PotPlayer Inline Remote:** Play/Pause, ±30s seek, volume adjustment, Mute, and Fullscreen right from Telegram chat.
* **System Media Controller:** Control background playback and system volume across desktop apps (Spotify, YouTube, Yandex Music, etc.).
* **Local Media Library Explorer:** Browse local movie and series folders with pagination and launch videos in 1 click.

### 🔄 4. GitHub Releases Auto-Updater
* **Background Release Checks:** `AutoUpdateService` checks GitHub `/releases/latest` every 24 hours using ETag (`304 Not Modified`) caching to preserve API rate limits.
* **Mandatory SHA-256 Verification:** Downloaded release archives are verified against `SHA256_CHECKSUMS.txt`; mismatched or corrupt files are deleted immediately.
* **Safe Out-of-Process Upgrade (`tools/apply_update.vbs`):** Backs up current binaries to `backup_vX.Y.Z`, applies the update cleanly with automatic rollback on failure, keeps all user data (`%APPDATA%\TelegramMost`) untouched, and relaunches into the system tray.

### 🔒 5. Security by Design
* **Windows DPAPI Encryption:** Bot tokens and credentials are encrypted at rest via `CryptProtectData`.
* **Fail-Closed Loopback Binding:** The local REST gateway binds strictly to `127.0.0.1`, blocks DNS Rebinding / browser CSRF, and requires a high-entropy cryptographic Bearer token.
* **Prompt Isolation:** External message payloads are wrapped in sanitized `<USER_TELEGRAM_MESSAGE>` and `<UNTRUSTED_EXTERNAL_MESSAGE>` delimiters.

---

## 📦 Quick Start

### Option 1: Standard Windows Installer (Recommended)
1. Download **`Telegram_Most_v1.5.0_Setup.exe`** from [Releases](https://github.com/valeryxxx5-lab/Telegram-Most-for-Windows/releases/latest).
2. Run the setup wizard: choose your language (`RU / EN / DE / UK / ZH / ES`), install scope (**Current User** without admin rights or **All Users**), destination folder, shortcuts, and Windows autostart (5-minute delayed startup is recommended by default).
3. The wizard includes built-in pre-install preparation notes and quick-start hints right after installation.

### Option 2: Portable Windows ZIP (No Installation Required)
1. Download **`Telegram_Most_v1.5.0_Portable_Release.zip`** from [Releases](https://github.com/valeryxxx5-lab/Telegram-Most-for-Windows/releases/latest) *(this archive is also used by the built-in auto-updater)*.
2. Extract it to any folder of your choice (e.g., `D:\Programs\TelegramMost`).
3. Launch **`start_now.vbs`** (or `TelegramMost.exe --minimized`) to start silently in the system tray.
4. *(Optional)* Add a shortcut to **`delayed_autostart.vbs`** in your Windows Startup folder (`Win + R` → `shell:startup`) for delayed startup after login.

### Option 3: Running from Source
```bat
git clone https://github.com/valeryxxx5-lab/Telegram-Most-for-Windows.git
cd Telegram-Most-for-Windows

python -m venv venv
venv\Scripts\activate

pip install -r requirements.txt

copy .env.example .env
:: Configure credentials in .env or via the graphical Settings window:
python src/app_main.py --settings
```

---

## ⚙️ First-Time Configuration (1 Minute)

Open Settings from the system tray icon (or run with `--settings`):

1. **Bot Token** — Create a bot via [@BotFather](https://t.me/BotFather) in Telegram, paste the token into `Telegram Bot Token`, and click **Save & Apply**.
2. **Allowed User ID (1-Click Pairing)** — Click **🔗 1-Click Pairing** next to the ID field and send the copied `/start pair_...` command to your bot in Telegram to bind your ID automatically *(or look up your numeric ID via [@userinfobot](https://t.me/userinfobot) and enter it manually)*. All other Telegram IDs are rejected fail-closed.
3. **AI Session / MCP Setup (Optional)** — Click **⚡ Latest Chat** to bind your active Antigravity workspace, or copy the ready-to-use MCP JSON config from the **🌐 REST / MCP Gateway** tab for Cursor or Claude Code.
4. **Voice Messages (Optional)** — Voice note transcription requires `FFmpeg` (install system-wide via `winget install Gyan.FFmpeg` or run the verified downloader `python tools/download_ffmpeg.py`).
5. **MTProto Personal Chat Monitoring (Optional)** — To enable `UserbotWatcher` and native reactions, obtain `API_ID` and `API_HASH` from [my.telegram.org](https://my.telegram.org) and run one-time authentication via `python tools/auth_userbot.py`.

All user configuration files, encrypted tokens, sessions, and logs live in `%APPDATA%\TelegramMost`, separate from the application binaries.

---

## 🧪 Testing

The test suite covers bridge workflows, local REST gateway security, MCP stdio proxy, auto-updater integrity, DPAPI storage, and `UserbotWatcher` edge cases:

```bat
pip install -r requirements-dev.txt
pytest tests/ -q -rs
```

*(If your system uses a local HTTP proxy, set `NO_PROXY=127.0.0.1,localhost` for local loopback tests.)*

Current **v1.5.0** verification result: **`325 passed, 2 skipped`** (0 failures).

---

## 📄 License & Security

* License: [MIT](LICENSE)
* Security policy & threat model: [SECURITY.md](SECURITY.md)
