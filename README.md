# 🌉 Telegram Most for Windows (v1.5.0)

[English](README_EN.md) | [Deutsch](README_DE.md) | [Українська](README_UK.md) | [Русский](README.md) | [中文](README_ZH.md) | [Español](README_ES.md)

[![Python Version](https://img.shields.io/badge/python-3.11%2B-blue.svg)](https://www.python.org/)
[![Platform](https://img.shields.io/badge/platform-Windows%2010%2F11-lightgrey.svg)](https://microsoft.com)
[![License: MIT](https://img.shields.io/badge/License-MIT-green.svg)](LICENSE)
![Tests](https://img.shields.io/badge/tests-325%20passed-brightgreen.svg)
![Languages](https://img.shields.io/badge/languages-RU%20%7C%20EN%20%7C%20DE%20%7C%20UK%20%7C%20ZH%20%7C%20ES-blueviolet.svg)
[![Security: Fail-Closed](https://img.shields.io/badge/security-DPAPI%20%2B%20Fail--Closed-blue.svg)](SECURITY.md)

> **Telegram Most for Windows** — автономный системный шлюз для Windows, объединяющий **Telegram Bot API**, **MTProto Userbot** (мониторинг личных чатов), локальный защищённый **REST / MCP API** для ИИ-агентов и скриптов, пульт управления **PotPlayer** и медиатекой, а также подсистему **автообновления через GitHub Releases**.

---

## 🏛 Архитектура системы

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

## 🚀 Основные возможности (v1.5.0)

### 🌐 0. Полная мультиязычность (RU / EN / DE / UK / ZH / ES)
* **6 языков «из коробки»:** полная локализация интерфейса для **🇷🇺 Русский (`ru`)**, **🇬🇧 English (`en`)**, **🇩🇪 Deutsch (`de`)**, **🇺🇦 Українська (`uk`)**, **🇨🇳 中文 (`zh`)** и **🇪🇸 Español (`es`)**.
* **Мгновенное переключение из любой точки:**
  * В **окне настроек Windows** (выпадающий список `🌐 Язык` в нижней панели);
  * В **системном трее** (подменю `🌐 Язык` с мгновенным обновлением всех пунктов);
  * В **Telegram-боте** (команда `/lang`, кнопка `🌐 Язык` на Reply-клавиатуре или кнопка в `/status`).
* **Синхронизация всех контуров:** переключение языка автоматически обновляет меню команд бота (`/setMyCommands`), Reply- и Inline-клавиатуры, пульты PotPlayer/музыки, медиатеку, уведомления об обновлениях, всплывающие подсказки в трее и язык распознавания речи STT (`ru-RU` / `en-US` / `de-DE` / `uk-UA` / `zh-CN` / `es-ES`), а также сохраняется в `settings.json` (`ui_language`).

### 🤖 1. Двойной контур Telegram (Bot API + MTProto Userbot)
* **Надёжная доставка черновиков с подтверждением:** черновик ответа удаляется только после реального подтверждения доставки от MTProto (тайм-аут `12s` + защита от двойного клика `in_flight`). При сбое сети или срабатывании лимита `TokenBucket` черновик сохраняется с указанием причины для повторной отправки в 1 клик.
* **Двойная защита от самоотправки (Anti-Self-Targeting):** проверка получателя в `BridgeCore` и повторная проверка после резолва в `UserbotWatcher` гарантированно блокируют отправку сообщений или реакций самому себе («Избранное», `me`, `@me`, `self`, `@self`, числовые ID владельца).
* **Восстановление сообщений после сна ПК и обрывов связи (Catch-Up):**
  * Атомарное сохранение состояния `sync.json` (`mkstemp` + `fsync` + 5-кратный retry `os.replace` на Windows).
  * Ни одно сообщение не потеряется после долгого сна ноутбука: при `DifferenceTooLong` или устаревшем `pts` (`PERSISTENT_TIMESTAMP_INVALID`) состояние автоматически сбрасывается через `GetState()`, а пропущенные сообщения догружаются из истории отслеживаемых чатов с защитой от `FloodWait`.
* **MessageBatcher и нативные реакции:** склейка быстрых серий входящих сообщений (окно 25 с с продлением при наборе текста собеседником), нормализация эмодзи-реакций (`❤️` / `❤`) и адаптивная задержка индикатора `typing` в зависимости от длины ответа.

### 🛡 2. Автономность и интеграция с ИИ-агентами
* **Работа 24/7 в системном трее:** приложение работает в фоне Windows без необходимости держать открытым терминал или IDE.
* **Универсальный шлюз Outbox, REST и MCP:** внешние скрипты и ИИ-агенты (Antigravity, Cursor, Claude Code) могут отправлять сообщения, файлы, стримить токены и запрашивать подтверждения через `.json`-файлы в папке `outbox`, локальный REST API или MCP stdio-прокси (`src/mcp/stdio_server.py`).
* **Multi-Bridge:** независимая одновременная работа нескольких мостов и ботов в одном процессе.
* **Human-in-the-Loop (HITL):** инлайн-кнопки подтверждения в Telegram перед выполнением важных действий на ПК.

### 🎬 3. Пульт PotPlayer и мультимедиа Windows
* **Сенсорный пульт PotPlayer:** Play/Pause, перемотка на ±30 сек, регулировка громкости, Mute и полноэкранный режим прямо из чата Telegram.
* **Системный медиаконтроллер:** управление фоновым воспроизведением и громкостью в Windows (Яндекс Музыка, Spotify, YouTube и др.).
* **Проводник по медиатеке:** просмотр локальных папок с фильмами и сериалами из чата с запуском видео в 1 клик.

### 🔄 4. Автообновление через GitHub Releases
* **Фоновая проверка релизов:** `AutoUpdateService` раз в 24 часа проверяет `/releases/latest` на GitHub с поддержкой ETag (`304 Not Modified`), не расходуя лимит API.
* **Обязательная проверка SHA-256:** скачанный архив сверяется с `SHA256_CHECKSUMS.txt` — повреждённые или подменённые файлы немедленно удаляются.
* **Безопасное обновление с автооткатом (`tools/apply_update.vbs`):** создаёт резервную копию (`backup_vX.Y.Z`), обновляет файлы программы, оставляет все ваши настройки, токены и сессии в `%APPDATA%\TelegramMost` нетронутыми и перезапускает мост в системный трей.

### 🔒 5. Безопасность по умолчанию
* **Шифрование Windows DPAPI:** токены ботов и ключи хранятся на диске в зашифрованном виде через Windows Data Protection API (`CryptProtectData`).
* **Fail-Closed Loopback API:** локальный REST-шлюз слушает строго `127.0.0.1`, защищён от DNS Rebinding / браузерного CSRF и требует криптографический Bearer-токен.
* **Изоляция входящего контента:** сообщения пользователей и внешних чатов передаются ИИ-агенту в изолированных XML-разделителях (`<USER_TELEGRAM_MESSAGE>` / `<UNTRUSTED_EXTERNAL_MESSAGE>`).

---

## 📦 Быстрый старт

### Вариант 1. Стандартный установщик Windows (рекомендуется)
1. Скачайте **`Telegram_Most_v1.5.0_Setup.exe`** со страницы [Releases](https://github.com/valeryxxx5-lab/Telegram-Most-for-Windows/releases/latest).
2. Запустите мастер установки: выберите язык (`RU / EN / DE / UK / ZH / ES`), режим установки (**только для себя** без прав администратора или **для всех пользователей**), папку назначения, ярлыки и режим автозапуска (по умолчанию рекомендуется отложенный старт через 5 минут после входа в Windows).
3. В сам установщик встроена краткая памятка по подготовке и подсказки для первого запуска.

### Вариант 2. Портативная версия (ZIP без установки)
1. Скачайте **`Telegram_Most_v1.5.0_Portable_Release.zip`** со страницы [Releases](https://github.com/valeryxxx5-lab/Telegram-Most-for-Windows/releases/latest) *(этот же архив используется встроенной службой автообновления)*.
2. Распакуйте архив в любую удобную папку (например, `D:\Programs\TelegramMost`).
3. Запустите **`start_now.vbs`** (или `TelegramMost.exe --minimized`) — значок программы появится в системном трее.
4. *(По желанию)* Для автозапуска вместе с Windows поместите ярлык на **`delayed_autostart.vbs`** в папку Автозагрузка (`Win + R` → `shell:startup`).

### Вариант 3. Запуск из исходного кода
```bat
git clone https://github.com/valeryxxx5-lab/Telegram-Most-for-Windows.git
cd Telegram-Most-for-Windows

python -m venv venv
venv\Scripts\activate

pip install -r requirements.txt

copy .env.example .env
:: Укажите параметры в .env или настройте всё через графическое окно:
python src/app_main.py --settings
```

---

## ⚙️ Первичная настройка (за 1 минуту)

Откройте окно настроек кликом по значку в системном трее (или запустите с флагом `--settings`):

1. **Bot Token** — создайте бота у официального [@BotFather](https://t.me/BotFather) в Telegram, вставьте токен в поле `Telegram Bot Token` и нажмите **Сохранить и применить**.
2. **Allowed User ID (Привязка в 1 клик)** — нажмите кнопку **🔗 Привязать в 1 клик** рядом с полем ID и отправьте скопированную команду `/start pair_...` вашему боту в Telegram — ваш ID привяжется автоматически *(либо узнайте свой числовой ID через [@userinfobot](https://t.me/userinfobot) и введите вручную)*. Доступ для всех остальных пользователей строго заблокирован.
3. **Подключение к ИИ / MCP (по желанию)** — выберите активную сессию Antigravity кнопкой **⚡ Последний чат** или скопируйте готовый JSON-конфиг MCP на вкладке **🌐 Шлюз REST / MCP** для Cursor / Claude Code.
4. **Голосовые сообщения (по желанию)** — для распознавания голосовых заметок требуется `FFmpeg` (установка в систему: `winget install Gyan.FFmpeg` или автозагрузка проверенного бинарника: `python tools/download_ffmpeg.py`).
5. **Мониторинг личных чатов MTProto (по желанию)** — для работы `UserbotWatcher` и быстрых реакций получите `API_ID` и `API_HASH` на [my.telegram.org](https://my.telegram.org) и выполните однократную авторизацию скриптом `python tools/auth_userbot.py`.

Все пользовательские конфиги, зашифрованные токены, сессии и логи хранятся в `%APPDATA%\TelegramMost`, отдельно от папки программы.

---

## 🧪 Тестирование

Набор автотестов проверяет логику моста, безопасность локального REST-шлюза, MCP stdio-прокси, целостность автообновления, шифрование DPAPI и сценарии `UserbotWatcher`:

```bat
pip install -r requirements-dev.txt
pytest tests/ -q -rs
```

*(Если в системе включён локальный HTTP-прокси, для loopback-тестов задайте `NO_PROXY=127.0.0.1,localhost`.)*

Актуальный прогон **v1.5.0**: **`325 passed, 2 skipped`** (0 ошибок).

---

## 📄 Лицензия и безопасность

* Лицензия: [MIT](LICENSE)
* Политика безопасности и модель угроз: [SECURITY.md](SECURITY.md)
