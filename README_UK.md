# 🌉 Telegram Most for Windows (v1.5.0)

[English](README_EN.md) | [Deutsch](README_DE.md) | [Українська](README_UK.md) | [Русский](README.md) | [中文](README_ZH.md) | [Español](README_ES.md)

[![Python Version](https://img.shields.io/badge/python-3.11%2B-blue.svg)](https://www.python.org/)
[![Platform](https://img.shields.io/badge/platform-Windows%2010%2F11-lightgrey.svg)](https://microsoft.com)
[![License: MIT](https://img.shields.io/badge/License-MIT-green.svg)](LICENSE)
![Tests](https://img.shields.io/badge/tests-325%20passed-brightgreen.svg)
![Languages](https://img.shields.io/badge/languages-RU%20%7C%20EN%20%7C%20DE%20%7C%20UK%20%7C%20ZH%20%7C%20ES-blueviolet.svg)
[![Security: Fail-Closed](https://img.shields.io/badge/security-DPAPI%20%2B%20Fail--Closed-blue.svg)](SECURITY.md)

> **Telegram Most for Windows** — автономний системний шлюз для Windows, що поєднує **Telegram Bot API**, **MTProto Userbot** (моніторинг особистих чатів), локальний захищений **REST / MCP API** для ШІ-агентів та скриптів, пульт керування **PotPlayer** і медіатекою, а також підсистему **автооновлення через GitHub Releases**.

---

## 🏛 Архітектура системи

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

## 🚀 Основні можливості (v1.5.0)

### 🌐 0. Повна багатомовність (RU / EN / DE / UK / ZH / ES)
* **6 мов «з коробки»:** повна локалізація інтерфейсу для **🇷🇺 Русский (`ru`)**, **🇬🇧 English (`en`)**, **🇩🇪 Deutsch (`de`)**, **🇺🇦 Українська (`uk`)**, **🇨🇳 中文 (`zh`)** та **🇪🇸 Español (`es`)**.
* **Миттєве перемикання з будь-якої точки:**
  * У **вікні налаштувань Windows** (випадний список `🌐 Мова` на нижній панелі);
  * У **системному треї** (підменю `🌐 Мова` з миттєвим оновленням усіх пунктів);
  * У **Telegram-боті** (команда `/lang`, кнопка `🌐 Мова` на Reply-клавіатурі або кнопка в `/status`).
* **Синхронізація всіх контурів:** зміна мови автоматично оновлює меню команд бота (`/setMyCommands`), Reply- та Inline-клавіатури, пульти PotPlayer/музики, медіатеку, сповіщення про оновлення, спливаючі підказки в треї та мову розпізнавання мовлення STT (`ru-RU` / `en-US` / `de-DE` / `uk-UA` / `zh-CN` / `es-ES`), а також зберігається у `settings.json` (`ui_language`).

### 🤖 1. Подвійний контур Telegram (Bot API + MTProto Userbot)
* **Надійна доставка чернеток із підтвердженням:** чернетка відповіді видаляється лише після реального підтвердження доставки від MTProto (тайм-аут `12s` + захист від подвійного кліку `in_flight`). У разі збою мережі або ліміту `TokenBucket` чернетка зберігається із зазначенням причини для повторного надсилання в 1 клік.
* **Подвійний захист від самовідправлення (Anti-Self-Targeting):** перевірка отримувача на рівні `BridgeCore` і повторна перевірка після резолву в `UserbotWatcher` надійно блокують надсилання повідомлень чи реакцій самому собі («Збережене», `me`, `@me`, `self`, `@self`, числові ID власника).
* **Відновлення повідомлень після сну ПК та пауз (Catch-Up):**
  * Атомарне збереження стану `sync.json` (`mkstemp` + `fsync` + 5-кратний retry `os.replace` на Windows).
  * Жодне повідомлення не загубиться після тривалого сну ноутбука: за `DifferenceTooLong` або застарілого `pts` (`PERSISTENT_TIMESTAMP_INVALID`) стан автоматично скидається через `GetState()`, а пропущені повідомлення довантажуються з історії відстежуваних чатів із захистом від `FloodWait`.
* **MessageBatcher і нативні реакції:** склеювання швидких серій вхідних повідомлень (вікно 25 с із подовженням під час набору тексту співрозмовником), нормалізація емодзі-реакцій (`❤️` / `❤`) та адаптивна затримка індикатора `typing` залежно від довжини відповіді.

### 🛡 2. Автономність та інтеграція з ШІ-агентами
* **Робота 24/7 у системному треї:** застосунок працює у фоні Windows без потреби тримати відкритим термінал або IDE.
* **Універсальний шлюз Outbox, REST і MCP:** зовнішні скрипти й ШІ-агенти (Antigravity, Cursor, Claude Code) можуть надсилати повідомлення, файли, стримити токени та запитувати підтвердження через `.json`-файли у папці `outbox`, локальний REST API або MCP stdio-проксі (`src/mcp/stdio_server.py`).
* **Multi-Bridge:** незалежна одночасна робота кількох мостів і ботів в одному процесі.
* **Human-in-the-Loop (HITL):** інлайн-кнопки підтвердження в Telegram перед виконанням чутливих дій на ПК.

### 🎬 3. Пульт PotPlayer та мультимедіа Windows
* **Сенсорний пульт PotPlayer:** Play/Pause, перемотування на ±30 с, регулювання гучності, Mute і повноекранний режим безпосередньо з чату Telegram.
* **Системний медіаконтролер:** керування фоновим відтворенням і системною гучністю у Windows (Spotify, YouTube, Яндекс Музика тощо).
* **Провідник медіатеки:** перегляд локальних папок із фільмами та серіалами з чату та запуск відео в 1 клік.

### 🔄 4. Автооновлення через GitHub Releases
* **Фонова перевірка релізів:** `AutoUpdateService` раз на 24 години перевіряє `/releases/latest` на GitHub із підтримкою ETag (`304 Not Modified`), заощаджуючи ліміт API.
* **Обов'язкова перевірка SHA-256:** завантажений архів звіряється із `SHA256_CHECKSUMS.txt` — пошкоджені або підмінені файли негайно видаляються.
* **Безпечне встановлення з автовідкатом (`tools/apply_update.vbs`):** створює резервну копію (`backup_vX.Y.Z`), оновлює файли програми, залишає всі ваші налаштування, токени та сесії в `%APPDATA%\TelegramMost` недоторканими та перезапускає програму в системний трей.

### 🔒 5. Безпека за замовчуванням
* **Шифрування Windows DPAPI:** токени ботів та ключі зберігаються на диску в зашифрованому вигляді через Windows Data Protection API (`CryptProtectData`).
* **Fail-Closed Loopback API:** локальний REST-шлюз слухає виключно `127.0.0.1`, захищений від DNS Rebinding / браузерного CSRF та вимагає криптографічний Bearer-токен.
* **Ізоляція вхідного контенту:** повідомлення користувачів і зовнішніх чатів передаються ШІ-агенту в ізольованих XML-роздільниках (`<USER_TELEGRAM_MESSAGE>` / `<UNTRUSTED_EXTERNAL_MESSAGE>`).

---

## 📦 Швидкий старт

### Варіант 1. Стандартний інсталятор Windows (рекомендовано)
1. Завантажте **`Telegram_Most_v1.5.0_Setup.exe`** зі сторінки [Releases](https://github.com/valeryxxx5-lab/Telegram-Most-for-Windows/releases/latest).
2. Запустіть майстер встановлення: оберіть мову (`RU / EN / DE / UK / ZH / ES`), режим встановлення (**лише для себе** без прав адміністратора або **для всіх користувачів**), папку призначення, ярлики та автозапуск (за замовчуванням рекомендовано відкладений старт через 5 хв після входу у Windows).
3. У майстер вбудовано стислу пам'ятку з підготовки та підказки для першого запуску.

### Варіант 2. Портативна версія (ZIP без встановлення)
1. Завантажте **`Telegram_Most_v1.5.0_Portable_Release.zip`** зі сторінки [Releases](https://github.com/valeryxxx5-lab/Telegram-Most-for-Windows/releases/latest) *(цей самий архів використовується вбудованою службою автооновлення)*.
2. Розпакуйте архів у будь-яку зручну папку (наприклад, `D:\Programs\TelegramMost`).
3. Запустіть **`start_now.vbs`** (або `TelegramMost.exe --minimized`) — значок програми з'явиться в системному треї.
4. *(За бажанням)* Для автозапуску разом із Windows додайте ярлик на **`delayed_autostart.vbs`** у папку Автозавантаження (`Win + R` → `shell:startup`).

### Варіант 3. Запуск із вихідного коду
```bat
git clone https://github.com/valeryxxx5-lab/Telegram-Most-for-Windows.git
cd Telegram-Most-for-Windows

python -m venv venv
venv\Scripts\activate

pip install -r requirements.txt

copy .env.example .env
:: Вкажіть параметри у .env або налаштуйте все через графічне вікно:
python src/app_main.py --settings
```

---

## ⚙️ Первинне налаштування (за 1 хвилину)

Відкрийте вікно налаштувань кліком по значку в системному треї (або запустіть із прапорцем `--settings`):

1. **Bot Token** — створіть бота в офіційному [@BotFather](https://t.me/BotFather) у Telegram, вставте токен у поле `Telegram Bot Token` і натисніть **Зберегти і застосувати**.
2. **Allowed User ID (Прив'язка в 1 клік)** — натисніть кнопку **🔗 Прив'язати в 1 клік** поруч із полем ID та надішліть скопійовану команду `/start pair_...` вашому боту в Telegram — ваш ID прив'яжеться автоматично *(або дізнайтеся свій числовий ID через [@userinfobot](https://t.me/userinfobot) і введіть вручну)*. Доступ для всіх інших користувачів суворо заблоковано.
3. **Підключення до ШІ / MCP (за бажанням)** — оберіть активну сесію Antigravity кнопкою **⚡ Останній чат** або скопіюйте готовий JSON-конфіг MCP на вкладці **🌐 Шлюз REST / MCP** для Cursor чи Claude Code.
4. **Голосові повідомлення (за бажанням)** — для розпізнавання голосових нотаток потрібен `FFmpeg` (встановлення в систему: `winget install Gyan.FFmpeg` або автозавантаження перевіреного бінарника: `python tools/download_ffmpeg.py`).
5. **Моніторинг особистих чатів MTProto (за бажанням)** — для роботи `UserbotWatcher` і швидких реакцій отримайте `API_ID` та `API_HASH` на [my.telegram.org](https://my.telegram.org) і виконайте одноразову авторизацію скриптом `python tools/auth_userbot.py`.

Усі користувацькі конфіги, зашифровані токени, сесії та журнали зберігаються в `%APPDATA%\TelegramMost`, окремо від папки програми.

---

## 🧪 Тестування

Набір автотестів перевіряє бізнес-логіку мосту, безпеку локального REST-шлюзу, MCP stdio-проксі, цілісність автооновлення, шифрування DPAPI та сценарії `UserbotWatcher`:

```bat
pip install -r requirements-dev.txt
pytest tests/ -q -rs
```

*(Якщо в системі увімкнено локальний HTTP-проксі, для loopback-тестів додайте `NO_PROXY=127.0.0.1,localhost`.)*

Актуальний прогін **v1.5.0**: **`325 passed, 2 skipped`** (0 помилок).

---

## 📄 Ліцензія та безпека

* Ліцензія: [MIT](LICENSE)
* Політика безпеки та модель угроз: [SECURITY.md](SECURITY.md)
