# 🌉 Telegram Most for Windows (v1.6.0)

[English](README_EN.md) | [Deutsch](README_DE.md) | [Українська](README_UK.md) | [Русский](README.md) | [中文](README_ZH.md) | [Español](README_ES.md)

[![Python Version](https://img.shields.io/badge/python-3.11%2B-blue.svg)](https://www.python.org/)
[![Platform](https://img.shields.io/badge/platform-Windows%2010%2F11-lightgrey.svg)](https://microsoft.com)
[![License: MIT](https://img.shields.io/badge/License-MIT-green.svg)](LICENSE)
![Tests](https://img.shields.io/badge/tests-379%20passed-brightgreen.svg)
![Languages](https://img.shields.io/badge/languages-RU%20%7C%20EN%20%7C%20DE%20%7C%20UK%20%7C%20ZH%20%7C%20ES-blueviolet.svg)
[![Security: Fail-Closed](https://img.shields.io/badge/security-DPAPI%20%2B%20Fail--Closed-blue.svg)](SECURITY.md)

> **Telegram Most for Windows** 是一款面向 Windows 的独立系统网关，将 **Telegram Bot API**、**MTProto Userbot**（个人私聊监控）、面向 AI 智能体与脚本的受保护本地 **REST / MCP API**、**PotPlayer** 与媒体库遥控器，以及基于 **GitHub Releases 的自动更新系统** 集于一体。

---

## 🏛 系统架构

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

## 🚀 核心功能 (v1.6.0)

### 🌐 0. 完整多语言支持 (RU / EN / DE / UK / ZH / ES)
* **开箱即用 6 种语言：** 为 **🇷🇺 Русский (`ru`)**、**🇬🇧 English (`en`)**、**🇩🇪 Deutsch (`de`)**、**🇺🇦 Українська (`uk`)**、**🇨🇳 中文 (`zh`)** 和 **🇪🇸 Español (`es`)** 提供完整本地化界面。
* **随时随地即时切换：**
  * 在 **Windows 设置窗口** 中（底部栏 `🌐 语言` 下拉菜单）；
  * 在 **Windows 系统托盘** 中（`🌐 语言` 子菜单，实时刷新所有菜单项）；
  * 在 **Telegram 机器人** 中（`/lang` 命令、Reply 键盘按钮 `🌐 语言` 或 `/status` 中的语言按钮）。
* **全链路同步：** 切换语言后自动同步更新机器人命令菜单 (`/setMyCommands`)、Reply 与 Inline 键盘、PotPlayer/音乐遥控器、媒体库、更新通知、托盘提示以及语音识别 STT 语言（`ru-RU` / `en-US` / `de-DE` / `uk-UA` / `zh-CN` / `es-ES`），并持久化保存至 `settings.json`（`ui_language`）。

### 🤖 1. Telegram 双通道架构 (Bot API + MTProto Userbot)
* **确认送达的回复草稿：** 仅在收到 MTProto 实际发送确认后才删除草稿（`12s` 超时 + `in_flight` 防双击保护）。如遇网络异常或 `TokenBucket` 限流，草稿将连同原因一并保留，支持一键重试。
* **双重防自发保护 (Anti-Self-Targeting)：** 在 `BridgeCore` 阶段和 `UserbotWatcher` 地址解析后进行双重校验，可靠拦截向“收藏夹 (Saved Messages)”或本人账号（`me`、`@me`、`self`、`@self`、所有者 ID）发送消息或回应。
* **系统休眠与断线后的无遗漏恢复 (Catch-Up)：**
  * 原子化写入 `sync.json`（`mkstemp` + `fsync` + 针对 Windows 文件锁的 5 次 `os.replace` 重试）。
  * 电脑长时间休眠也不会漏消息：遇到 `DifferenceTooLong` 或状态时间戳过期（`PERSISTENT_TIMESTAMP_INVALID`）时，自动通过 `GetState()` 重置状态并从受监控对话历史中补拉遗漏消息，同时受 `FloodWait` 保护。
* **MessageBatcher 与原生表情回应：** 合并快速连续到达的消息（25 秒聚合窗口，对方正在输入时自动顺延），规范化反应表情（`❤️` / `❤`），并根据回复长度自适应调整 `typing` 延迟。

### 🛡 2. 自主运行与 AI 智能体集成
* **24/7 系统托盘常驻：** 在 Windows 后台稳定运行，无需保持终端或 IDE 窗口开启。
* **通用 Outbox、REST 与 MCP 网关：** 外部脚本和 AI 智能体（Antigravity、Cursor、Claude Code）可通过 `outbox` 目录中的 `.json` 文件、本地 REST API 或 MCP stdio 代理（`src/mcp/stdio_server.py`）发送消息与媒体、流式输出 Token 并请求人工确认。
* **多桥接支持 (Multi-Bridge)：** 在同一进程中独立并行运行多个桥接与机器人实例。
* **人工介入审批 (Human-in-the-Loop, HITL)：** 在电脑上执行关键操作前，通过 Telegram 内联按钮进行确认。

### 🎬 3. PotPlayer 遥控器与 Windows 多媒体控制
* **PotPlayer 触控面板：** 直接在 Telegram 聊天中控制播放/暂停、±30 秒快进快退、音量调节、静音与全屏。
* **系统媒体控制器：** 控制 Windows 后台媒体播放与音量（Spotify、YouTube、Yandex Music 等）。
* **本地媒体库浏览器：** 浏览本地电影与剧集文件夹，支持分页与一键起播。

### 🔄 4. 基于 GitHub Releases 的自动更新
* **后台检查新版本：** `AutoUpdateService` 每 24 小时检查一次 GitHub `/releases/latest`（支持 ETag / `304 Not Modified`，不浪费 API 配额）。
* **强制 SHA-256 校验：** 将下载的压缩包与 `SHA256_CHECKSUMS.txt` 逐一核对，任何损坏或被篡改的文件都会立即删除。
* **带自动回滚的安全更新 (`tools/apply_update.vbs`)：** 创建版本备份（`backup_vX.Y.Z`），干净替换程序文件，完好保留 `%APPDATA%\TelegramMost` 中的所有个人配置、令牌与会话，并自动重启回到系统托盘。

### 🔒 5. 默认安全架构
* **Windows DPAPI 加密存储：** 机器人令牌与凭据通过 Windows Data Protection API（`CryptProtectData`）加密存储在本地磁盘中。
* **Fail-Closed 本地回环接口：** 本地 REST 网关仅监听 `127.0.0.1`，防御 DNS 重绑定与浏览器 CSRF 攻击，并强制校验高强度 Bearer Token。
* **输入内容隔离：** 来自用户及外部私聊的消息经清理后，使用 `<USER_TELEGRAM_MESSAGE>` / `<UNTRUSTED_EXTERNAL_MESSAGE>` 边界标签传递给 AI 智能体。

---

## 📦 快速开始

### 方式 1：标准 Windows 安装程序（推荐）
1. 从 [Releases](https://github.com/valeryxxx5-lab/Telegram-Most-for-Windows/releases/latest) 页面下载 **`Telegram_Most_v1.6.0_Setup.exe`**。
2. 运行安装向导：选择界面语言（`RU / EN / DE / UK / ZH / ES`）、安装模式（**仅为我安装**，无需管理员权限；或 **为所有用户安装**）、目标文件夹、快捷方式以及自启动方式（默认推荐登录后延迟 5 分钟启动）。
3. 安装向导内已附带安装前准备清单与首次启动指引。

### 方式 2：便携版（免安装 ZIP 压缩包）
1. 从 [Releases](https://github.com/valeryxxx5-lab/Telegram-Most-for-Windows/releases/latest) 页面下载 **`Telegram_Most_v1.6.0_Portable_Release.zip`** *（内置自动更新服务同样使用该发布包）*。
2. 解压至任意文件夹（例如 `D:\Programs\TelegramMost`）。
3. 运行 **`start_now.vbs`**（或 `TelegramMost.exe --minimized`），程序图标将出现在系统托盘中。
4. *（可选）* 如需随 Windows 自启动，可将 **`delayed_autostart.vbs`** 的快捷方式放入启动文件夹（`Win + R` → `shell:startup`）。

### 方式 3：从源码运行
```bat
git clone https://github.com/valeryxxx5-lab/Telegram-Most-for-Windows.git
cd Telegram-Most-for-Windows

python -m venv venv
venv\Scripts\activate

pip install -r requirements.txt

copy .env.example .env
:: 可在 .env 中填写参数，或直接打开图形设置窗口完成全部配置：
python src/app_main.py --settings
```

---

## ⚙️ 首次配置（1 分钟完成）

点击系统托盘中的程序图标打开设置窗口（或带 `--settings` 参数启动）：

1. **Bot Token** — 在 Telegram 官方 [@BotFather](https://t.me/BotFather) 创建机器人，将令牌粘贴至 `Telegram Bot Token` 输入框并点击 **保存并应用**。
2. **Allowed User ID（一键配对）** — 点击 ID 输入框旁的 **🔗 一键配对** 按钮，将自动复制的 `/start pair_...` 命令发送给您的 Telegram 机器人即可完成绑定 *（也可通过 [@userinfobot](https://t.me/userinfobot) 查询数字 ID 后手动填入）*。其余未授权用户将被严格拦截。
3. **连接 AI / MCP（可选）** — 点击 **⚡ 最近对话** 选择活跃的 Antigravity 会话，或在 **🌐 REST / MCP 网关** 选项卡中复制现成的 MCP JSON 配置用于 Cursor / Claude Code。
4. **语音消息（可选）** — 语音转文字需要 `FFmpeg`（可通过 `winget install Gyan.FFmpeg` 安装，或运行 `python tools/download_ffmpeg.py` 自动下载经校验的二进制包）。
5. **MTProto 私聊监控（可选）** — 如需启用 `UserbotWatcher` 与快捷表情回应，请在 [my.telegram.org](https://my.telegram.org) 获取 `API_ID` 和 `API_HASH`，并运行一次 `python tools/auth_userbot.py` 完成登录授权。

所有用户配置、加密令牌、会话文件与日志均保存在 `%APPDATA%\TelegramMost` 中，与程序安装目录分离。

---

## 🧪 测试

自动化测试套件覆盖桥接逻辑、本地 REST 网关安全、MCP stdio 代理、自动更新校验、DPAPI 加密以及 `UserbotWatcher` 边界场景：

```bat
pip install -r requirements-dev.txt
pytest tests/ -q -rs
```

*（如果系统启用了本地 HTTP 代理，请在运行本地回环测试前设置 `NO_PROXY=127.0.0.1,localhost`。）*

当前 **v1.6.0** 测试结果：**`379 passed, 2 skipped`**（0 失败）。

---

## 📄 许可证与安全

* 许可证：[MIT](LICENSE)
* 安全策略与威胁模型：[SECURITY.md](SECURITY.md)
