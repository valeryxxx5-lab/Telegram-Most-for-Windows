"""Ukrainian locale (uk) for Telegram Most for Windows v1.4.0."""

STRINGS = {
    # --- System Tray ---
    "tray.settings": "⚙️ Панель налаштувань",
    "tray.restart": "🔄 Перезапустити Telegram-міст",
    "tray.outbox": "📁 Папка Outbox",
    "tray.logs": "📜 Журнал подій",
    "tray.check_updates": "🔄 Перевірити оновлення",
    "tray.language": "🌐 Мова інтерфейсу",
    "tray.exit": "❌ Вихід",
    "tray.init_tooltip": "Telegram Most (Ініціалізація...)",
    "tray.started_title": "Telegram Most запущено",
    "tray.started_body": "Програма активна в системному треї Windows",
    "tray.no_bridges": "Немає активних мостів",
    "tray.all_active": "Усі мости активні",
    "tray.status_error_prefix": "Помилка: ",
    "tray.connecting": "Підключення...",
    "tray.update_notify_title": "Telegram Most — Оновлення",
    "tray.update_notify_body": "Доступна нова версія v{version}",
    "tray.up_to_date_body": "У вас встановлено актуальну версію (v{version})",

    # --- Settings GUI: Window & Tabs & Bottom Bar ---
    "gui.window_title": "Telegram Most v{version} — Налаштування",
    "gui.save_apply": "💾 Зберегти і застосувати",
    "gui.checking": "⏳ Перевірка...",
    "gui.hide_to_tray": "Згорнути в трей",
    "gui.language_label": "🌐 Мова:",
    "gui.tab_settings": " ⚙️ Налаштування моста ",
    "gui.tab_gateway": " 🌐 Шлюз REST / MCP ",
    "gui.tab_remote": " 🎛 Пульт ДК ",
    "gui.tab_medialib": " 📁 Медіатека ",
    "gui.tab_logs": " 📜 Журнал ",

    # --- Settings GUI: Bridge Settings Tab ---
    "gui.bridge_header": "Конфігурація Telegram-моста",
    "gui.bridge_sub": "Швидкісний міст між Telegram і сесією локального ядра ШІ Antigravity",
    "gui.select_bridge": "Оберіть Telegram-міст:",
    "gui.btn_add": "➕ Додати",
    "gui.btn_del": "🗑️ Видалити",
    "gui.token_label": "Telegram Bot Token:",
    "gui.btn_token_help": "❓ Як отримати токен?",
    "gui.show": "Показати",
    "gui.btn_test_token": "🔍 Перевірити токен",
    "gui.token_checking": "⏳ Перевірка токена в Telegram API...",
    "gui.bridge_enabled": "Міст увімкнено",
    "gui.bridge_name": "Назва моста:",
    "gui.uid_label": "Allowed User ID:",
    "gui.btn_uid_help": "❓ Інструкція до ID",
    "gui.btn_quick_pair": "🔗 Прив'язати в 1 клік",
    "gui.conv_label": "Active Conversation ID (Сесія ШІ):",
    "gui.btn_conv_help": "❓ Що таке Сесія ШІ?",
    "gui.btn_conv_list": "🔄 Список чатів",
    "gui.btn_conv_latest": "⚡ Останній чат",
    "gui.conv_hint": "Оберіть діалог зі списку або вставте точний UUID потрібного чату Antigravity",
    "gui.options_group": " Параметри роботи ",
    "gui.opt_autostart": "Запускати разом із Windows (автозапуск)",
    "gui.opt_minimized": "Запускати згорнутим у системний трей",
    "gui.opt_voice": "Увімкнути синтез голосових відповідей (TTS)",
    "gui.opt_remote_hint": "🎛 Сенсорний пульт і медіатека: доступні в Telegram за кнопками або /remote, /movies",
    "gui.upd_group": " 🔄 Оновлення програми (GitHub Releases) ",
    "gui.upd_auto_check": "Автоматично перевіряти оновлення (раз на 24 години)",
    "gui.upd_check_now": "🔍 Перевірити зараз",
    "gui.upd_status_idle": "Статус: натисніть «Перевірити зараз»",
    "gui.upd_status_checking": "⏳ Перевірка оновлень на GitHub...",
    "gui.upd_status_found": "🚀 Знайдено версію v{version}!",
    "gui.upd_status_latest": "✅ У вас встановлено актуальну версію",
    "gui.upd_status_inactive": "⚠️ Служба оновлення не активна",
    "gui.upd_status_error": "⚠️ Помилка: {error}",
    "gui.upd_install_now": "⬇️ Встановити v{version}",
    "gui.upd_downloading": "⏳ Завантаження v{version} ({pct}%)...",
    "gui.upd_applying": "🔄 Встановлення v{version} і перезапуск...",

    # --- Settings GUI: Gateway Tab ---
    "gui.gw_header": "Локальний REST-шлюз та MCP Proxy",
    "gui.gw_sub": "Швидкісна заміна Outbox-файлів: миттєва доставка повідомлень, стримінг токенів та long-polling.",
    "gui.gw_note_title": "💡 На цій вкладці нічого налаштовувати не потрібно!",
    "gui.gw_btn_help": "❓ Детальна довідка",
    "gui.gw_note_body": (
        "Шлюз REST та MCP працює повністю автономно всередині вашого комп'ютера (127.0.0.1).\n"
        "Ключ авторизації (Bearer Token) створюється автоматично для захисту локального порту\n"
        "від несанкціонованого доступу. Користувачеві тут нічого змінювати не потрібно."
    ),
    "gui.gw_status_group": " Стан шлюзу ",
    "gui.gw_server_status": "Статус сервера:",
    "gui.gw_server_active": "  🟢 АКТИВНИЙ (127.0.0.1)",
    "gui.gw_port_info": "Мережевий порт: {port}  |  Прив'язка: Loopback Only (DNS Rebinding Protected)",
    "gui.gw_token_group": " Ключ авторизації шлюзу (Bearer Token) ",
    "gui.gw_copy_token": "📋 Копіювати токен",
    "gui.gw_token_copied_title": "Шлюз REST / MCP",
    "gui.gw_token_copied_msg": "Bearer Token скопійовано в буфер обміну!",
    "gui.gw_mcp_group": " Протокол контексту моделі (MCP Server) ",
    "gui.gw_stdio_cmd": "Команда STDIO:",
    "gui.gw_copy_mcp": "📋 Копіювати JSON-конфіг",
    "gui.gw_mcp_copied_title": "MCP Proxy",
    "gui.gw_mcp_copied_msg": "Конфіг MCP скопійовано в буфер обміну!\nВставте його в mcp_config.json вашого ШІ-асистента.",
    "gui.gw_endpoints_group": " Доступні REST-ендпоінти ",
    "gui.gw_ep_outbox": "Надсилання повідомлень і медіа",
    "gui.gw_ep_stream": "Потоковий стримінг токенів (real-time)",
    "gui.gw_ep_wait": "Лонг-поллінг вхідних повідомлень",
    "gui.gw_ep_health": "Перевірка працездатності шлюзу",

    # --- Settings GUI: Remote Tab ---
    "gui.rem_header": "🎛 Універсальний медіапульт",
    "gui.rem_sub": "Дворежимне керування: відеоплеєр Daum PotPlayer та системні аудіоплеєри (Spotify, YouTube, Яндекс Музика).",
    "gui.rem_pot_group": " 🎬 Daum PotPlayer (Режим Кінозал) ",
    "gui.rem_status": "Статус:",
    "gui.rem_checking": "  Перевірка...",
    "gui.rem_file": "Файл:",
    "gui.rem_pot_running": "  🟢 PotPlayer запущено та виявлено",
    "gui.rem_pot_active_empty": "Активний (файл не відкрито)",
    "gui.rem_pot_stopped": "  ⚪ PotPlayer не запущено",
    "gui.rem_pot_off": " Плеєр вимкнено",
    "gui.rem_pot_launch_ok": "🚀 Команду запуску PotPlayer надіслано!",
    "gui.rem_pot_launch_fail": "Не вдалося запустити: {error}",
    "gui.rem_launch": "🚀 Запустити плеєр",
    "gui.rem_close_player": "🛑 Закрити плеєр",
    "gui.rem_rw30": "⏪ -30 сек",
    "gui.rem_play_pause": "⏯️ Пауза / Плей",
    "gui.rem_ff30": "⏩ +30 сек",
    "gui.rem_voldn": "🔉 Тихіше",
    "gui.rem_mute": "🔇 Без звуку",
    "gui.rem_volup": "🔊 Гучніше",
    "gui.rem_prev_ep": "⏮️ Попер. серія",
    "gui.rem_fullscreen": "📺 Повний екран",
    "gui.rem_next_ep": "⏭️ Наст. серія",
    "gui.rem_sys_group": " 🎵 Системна музика (Spotify / YouTube / Яндекс Музика) ",
    "gui.rem_bg_player": "Фоновий плеєр:",
    "gui.rem_sys_none": "  ⚪ Плеєри не виявлено (клавіші працюють глобально)",
    "gui.rem_prev_track": "⏮️ Попер. трек",
    "gui.rem_next_track": "⏭️ Наст. трек",
    "gui.rem_tg_group": " Інтеграція з Telegram ",
    "gui.rem_tg_hint": "Керування з телефону:",
    "gui.rem_btn_send_cinema": "🎬 Відкрити пульт Кіно в Telegram",
    "gui.rem_btn_send_music": "🎵 Відкрити пульт Музики в Telegram",
    "gui.rem_btn_refresh": "🔄 Оновити статус",
    "gui.rem_tg_kb_updated": "📱 Клавіатуру і пульт оновлено!",
    "gui.rem_tg_sent": "Пульт керування надіслано вам у Telegram!",
    "gui.rem_tg_send_err": "Не вдалося надіслати пульт: {error}",

    # --- Settings GUI: Media Library Tab ---
    "gui.ml_header": "📁 Медіатека (Фільми та Серіали)",
    "gui.ml_sub": "Каталоги для сканування відеофайлів та серіалів. Підтримує швидкий запуск через Telegram-бота (/movies).",
    "gui.ml_dirs_group": " Підключені папки медіатеки ",
    "gui.ml_btn_add": "➕ Додати медіатеку...",
    "gui.ml_btn_remove": "🗑️ Видалити медіатеку",
    "gui.ml_btn_reset": "🔄 Скинути до початкових",
    "gui.ml_choose_dir": "Оберіть папку з фільмами / серіалами",
    "gui.ml_opts_group": " Параметри відтворення ",
    "gui.ml_opt_fullscreen": "Відкривати відео на повний екран при запуску з Telegram",
    "gui.ml_tg_open_label": "Відкрити медіатеку на телефоні:",
    "gui.ml_btn_open_tg": "📱 Відкрити медіатеку в Telegram",
    "gui.ml_not_init": "Сервіс медіатеки не ініціалізовано в активному мості!",
    "gui.ml_kb_updated": "📱 Нижню клавіатуру оновлено! Кнопка «📁 Медіатека» готова.",
    "gui.ml_sent_tg": "Провідник медіатеки успішно надіслано в Telegram!",
    "gui.ml_send_err": "Не вдалося надіслати медіатеку: {error}",

    # --- Settings GUI: Logs Tab ---
    "gui.logs_clear": "🗑️ Очистити",
    "gui.logs_export": "💾 Експорт у TXT",
    "gui.logs_folder": "📁 Папка логів",
    "gui.logs_export_title": "Експорт",
    "gui.logs_export_msg": "Журнал успішно експортовано до:\n{path}",

    # --- Settings GUI: Dialogs, Bridges & Validation ---
    "gui.bridge_add_title": "Новий Telegram-міст",
    "gui.bridge_add_prompt": "Введіть назву для нового бота (наприклад: 'Робочий Jarvis'):",
    "gui.bridge_del_warn_last": "Не можна видалити останній міст!",
    "gui.bridge_del_confirm_title": "Видалення",
    "gui.bridge_del_confirm_msg": "Видалити обраний міст?",
    "gui.btn_close": "Закрити",
    "gui.btn_ok": "Зрозуміло",
    "gui.help_uid_title": "Що таке Telegram ID і як його дізнатися",
    "gui.help_uid_action": "⚡ Прив'язати в 1 клік",
    "gui.help_uid_body": (
        "Що таке Allowed User ID (Telegram ID)?\n\n"
        "Це унікальний цифровий номер вашого особистого акаунту в Telegram "
        "(наприклад: 123456789).\n"
        "Він потрібен для БЕЗПЕКИ, щоб бот слухався ТІЛЬКИ вас "
        "і повністю ігнорував команди від сторонніх користувачів.\n\n"
        "Як вказати свій ID (2 прості способи):\n\n"
        "1. Найлегший спосіб (в 1 клік):\n"
        "   Натисніть кнопку '⚡ Прив'язати в 1 клік' нижче або поруч із полем.\n"
        "   Команда прив'язки скопіюється в буфер. Надішліть її боту в Telegram, "
        "і ваш ID заповниться автоматично!\n\n"
        "2. Через спеціального бота:\n"
        "   Відкрийте в Telegram бота @userinfobot або @getmyid_bot і натисніть /start.\n"
        "   Скопіюйте надіслане число сюди."
    ),
    "gui.help_token_title": "Як отримати токен Telegram-бота",
    "gui.help_token_action": "🚀 Відкрити @BotFather",
    "gui.help_token_body": (
        "Як отримати Telegram Bot Token (за 1 хвилину):\n\n"
        "1. Відкрийте в Telegram офіційного бота @BotFather\n"
        "   (натисніть кнопку 'Відкрити @BotFather' нижче).\n\n"
        "2. Надішліть йому команду /newbot.\n\n"
        "3. Придумайте зрозумілу назву для бота (наприклад: Мій Помічник).\n\n"
        "4. Придумайте системний логін бота, що закінчується на bot\n"
        "   (наприклад: my_jarvis_helper_bot).\n\n"
        "5. BotFather видасть API-ключ такого вигляду:\n"
        "   7123456789:AAHAbc123xyz...\n\n"
        "6. Скопіюйте цей токен і вставте у поле 'Telegram Bot Token'."
    ),
    "gui.help_conv_title": "Що таке Сесія ШІ (Conversation ID)",
    "gui.help_conv_action": "⚡ Знайти останній чат",
    "gui.help_conv_body": (
        "Що таке Active Conversation ID (Сесія ШІ)?\n\n"
        "Це конкретний робочий діалог/чат у середовищі Google Antigravity (Jarvis IDE),\n"
        "до якого підключається Telegram-бот. Коли ви надсилаєте команду боту,\n"
        "він передає її саме в цей діалог із ШІ-агентом.\n\n"
        "Вам НЕ ПОТРІБНО шукати чи вводити довгий номер вручну:\n\n"
        "• Кнопка '⚡ Останній чат' — в 1 клік автоматично знайде і підключить\n"
        "  ваш найсвіжіший активний діалог із ШІ.\n\n"
        "• Кнопка '🔄 Список чатів' — завантажить назви всіх відкритих проєктів\n"
        "  у випадаючий список."
    ),
    "gui.help_gw_title": "Довідка щодо Шлюзу REST та Bearer Token",
    "gui.help_gw_body": (
        "Що таке Шлюз REST / MCP та Ключ авторизації (Bearer Token)?\n\n"
        "1. Шлюз REST / MCP — це внутрішній сервер, який працює\n"
        "   ТІЛЬКИ всередині вашого комп'ютера (127.0.0.1).\n"
        "   Він дозволяє скриптам і зовнішнім агентам миттєво передавати команди\n"
        "   в Telegram без затримок.\n\n"
        "2. Ключ авторизації (Bearer Token) — автоматичний пароль безпеки для\n"
        "   локальних запитів.\n\n"
        "ВАЖЛИВО ДЛЯ КОРИСТУВАЧА:\n"
        "Звичайному користувачеві тут НІЧОГО змінювати не потрібно — усе працює автоматично."
    ),
    "gui.quick_pair_title": "Прив'язка в 1 клік",
    "gui.quick_pair_body": (
        "Команду швидкої прив'язки згенеровано та скопійовано в буфер обміну!\n\n"
        "Надішліть її вашому боту в Telegram:\n{cmd}\n\n"
        "Після надсилання ваш Allowed User ID буде прив'язано автоматично.\n"
        "(Токен одноразовий, діє 120 секунд)"
    ),
    "gui.conv_pick_title": "Вибір чату",
    "gui.conv_pick_found": "Обрано найактуальніший діалог:\n\n{latest}\n\nПоле оновлено.",
    "gui.conv_pick_empty": "Активні сесії в brain не знайдено. Переконайтеся, що ядро запущено.",
    "gui.err_title": "Помилка",
    "gui.err_uid_int": "Allowed User ID має бути цілим числом.",
    "gui.err_token_validation": "Помилка валідації токенів:\n{errors}",
    "gui.save_ok_title": "Налаштування збережено",
    "gui.save_ok_msg": "Параметри успішно збережено. Міст перезапускається.",
    "gui.warn_no_bridge": "Міст Telegram не активний!",
    "gui.warn_no_uid": "Не вказано Allowed User ID у налаштуваннях!",
    "gui.ctx_copy": "Копіювати (Copy)",
    "gui.ctx_paste": "Вставити (Paste)",
    "gui.ctx_cut": "Вирізати (Cut)",
    "gui.ctx_select_all": "Виділити все (Select All)",

    # --- Telegram Slash Commands (/setMyCommands) ---
    "cmd.remote": "🎛 Універсальний пульт (Кіно ⟷ Музика)",
    "cmd.music": "🎵 Музичний пульт (Spotify / YouTube / Яндекс)",
    "cmd.movies": "📁 Провідник медіатеки (Фільми та Серіали)",
    "cmd.media": "📂 Відкрити медіатеку",
    "cmd.watch": "👁️ Моніторинг особистих чатів",
    "cmd.chat": "🔀 Обрати діалог / змінити проєкт",
    "cmd.status": "📊 Діагностика та статус моста",
    "cmd.update": "🔄 Перевірити оновлення програми",
    "cmd.lang": "🌐 Обрати мову інтерфейсу (RU/EN/DE/UK/ZH/ES)",
    "cmd.start": "🚀 Головне меню і привітання",

    # --- Telegram UI: Keyboards, Commands, Prompts & Alerts ---
    "tg.kb_dialog": "💬 Діалог: {title} ▾",
    "tg.kb_status": "📊 Статус",
    "tg.kb_remote": "🎬 Пульт PotPlayer",
    "tg.kb_media": "📁 Медіатека",
    "tg.kb_lang": "🌐 Мова",
    "tg.lang_menu_title": "🌐 **Вибір мови інтерфейсу (Telegram та Windows):**\nПоточна мова: **{current}**\n\nНатисніть потрібну мову нижче:",
    "tg.lang_changed_toast": "Мову змінено: {lang_name}",
    "tg.lang_changed_msg": "✅ Мову перемкнено на **{lang_name}**.\nМеню команд, клавіатуру в Telegram та інтерфейс програми оновлено.",
    "tg.btn_lang": "🌐 Мова ({code})",

    "tg.welcome": (
        "🤖 **Telegram Most for Windows v{version}** ({bridge_name})\n\n"
        "• Користувач: `{user_id}` (авторизовано)\n"
        "• Статус моста: `{status}`\n"
        "• Сесія UUID: `{session_id}`\n"
        "• Мова інтерфейсу: `{lang_name}`"
    ),
    "tg.session_autodiscover": "Автопошук",
    "tg.session_unset": "Не задано",
    "tg.status_text": (
        "📊 Діагностика Telegram Most v{version}\n"
        "• Агент: {agent}\n"
        "• Чат: {chat_title}\n"
        "{model_line}"
        "──────────\n"
        "• Статус з'єднання: {status}\n"
        "• Сесія UUID: {session_id}\n"
        "• REST/MCP Шлюз: 127.0.0.1:{port} (Активний)\n"
        "• Голосові відповіді: {voice_state}\n"
        "• Мова інтерфейсу: {lang_name}\n"
        "• Черга Outbox: {outbox_dir}\n"
    ),
    "tg.voice_on": "Увімкнено",
    "tg.voice_off": "Вимкнено",
    "tg.btn_check_updates": "🔄 Перевірити оновлення",
    "tg.unauthorized_action": "Дію заборонено: неавторизований чат",

    "tg.pair_success": "✅ Успішна прив'язка!\nВаш Telegram ID (`{user_id}`) прив'язано до моста **{bridge_name}**.\nТепер ви можете керувати ШІ безпосередньо звідси.",
    "tg.pair_already": "ℹ️ Ваш Telegram ID (`{user_id}`) вже авторизовано.",
    "tg.pair_invalid": "❌ Невірний або прострочений токен прив'язки (діє 120 сек). Згенеруйте новий у налаштуваннях на ПК.",
    "tg.status_connecting": "Запуск сервісів...",
    "tg.status_stopped": "Сервіс зупинено.",
    "tg.status_wait_pair": "Очікування команди /start pair_<token> для прив'язки...",

    # --- Watch Menu & Flow ---
    "tg.watch_menu_title": "Меню моніторингу:",
    "tg.watch_choose_delete": "Оберіть чат для видалення:",
    "tg.watch_prompt_input": "➕ Надішліть `@username` або `Назва групи, слово1, слово2`:",
    "tg.watch_prompt_full": (
        "➕ **Додавання чату до відстеження**\n\n"
        "Надішліть у відповідь повідомленням:\n"
        "• `@username` (для особистого контакту або каналу)\n"
        "• Або `Назва групи, слово1, слово2` (з ключовими словами для фільтрації)\n\n"
        "*Приклади:*\n"
        "• `@durov`\n"
        "• `Логістика, завантаження, договір, склад`\n\n"
        "Для скасування натисніть кнопку нижче:"
    ),
    "tg.watch_await_input_toast": "Очікую введення даних...",
    "tg.watch_btn_cancel": "◀️ Скасувати",
    "tg.watch_btn_back": "◀️ Назад до меню",
    "tg.watch_btn_add": "➕ Додати чат",
    "tg.watch_btn_del": "➖ Видалити чат",
    "tg.watch_btn_refresh": "🔄 Оновити",
    "tg.watch_btn_remove_item": "❌ Видалити: {name}",
    "tg.watch_kw_hint": " (grep: {count} сл.)",
    "tg.watch_kw_line": "\nФільтр слів: `{keywords}`",
    "tg.watch_added_linked": "✅ Чат **{name}** додано і пов'язано з контактом:\n**{full_name}**{user_hint} (ID: `{chat_id}`){kw_text}",
    "tg.watch_multi_match": "🔍 Знайдено кілька контактів за запитом «{name}». Оберіть потрібний:",
    "tg.watch_added_pending": "✅ Чат **{name}** додано до відстеження!{kw_text}\nℹ️ *У верхніх діалогах не знайдено — міст автоматично зв'яже ID при першому повідомленні.*",
    "tg.watch_removed": "🗑️ Чат **{name}** видалено з відстеження.",
    "tg.watch_not_found": "❌ Чат '{name}' не знайдено.",
    "tg.watch_toggled_ok": "Статус змінено",
    "tg.watch_toggled_err": "Помилка",
    "tg.watch_del_toast": "Оберіть чат для видалення",
    "tg.watch_back_toast": "Головне меню",
    "tg.watch_rm_toast": "Чат видалено",
    "tg.watch_ref_toast": "Оновлено",
    "tg.watch_picked_toast": "Контакт обрано!",
    "tg.watch_picked_msg": "✅ Чат **{name}** успішно прив'язано до:\n**{full_name}**{user_hint} (ID: `{chat_id}`)",
    "tg.watch_choice_expired": "Вибір застарів або не знайдено",

    # --- Drafts & Responses (W1/W2) ---
    "tg.draft_bad_btn_format": "Некоректний формат кнопки",
    "tg.draft_bad_idx": "Некоректний індекс варіанта",
    "tg.draft_not_found": "Чернетку не знайдено або вже надіслано",
    "tg.draft_in_flight": "⏳ Вже надсилається, зачекайте...",
    "tg.draft_opt_not_found": "Варіант не знайдено",
    "tg.draft_watcher_inactive": "Помилка: Watcher не активний",
    "tg.draft_self_target_toast": "🛑 Заблоковано: невірний отримувач",
    "tg.draft_self_target_msg": "🛑 **Надсилання заблоковано (Anti-Self-Target):** отримувач не визначений або збігається з власником акаунту. Чернетку збережено.",
    "tg.draft_react_sending": "⏳ Встановлюю реакцію {emoji}...",
    "tg.draft_opt_sending": "⏳ Надсилаю варіант {num}...",
    "tg.draft_msg_sending": "⏳ Надсилаю повідомлення...",
    "tg.draft_react_done": "✅ Реакцію {emoji} встановлено на повідомлення {target}.",
    "tg.draft_opt_done": "✅ Варіант {num} надіслано {target}:\n> {text}",
    "tg.draft_msg_done": "✅ Повідомлення надіслано {target}!",
    "tg.draft_opt_fail": (
        "⚠️ **Не вдалося надіслати варіант {num} ({target})**\n"
        "Причина: `{reason}`\n"
        "Чернетку збережено — натисніть кнопку ще раз для повторного надсилання."
    ),
    "tg.draft_msg_fail": (
        "⚠️ **Не вдалося надіслати повідомлення ({target})**\n"
        "Причина: `{reason}`\n"
        "Чернетку збережено — натисніть кнопку ще раз для повторного надсилання."
    ),
    "tg.draft_unknown_err": "невідома помилка MTProto",
    "tg.draft_timeout_err": "TIMEOUT: перевищено час очікування відповіді від MTProto (12 сек)",
    "tg.draft_cancelled_toast": "Скасовано",
    "tg.draft_cancelled_msg": "❌ Надсилання скасовано",
    "tg.draft_already_replied": "✅ Ви вже відповіли самі — чернетку знято.",
    "tg.draft_options_header": "📝 **Варіанти відповіді для {target}**:",
    "tg.draft_option_block": "\n{badge} **Варіант {num}:**\n> {text}",
    "tg.draft_option_btn": "{badge} Варіант {num}: {preview}",
    "tg.draft_btn_send": "✅ Надіслати",
    "tg.draft_btn_cancel": "❌ Скасувати",
    "tg.draft_single_header": "📝 **Підготовлено відповідь для {target}**:\n> {text}",
    "tg.draft_default_target": "співрозмовника",

    # --- Chat Selection Menu ---
    "tg.chat_choose": "Оберіть активний чат:",
    "tg.chat_pin_current": "📌 Закріпити поточний: {title}",
    "tg.chat_btn_pin": "➕ Закріпити",
    "tg.chat_btn_unpin": "➖ Відкріпити",
    "tg.chat_btn_refresh": "🔄 Оновити",
    "tg.chat_btn_all": "📚 Усі діалоги Antigravity (з бази)",
    "tg.chat_btn_unpin_item": "❌ Відкріпити: {name}",
    "tg.chat_btn_back": "◀️ Назад",
    "tg.chat_btn_prev": "⬅️ Назад",
    "tg.chat_btn_next": "Далі ➡️",
    "tg.chat_page": "Стор {cur}/{total}",
    "tg.chat_refreshed": "Список оновлено",
    "tg.chat_unpinned": "Профіль відкріплено",
    "tg.chat_pinned": "Профіль закріплено",
    "tg.chat_switched_msg": "✅ Активний чат перемкнено на сесію:\n`{title}`",
    "tg.chat_switched_toast": "Чат перемкнено",

    # --- HITL & Incoming Media ---
    "tg.hitl_default_prompt": "Потрібне підтвердження дії",
    "tg.hitl_action": "⚙️ **Дія:** `{action}`\n\n",
    "tg.hitl_request": "🛡️ **Запит підтвердження дії (Human-in-the-Loop)**\n\n{action_header}📝 **Опис:**\n{prompt}\n\n⏳ _Очікування рішення користувача ({timeout}с)..._",
    "tg.hitl_btn_allow": "✅ Дозволити",
    "tg.hitl_btn_deny": "❌ Відхилити",
    "tg.hitl_verdict_allow": "✅ **Дозволено користувачем**",
    "tg.hitl_verdict_deny": "❌ **Відхилено користувачем**",
    "tg.hitl_resolved": "🛡️ **Запит підтвердження дії**\n\n{action_header}📝 **Опис:**\n{prompt}\n\n📌 **Вердикт:** {verdict}",
    "tg.hitl_timeout": "🛡️ **Запит підтвердження дії**\n\n{action_header}📝 **Опис:**\n{prompt}\n\n⏳ **Статус:** ⚠️ _Вичерпано час очікування ({timeout}с). Дію відхилено._",
    "tg.hitl_toast_allow": "Дію дозволено ✅",
    "tg.hitl_toast_deny": "Дію відхилено ❌",
    "tg.hitl_expired": "Запит більше не активний",
    "tg.voice_dl_err": "⚠️ Помилка завантаження голосового повідомлення.",
    "tg.voice_recognized": "🎙️ *Розпізнано:* {text}",
    "tg.voice_stt_fail": "⚠️ Не вдалося розпізнати голосову нотатку.",
    "tg.photo_too_big": "⚠️ Фотографія перевищує ліміт 20 МБ і не була завантажена.",
    "tg.photo_dl_err": "⚠️ Помилка під час завантаження фотографії з Telegram.",
    "tg.video_too_big": "⚠️ Відеозапис перевищує ліміт 20 МБ і не був завантажений.",
    "tg.video_dl_err": "⚠️ Помилка під час завантаження відео з Telegram.",
    "tg.doc_too_big": "⚠️ Документ перевищує ліміт 20 МБ і не був завантажений.",
    "tg.doc_dl_err": "⚠️ Помилка під час завантаження документа з Telegram.",
    "tg.watched_no_caption": "[Скриншот / зображення без підпису]",
    "tg.watched_notify_group": "🔔 **Вхідне повідомлення у '{chat}' від {sender}**{handle}:\n> {text}",
    "tg.watched_notify_private": "🔔 **Вхідне повідомлення від {sender}**{handle}:\n> {text}",
    "tg.watched_media_multi": "📸 Медіа з '{source}'",
    "tg.watched_media_single": "📸 Скриншот з '{source}'",
    "tg.media_dir_connected": "✅ **Папку підключено до Медіатеки:**\n`{path}`\n\n{listing}",
    "tg.conv_unset_warn": "⚠️ Увага: Conversation ID не налаштовано. Відкрийте Налаштування для вибору активної сесії.",

    # --- PotPlayer & System Media Remotes ---
    "remote.pot_btn_rw30": "⏪ -30с",
    "remote.pot_btn_play_pause": "⏯️ Плей/Пауза",
    "remote.pot_btn_ff30": "⏩ +30с",
    "remote.pot_btn_voldn": "🔉 Тихіше",
    "remote.pot_btn_volup": "🔊 Гучніше",
    "remote.pot_btn_mute": "🔇 Mute",
    "remote.pot_btn_prev": "⏮️ Попер.",
    "remote.pot_btn_fullscreen": "📺 Повний екран",
    "remote.pot_btn_next": "⏭️ Наст.",
    "remote.pot_btn_launch": "🚀 Запустити плеєр",
    "remote.pot_btn_close_player": "🛑 Закрити плеєр",
    "remote.btn_refresh_status": "🔄 Оновити статус",
    "remote.btn_hide": "✖️ Приховати пульт",
    "remote.btn_to_music": "🎵 Перемкнути на Музику (Spotify/YouTube)",
    "remote.btn_to_cinema": "🎬 Перемкнути на Кіно (PotPlayer)",
    "remote.sys_btn_prev": "⏮️ Попер. трек",
    "remote.sys_btn_play_pause": "⏯️ Плей / Пауза",
    "remote.sys_btn_next": "⏭️ Наст. трек",
    "remote.pot_header": "🎬 **Сенсорний пульт PotPlayer**",
    "remote.pot_status_line": "{icon} **Статус:** {label}",
    "remote.pot_now_playing": "▶️ **Зараз грає:**\n`{title}`",
    "remote.pot_controls_hint": "⚡ _Керуйте відтворенням кнопками нижче:_",
    "remote.pot_closed_status": "⚪ **Статус:** _PotPlayer закрито_",
    "remote.pot_closed_hint": "Натисніть кнопку нижче для запуску плеєра.",
    "remote.state_playing": "Відтворення",
    "remote.state_paused": "На паузі",
    "remote.state_stopped": "Зупинено",
    "remote.pot_title_stopped": "Не запущено",
    "remote.pot_title_idle": "Відтворення / Очікування",
    "remote.sys_header_active": "🎵 **Музичний пульт ({source})**",
    "remote.sys_source_line": "{icon} **Джерело:** {source}",
    "remote.sys_now_playing": "▶️ **Зараз грає:**\n`{track} ({source})`",
    "remote.sys_hint_active": "⚡ _Глобальне керування мультимедіа Windows:_",
    "remote.sys_header_idle": "🎵 **Музичний пульт (Spotify / YouTube / Яндекс)**",
    "remote.sys_status_idle": "⚪ **Статус:** _Активний аудіоплеєр не виявлено_",
    "remote.sys_hint_idle": "Кнопки нижче керують глобальними медіа-клавішами та системною гучністю Windows.",
    "remote.sys_source_fallback": "Системне аудіо Windows",
    "remote.sys_switched": "🎛️ Активний плеєр: {source}",
    "remote.sys_btn_fullscreen": "⛶ На весь екран",
    "remote.sys_btn_exit_fullscreen": "↙️ Згорнути",
    "remote.sys_cmd_fullscreen": "⛶ Повний екран (F)",
    "remote.sys_cmd_exit_fullscreen": "↙️ Вихід із повного екрана (Esc)",
    "remote.sys_err_no_browser": "⚠️ Вікно браузера з YouTube не знайдено",
    "remote.sys_track_idle": "Фоновий плеєр не виявлено (кнопки керують системним звуком)",
    "remote.toast_mode_music": "🎵 Режим: Музика (Spotify / YouTube)",
    "remote.toast_mode_cinema": "🎬 Режим: Кіно (PotPlayer)",
    "remote.toast_hidden": "Пульт приховано",
    "remote.toast_refreshed": "Статус оновлено",
    "remote.cmd_play_pause": "⏯️ Плей / Пауза",
    "remote.cmd_stop": "⏹️ Стоп",
    "remote.cmd_prev": "⏮️ Попер. серія",
    "remote.cmd_next": "⏭️ Наст. серія",
    "remote.cmd_rw5": "⏪ Перемотка -5с",
    "remote.cmd_ff5": "⏩ Перемотка +5с",
    "remote.cmd_rw30": "⏪ Перемотка -30с",
    "remote.cmd_ff30": "⏩ Перемотка +30с",
    "remote.cmd_volup": "🔊 Гучніше",
    "remote.cmd_voldn": "🔉 Тихіше",
    "remote.cmd_mute": "🔇 Звук увімк/вимк",
    "remote.cmd_audio": "🗣 Зміна озвучки",
    "remote.cmd_subs": "💬 Субтитри увімк/вимк",
    "remote.cmd_fullscreen": "⛶ Повний екран",
    "remote.sys_cmd_next": "⏭️ Наст. трек",
    "remote.sys_cmd_prev": "⏮️ Попер. трек",
    "remote.err_not_running": "⚠️ PotPlayer не запущено",
    "remote.err_win_only": "⚠️ Підтримується лише на Windows",
    "remote.msg_closing": "🛑 PotPlayer закривається...",
    "remote.err_close_fail": "⚠️ Не вдалося закрити PotPlayer",
    "remote.err_unknown_cmd": "Невідома команда: {action}",
    "remote.err_send_cmd": "⚠️ Помилка надсилання команди",
    "remote.err_file_not_found": "⚠️ Файл не знайдено: {name}",
    "remote.err_bad_ext": "⚠️ Непідтримуване розширення файлу: {ext}",
    "remote.err_exe_not_found": "⚠️ PotPlayer.exe не знайдено",
    "remote.msg_started_file": "▶️ Запущено: {name}",
    "remote.msg_launching": "🚀 PotPlayer запускається...",
    "remote.err_launch": "Помилка запуску: {error}",
    "remote.err_key": "⚠️ Помилка надсилання клавіші: {error}",

    # --- Media Library ---
    "medialib.disabled": "📁 **Медіатеку вимкнено**\n\nУвімкніть провідник медіатеки в налаштуваннях програми.",
    "medialib.btn_close": "✖️ Закрити",
    "medialib.btn_close_lib": "✖️ Закрити медіатеку",
    "medialib.btn_add": "➕ Додати медіатеку",
    "medialib.btn_del": "🗑️ Видалити медіатеку",
    "medialib.btn_back": "↩️ Назад до медіатеки",
    "medialib.btn_root": "📁 В корінь медіатеки",
    "medialib.btn_up": "📁 На рівень вгору",
    "medialib.btn_to_roots": "📁 До списку каталогів",
    "medialib.btn_prev": "⬅️ Попер.",
    "medialib.btn_next": "Наст. ➡️",
    "medialib.no_roots": "📁 **Медіатека**\n\n⚠️ **Не знайдено доступних папок з фільмами.**\nПеревірені шляхи:\n{paths}",
    "medialib.empty_paths": "• _(порожньо)_",
    "medialib.folder_missing": "📁 **Медіатека**\n\n⚠️ Папку не знайдено або вона недоступна.",
    "medialib.multi_header": "📁 **Медіатека** (Стор. {cur}/{total})\nОберіть диск або каталог:",
    "medialib.root_header": "📁 **Медіатека** (Стор. {cur}/{total})\nКаталог: `{path}`",
    "medialib.sub_header": "📂 **{crumb}** (Стор. {cur}/{total})",
    "medialib.empty_dir": "\n\n_(У цій папці немає відеофайлів або підпапок)_",
    "medialib.add_title": "➕ **Додавання папки до Медіатеки**\nНатисніть на знайдений каталог нижче або надішліть повний шлях повідомленням у чат (наприклад: `D:\\Movies` або `C:\\Media`).{found}",
    "medialib.add_found": "\n\n💡 **Знайдені каталоги на дисках:**\n{dirs}",
    "medialib.add_none": "\n\n_(Додаткові папки з фільмами на дисках не знайдено)_",
    "medialib.items_count": " ({count} ел.)",
    "medialib.del_title": "🗑️ **Видалення каталогу з Медіатеки**\n\nНатисніть на папку, яку хочете відключити:\n{dirs}",
    "medialib.toast_closed": "Медіатеку закрито",
    "medialib.toast_added": "✅ Додано: {name}",
    "medialib.toast_dir_missing": "Каталог не знайдено",
    "medialib.toast_removed": "🗑️ Папку відключено",
    "medialib.toast_remove_err": "Помилка при відключенні",
    "medialib.toast_page": "Стор. {page}",
    "medialib.toast_file_missing": "⚠️ Файл не знайдено або недоступний",
    "medialib.toast_launch_err": "⚠️ Помилка запуску файлу",

    # --- Auto-Updater ---
    "updater.default_notes": "- Покращення стабільності та безпеки",
    "updater.tg_notify": "🚀 **Доступне оновлення Telegram Most v{version}!**\n*Що нового:*\n{notes}\n\n🔒 Контрольну суму SHA-256 перевірено за релізом.",
    "updater.btn_apply": "⬇️ Завантажити й оновити",
    "updater.btn_later": "❌ Нагадати пізніше",
    "updater.checking_toast": "Перевіряю оновлення на GitHub...",
    "updater.up_to_date_msg": "✅ У вас встановлено актуальну версію (**v{version}**).",
    "tray.upd_confirm_title": "Доступне оновлення Telegram Most",
    "tray.upd_confirm_body": "Доступна нова версія Telegram Most v{version}.\n\nЗавантажити та встановити зараз?",
    "updater.post_update_ok": "✅ Оновлення Telegram Most до v{version} успішно завершено! Міст знову в мережі.",
    "updater.post_update_rollback": "⚠️ Оновлення до v{target} не застосувалося — система повернулася до v{current}.",
    "updater.not_init": "⚠️ Службу оновлення не ініціалізовано.",
    "updater.later_toast": "Нагадування про версію v{version} відкладено.",
    "updater.later_msg": "⏸ Оновлення до **v{version}** відкладено. Ви завжди можете запустити його через меню «Статус».",
    "updater.downloading_toast": "Починаю завантаження v{version}...",
    "updater.downloading_msg": "⏳ **Завантаження Telegram Most v{version}...**\nПеревіряється контрольна сума SHA-256.",
    "updater.inactive": "⚠️ Служба оновлення не активна.",
    "updater.no_metadata": "⚠️ Не вдалося отримати метадані релізу.",
    "updater.ready_applying": "✅ Архів **v{version}** завантажено й перевірено за SHA-256.\n🔄 Виконується плавна зупинка моста та встановлення оновлення (5–10 сек)...",
    "updater.error_msg": "❌ **Помилка оновлення:** {error}",

    # --- UserbotWatcher Errors ---
    "watcher.err_offline": "Юзербот не підключений до MTProto.",
    "watcher.err_inactive": "Юзербот не активний.",
    "watcher.err_rate_limit": "Перевищено ліміт частоти надсилання (TokenBucket cooldown).",
    "watcher.err_invalid_recipient": "Не вдалося визначити отримувача '{target}'.",
    "watcher.err_self_reaction": "Заблоковано спробу поставити реакцію самому собі (Anti-Self-Target).",
    "watcher.err_self_message": "Заблоковано надсилання самому собі у «Збережене» (Anti-Self-Target).",
    "watcher.err_flood_wait": "Обмеження Telegram FloodWait ({seconds} сек).",

    # --- Hermes Agent Backend (v1.5.1+) ---
    "gui.bridge_backend": "Агент (Backend):",
    "gui.hermes_profile": "Профіль Hermes:",
    "cmd.profile": "👤 Профіль Hermes",
    "cmd.model": "🧠 Модель Hermes",
    "cmd.kb": "⌨️ Показати/сховати кнопки",
    "tg.hermes_new_chat": "Новий чат",
    "tg.hermes_new_chat_btn": "➕ Новий чат Hermes",
    "tg.hermes_new_chat_msg": "✨ Режим нового чату Hermes активовано. Наступне повідомлення почне нову сесію.",
    "tg.hermes_err": "⚠️ Помилка Hermes: {error}",
    "tg.hermes_profile_btn": "👤 Профіль: {profile}",
    "tg.hermes_model_btn": "🧠 Модель",
    "tg.hermes_profile_menu": "👤 **Вибір профілю Hermes**\nПоточний профіль: `{profile}`\n\nОберіть профіль:",
    "tg.hermes_profile_switched": "✅ Профіль Hermes перемкнено на `{profile}`.\nОберіть чат цього профілю нижче:",
    "tg.hermes_model_loading": "⏳ Завантажую каталог моделей Hermes (`{profile}`)...",
    "tg.hermes_model_providers_title": "🧠 **Налаштування моделі Hermes ({profile})**\nПоточна модель: `{model}`\nПровайдер: `{provider}`\n\nОберіть провайдера:",
    "tg.hermes_model_list_title": "🧠 **Моделі провайдера {provider}** ({profile})\nПоточна: `{model}`\n\nОберіть модель:",
    "tg.hermes_model_switched": "✅ Модель профілю `{profile}` змінено:\n• Провайдер: `{provider}`\n• Модель: `{model}`\n*(Синхронізовано з config.yaml Hermes)*",
    "tg.hermes_only_cmd": "ℹ️ Ця команда доступна лише для мостів із бекендом Hermes.",
    "tg.watch_antigravity_only": "ℹ️ Моніторинг особистих чатів (/watch) працює лише у темі Antigravity.",
    "tg.btn_close": "✖️ Закрити",
    "tg.panel_closed": "✖️ Меню закрито.",
    "tg.kb_hide": "🔽 Сховати",
    "tg.kb_hidden_msg": "🔽 Нижню панель приховано. Усі команди доступні в кнопці «Меню» або поверніть панель командою /kb.",
    "tg.kb_shown_msg": "⌨️ Нижню панель кнопок показано.",
    "tg.btn_toggle_kb_show": "⌨️ Показати панель",
    "tg.btn_toggle_kb_hide": "🔽 Сховати панель",
    "tg.status_hermes_block": "• Профіль Hermes: `{profile}`\n• Модель: `{model}` (`{provider}`)\n",
    "tg.status_agent_hermes": "🤖 Hermes (профіль: {profile})",
    "tg.status_agent_antigravity": "⚡ Antigravity",
    "tg.status_model_line": "• Модель: {model} ({provider})\n",
    "tg.chat_choose_scoped": "{agent} — оберіть активний чат:",
    "cmd.topics": "🧵 Теми агентів (Єдиний чат)",
    "tg.btn_topics": "🧵 Теми агентів",
    "tg.topics_menu_title": "🧵 **Теми Telegram (Єдиний бот для всіх агентів)**\n{route_info}\n\nКожна тема зберігає власну стрічку історії для обраного агента та профілю.",
    "tg.topics_auto_btn": "✨ Автостворення тем (Antigravity + Hermes)",
    "tg.topics_bind_ag_btn": "⚡ Прив'язати цю тему до Antigravity",
    "tg.topics_bind_hermes_btn": "🤖 Прив'язати до Hermes ({profile})",
    "tg.topics_created_ok": "✅ **Теми створено в чаті з ботом:**\n{list}\n\nВідкрийте потрібну тему та пишіть туди напряму — відповіді агентів не перетинаються.",
    "tg.topics_need_botfather": "⚠️ **Telegram відхилив створення тем:** `{error}`\n\nЩоб увімкнути теми в цьому боті:\n1. Відкрийте **@BotFather** і натисніть синю кнопку **Open** знизу ліворуч (міні-застосунок BotFather).\n2. Оберіть цього бота → **Bot Settings** → увімкніть **Threaded Mode**.\n3. Натисніть автостворення тем ще раз.",
    "tg.topics_bound_ok": "✅ Цю тему прив'язано до: `{target}`.",
    "tg.topics_not_in_topic": "ℹ️ Спочатку зайдіть усередину потрібної теми (або натисніть автостворення).",
    "tg.hermes_working_progress": "⏳ Hermes (`{profile}`) ще виконує завдання (кроків: {steps}, ~{mins} хв)…",
    "tg.hermes_waiting_extended": "⏳ Hermes (`{profile}`) живий і ще готує відповідь (~{mins} хв) — подовжую очікування (+{ext_mins} хв)…",
    "tg.hermes_request_accepted": "⏳ Запит передано Hermes (`{profile}`), очікую відповідь…",
}
