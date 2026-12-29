"""Russian locale (ru) for Telegram Most for Windows v1.4.0."""

STRINGS = {
    # --- System Tray ---
    "tray.settings": "⚙️ Панель настроек",
    "tray.restart": "🔄 Перезапустить Telegram-мост",
    "tray.outbox": "📁 Папка Outbox",
    "tray.logs": "📜 Журнал событий",
    "tray.check_updates": "🔄 Проверить обновления",
    "tray.language": "🌐 Язык интерфейса",
    "tray.exit": "❌ Выход",
    "tray.init_tooltip": "Telegram Most (Инициализация...)",
    "tray.started_title": "Telegram Most запущен",
    "tray.started_body": "Приложение активно в системном трее Windows",
    "tray.no_bridges": "Нет активных мостов",
    "tray.all_active": "Все мосты активны",
    "tray.status_error_prefix": "Ошибка: ",
    "tray.connecting": "Подключение...",
    "tray.update_notify_title": "Telegram Most — Обновление",
    "tray.update_notify_body": "Доступна новая версия v{version}",
    "tray.up_to_date_body": "У вас установлена актуальная версия (v{version})",

    # --- Settings GUI: Window & Tabs & Bottom Bar ---
    "gui.window_title": "Telegram Most v{version} — Настройки",
    "gui.save_apply": "💾 Сохранить и применить",
    "gui.checking": "⏳ Проверка...",
    "gui.hide_to_tray": "Свернуть в трей",
    "gui.language_label": "🌐 Язык:",
    "gui.tab_settings": " ⚙️ Настройки моста ",
    "gui.tab_gateway": " 🌐 Шлюз REST / MCP ",
    "gui.tab_remote": " 🎛 Пульт ДУ ",
    "gui.tab_medialib": " 📁 Медиатека ",
    "gui.tab_logs": " 📜 Журнал ",

    # --- Settings GUI: Bridge Settings Tab ---
    "gui.bridge_header": "Конфигурация Telegram-моста",
    "gui.bridge_sub": "Связующий мост между Telegram и сессией локального ядра ИИ Antigravity",
    "gui.select_bridge": "Выберите Telegram-мост:",
    "gui.btn_add": "➕ Добавить",
    "gui.btn_del": "🗑️ Удалить",
    "gui.token_label": "Telegram Bot Token:",
    "gui.btn_token_help": "❓ Как получить токен?",
    "gui.show": "Показать",
    "gui.btn_test_token": "🔍 Проверить токен",
    "gui.token_checking": "⏳ Проверка токена в Telegram API...",
    "gui.bridge_enabled": "Мост включен",
    "gui.bridge_name": "Имя моста:",
    "gui.uid_label": "Allowed User ID:",
    "gui.btn_uid_help": "❓ Инструкция к ID",
    "gui.btn_quick_pair": "🔗 Привязать в 1 клик",
    "gui.conv_label": "Active Conversation ID (Сессия ИИ):",
    "gui.btn_conv_help": "❓ Что такое Сессия ИИ?",
    "gui.btn_conv_list": "🔄 Список чатов",
    "gui.btn_conv_latest": "⚡ Последний чат",
    "gui.conv_hint": "Выберите диалог из списка или вставьте точный UUID нужного чата Antigravity",
    "gui.options_group": " Параметры работы ",
    "gui.opt_autostart": "Запускать вместе с Windows (автозапуск)",
    "gui.opt_minimized": "Запускать свернутым в системный трей",
    "gui.opt_voice": "Включить синтез голосовых ответов (TTS)",
    "gui.opt_remote_hint": "🎛 Сенсорный пульт и медиатека: доступны в Telegram по кнопкам или /remote, /movies",
    "gui.upd_group": " 🔄 Обновление программы (GitHub Releases) ",
    "gui.upd_auto_check": "Автоматически проверять обновления (раз в 24 часа)",
    "gui.upd_check_now": "🔍 Проверить сейчас",
    "gui.upd_status_idle": "Статус: нажмите «Проверить сейчас»",
    "gui.upd_status_checking": "⏳ Проверка обновлений на GitHub...",
    "gui.upd_status_found": "🚀 Найдена версия v{version}!",
    "gui.upd_status_latest": "✅ У вас установлена актуальная версия",
    "gui.upd_status_inactive": "⚠️ Служба обновления не активна",
    "gui.upd_status_error": "⚠️ Ошибка: {error}",
    "gui.upd_install_now": "⬇️ Установить v{version}",
    "gui.upd_downloading": "⏳ Скачивание v{version} ({pct}%)...",
    "gui.upd_applying": "🔄 Установка v{version} и перезапуск...",

    # --- Settings GUI: Gateway Tab ---
    "gui.gw_header": "Локальный REST-шлюз и MCP Proxy",
    "gui.gw_sub": "Высокоскоростная замена Outbox-файлов: мгновенная доставка сообщений, стриминг токенов и long-polling.",
    "gui.gw_note_title": "💡 В этой вкладке ничего настраивать не нужно!",
    "gui.gw_btn_help": "❓ Подробная справка",
    "gui.gw_note_body": (
        "Шлюз REST и MCP работает полностью автономно внутри вашего компьютера (127.0.0.1).\n"
        "Ключ авторизации (Bearer Token) создаётся автоматически для защиты локального порта\n"
        "от несанкционированного доступа. Пользователю здесь ничего менять не требуется."
    ),
    "gui.gw_status_group": " Состояние шлюза ",
    "gui.gw_server_status": "Статус сервера:",
    "gui.gw_server_active": "  🟢 АКТИВЕН (127.0.0.1)",
    "gui.gw_port_info": "Сетевой порт: {port}  |  Привязка: Loopback Only (DNS Rebinding Protected)",
    "gui.gw_token_group": " Ключ авторизации шлюза (Bearer Token) ",
    "gui.gw_copy_token": "📋 Копировать токен",
    "gui.gw_token_copied_title": "Шлюз REST / MCP",
    "gui.gw_token_copied_msg": "Bearer Token скопирован в буфер обмена!",
    "gui.gw_mcp_group": " Протокол контекста модели (MCP Server) ",
    "gui.gw_stdio_cmd": "Команда STDIO:",
    "gui.gw_copy_mcp": "📋 Скопировать JSON-конфиг",
    "gui.gw_mcp_copied_title": "MCP Proxy",
    "gui.gw_mcp_copied_msg": "Конфиг MCP скопирован в буфер обмена!\nВставьте его в mcp_config.json вашего ИИ-ассистента.",
    "gui.gw_endpoints_group": " Доступные REST-эндпоинты ",
    "gui.gw_ep_outbox": "Отправка сообщений и медиа",
    "gui.gw_ep_stream": "Потоковый стриминг токенов (real-time)",
    "gui.gw_ep_wait": "Лонг-поллинг входящих сообщений",
    "gui.gw_ep_health": "Проверка работоспособности шлюза",

    # --- Settings GUI: Remote Tab ---
    "gui.rem_header": "🎛 Универсальный медиапульт",
    "gui.rem_sub": "Двухрежимное управление: видеоплеер Daum PotPlayer и системные аудиоплееры (Яндекс Музыка, Spotify, YouTube).",
    "gui.rem_pot_group": " 🎬 Daum PotPlayer (Режим Кинозал) ",
    "gui.rem_status": "Статус:",
    "gui.rem_checking": "  Проверка...",
    "gui.rem_file": "Файл:",
    "gui.rem_pot_running": "  🟢 PotPlayer запущен и обнаружен",
    "gui.rem_pot_active_empty": "Активно (файл не открыт)",
    "gui.rem_pot_stopped": "  ⚪ PotPlayer не запущен",
    "gui.rem_pot_off": " Плеер выключен",
    "gui.rem_pot_launch_ok": "🚀 Команда запуска PotPlayer отправлена!",
    "gui.rem_pot_launch_fail": "Не удалось запустить: {error}",
    "gui.rem_launch": "🚀 Запустить плеер",
    "gui.rem_close_player": "🛑 Закрыть плеер",
    "gui.rem_rw30": "⏪ -30 сек",
    "gui.rem_play_pause": "⏯️ Пауза / Плей",
    "gui.rem_ff30": "⏩ +30 сек",
    "gui.rem_voldn": "🔉 Тише",
    "gui.rem_mute": "🔇 Без звука",
    "gui.rem_volup": "🔊 Громче",
    "gui.rem_prev_ep": "⏮️ Пред. серия",
    "gui.rem_fullscreen": "📺 Полный экран",
    "gui.rem_next_ep": "⏭️ След. серия",
    "gui.rem_sys_group": " 🎵 Системная музыка (Яндекс Музыка / Spotify / YouTube) ",
    "gui.rem_bg_player": "Фоновый плеер:",
    "gui.rem_sys_none": "  ⚪ Плееры не обнаружены (клавиши работают глобально)",
    "gui.rem_prev_track": "⏮️ Пред. трек",
    "gui.rem_next_track": "⏭️ След. трек",
    "gui.rem_tg_group": " Интеграция с Telegram ",
    "gui.rem_tg_hint": "Управление с телефона:",
    "gui.rem_btn_send_cinema": "🎬 Открыть пульт Кино в Telegram",
    "gui.rem_btn_send_music": "🎵 Открыть пульт Музыки в Telegram",
    "gui.rem_btn_refresh": "🔄 Обновить статус",
    "gui.rem_tg_kb_updated": "📱 Клавиатура и пульт обновлены!",
    "gui.rem_tg_sent": "Пульт управления отправлен вам в Telegram!",
    "gui.rem_tg_send_err": "Не удалось отправить пульт: {error}",

    # --- Settings GUI: Media Library Tab ---
    "gui.ml_header": "📁 Медиатека (Фильмы и Сериалы)",
    "gui.ml_sub": "Каталоги для сканирования видеофайлов и сериалов. Поддерживает быстрый запуск через Telegram-бота (/movies).",
    "gui.ml_dirs_group": " Подключенные папки медиатеки ",
    "gui.ml_btn_add": "➕ Добавить медиатеку...",
    "gui.ml_btn_remove": "🗑️ Удалить медиатеку",
    "gui.ml_btn_reset": "🔄 Сброс к умолчаниям",
    "gui.ml_choose_dir": "Выберите папку с фильмами / сериалами",
    "gui.ml_opts_group": " Параметры воспроизведения ",
    "gui.ml_opt_fullscreen": "Открывать видео на полный экран при запуске из Telegram",
    "gui.ml_tg_open_label": "Открыть медиатеку на телефоне:",
    "gui.ml_btn_open_tg": "📱 Открыть медиатеку в Telegram",
    "gui.ml_not_init": "Сервис медиатеки не инициализирован в активном мосте!",
    "gui.ml_kb_updated": "📱 Нижняя клавиатура обновлена! Кнопка «📁 Медиатека» готова.",
    "gui.ml_sent_tg": "Проводник медиатеки успешно отправлен в Telegram!",
    "gui.ml_send_err": "Не удалось отправить медиатеку: {error}",

    # --- Settings GUI: Logs Tab ---
    "gui.logs_clear": "🗑️ Очистить",
    "gui.logs_export": "💾 Экспорт в TXT",
    "gui.logs_folder": "📁 Папка логов",
    "gui.logs_export_title": "Экспорт",
    "gui.logs_export_msg": "Журнал успешно экспортирован в:\n{path}",

    # --- Settings GUI: Dialogs, Bridges & Validation ---
    "gui.bridge_add_title": "Новый Telegram-мост",
    "gui.bridge_add_prompt": "Введите название для нового бота (например: 'Рабочий Jarvis'):",
    "gui.bridge_del_warn_last": "Нельзя удалить последний оставшийся мост!",
    "gui.bridge_del_confirm_title": "Удаление",
    "gui.bridge_del_confirm_msg": "Удалить выбранный мост?",
    "gui.btn_close": "Закрыть",
    "gui.btn_ok": "Понятно",
    "gui.help_uid_title": "Что такое Telegram ID и как его узнать",
    "gui.help_uid_action": "⚡ Привязать в 1 клик",
    "gui.help_uid_body": (
        "Что такое Allowed User ID (Telegram ID)?\n\n"
        "Это уникальный цифровой номер вашего личного аккаунта в Telegram "
        "(например: 123456789).\n"
        "Он необходим для БЕЗОПАСНОСТИ, чтобы бот слушался ТОЛЬКО вас "
        "и полностью игнорировал команды от посторонних пользователей.\n\n"
        "Как указать свой ID (2 простых способа):\n\n"
        "1. Самый лёгкий способ (в 1 клик):\n"
        "   Нажмите кнопку '⚡ Привязать в 1 клик' ниже или рядом с полем.\n"
        "   Команда привязки скопируется в буфер. Отправьте её вашему боту в Telegram, "
        "и ваш ID заполнится автоматически!\n\n"
        "2. Через специального бота:\n"
        "   Откройте в Telegram бота @userinfobot или @getmyid_bot и нажмите /start.\n"
        "   Бот пришлёт ваш Id (например: 123456789). Скопируйте это число сюда."
    ),
    "gui.help_token_title": "Как получить токен Telegram-бота",
    "gui.help_token_action": "🚀 Открыть @BotFather",
    "gui.help_token_body": (
        "Как получить Telegram Bot Token (за 1 минуту):\n\n"
        "1. Откройте в Telegram официального бота @BotFather\n"
        "   (нажмите кнопку 'Открыть @BotFather' ниже).\n\n"
        "2. Отправьте ему команду /newbot.\n\n"
        "3. Придумайте понятное имя для вашего бота (например: Мой Помощник).\n\n"
        "4. Придумайте системный логин бота, обязательно оканчивающийся на bot\n"
        "   (например: my_jarvis_helper_bot).\n\n"
        "5. BotFather выдаст сообщение с длинным ключом API вида:\n"
        "   7123456789:AAHAbc123xyz...\n\n"
        "6. Скопируйте этот токен и вставьте в поле 'Telegram Bot Token'."
    ),
    "gui.help_conv_title": "Что такое Сессия ИИ (Conversation ID)",
    "gui.help_conv_action": "⚡ Найти последний чат",
    "gui.help_conv_body": (
        "Что такое Active Conversation ID (Сессия ИИ)?\n\n"
        "Это конкретный рабочий диалог/чат в среде Google Antigravity (Jarvis IDE),\n"
        "к которому подключается Telegram-бот. Когда вы отправляете команду боту,\n"
        "он передаёт её именно в этот диалог с ИИ-агентом.\n\n"
        "Вам НЕ НУЖНО искать или вводить длинный номер вручную:\n\n"
        "• Кнопка '⚡ Последний чат' — за 1 клик автоматически найдёт и подключит\n"
        "  ваш самый свежий активный диалог с ИИ.\n\n"
        "• Кнопка '🔄 Список чатов' — загрузит названия всех ваших открытых проектов\n"
        "  в выпадающий список, и вы сможете просто выбрать нужный чат по названию мышкой."
    ),
    "gui.help_gw_title": "Справка по Шлюзу REST и Bearer Token",
    "gui.help_gw_body": (
        "Что такое Шлюз REST / MCP и Ключ авторизации (Bearer Token)?\n\n"
        "1. Шлюз REST / MCP — это внутренний сервер, который работает\n"
        "   ТОЛЬКО внутри вашего компьютера (127.0.0.1).\n"
        "   Он позволяет скриптам и внешним агентам мгновенно передавать команды\n"
        "   в Telegram без задержек.\n\n"
        "2. Ключ авторизации (Bearer Token) — это автоматический пароль безопасности.\n"
        "   Слово 'Bearer' переводится как 'предъявитель'. Если внешний скрипт хочет\n"
        "   отправить сообщение через шлюз, он должен предъявить этот токен.\n\n"
        "ВАЖНО ДЛЯ ПОЛЬЗОВАТЕЛЯ:\n"
        "Обычному пользователю здесь НИЧЕГО менять или настраивать не нужно!\n"
        "Шлюз запускается и работает полностью автоматически."
    ),
    "gui.quick_pair_title": "Привязка в 1 клик",
    "gui.quick_pair_body": (
        "Команда быстрой привязки сгенерирована и скопирована в буфер обмена!\n\n"
        "Отправьте её вашему боту в Telegram:\n{cmd}\n\n"
        "После отправки ваш Allowed User ID будет привязан автоматически.\n"
        "(Токен одноразовый, действует 120 секунд)"
    ),
    "gui.conv_pick_title": "Выбор чата",
    "gui.conv_pick_found": "Выбран наиболее актуальный диалог:\n\n{latest}\n\nПоле обновлено.",
    "gui.conv_pick_empty": "Активные сессии в brain не найдены. Убедитесь, что ядро запущено.",
    "gui.err_title": "Ошибка",
    "gui.err_uid_int": "Allowed User ID должен быть целым числом.",
    "gui.err_token_validation": "Ошибка валидации токенов:\n{errors}",
    "gui.save_ok_title": "Настройки сохранены",
    "gui.save_ok_msg": "Параметры успешно сохранены. Мост перезапускается.",
    "gui.warn_no_bridge": "Мост Telegram не активен!",
    "gui.warn_no_uid": "Не указан Allowed User ID в настройках!",
    "gui.ctx_copy": "Копировать (Copy)",
    "gui.ctx_paste": "Вставить (Paste)",
    "gui.ctx_cut": "Вырезать (Cut)",
    "gui.ctx_select_all": "Выделить всё (Select All)",

    # --- Telegram Slash Commands (/setMyCommands) ---
    "cmd.remote": "🎛 Универсальный пульт (Кино ⟷ Музыка)",
    "cmd.music": "🎵 Музыкальный пульт (Яндекс / YouTube / Spotify)",
    "cmd.movies": "📁 Проводник медиатеки (Фильмы и Сериалы)",
    "cmd.media": "📂 Открыть медиатеку",
    "cmd.watch": "👁️ Мониторинг личных чатов",
    "cmd.chat": "🔀 Выбрать диалог / сменить проект",
    "cmd.status": "📊 Диагностика и статус моста",
    "cmd.update": "🔄 Проверить обновления программы",
    "cmd.lang": "🌐 Выбрать язык интерфейса (RU/EN/DE/UK/ZH/ES)",
    "cmd.start": "🚀 Главное меню и приветствие",

    # --- Telegram UI: Keyboards, Commands, Prompts & Alerts ---
    "tg.kb_dialog": "💬 Диалог: {title} ▾",
    "tg.kb_status": "📊 Статус",
    "tg.kb_remote": "🎬 Пульт PotPlayer",
    "tg.kb_media": "📁 Медиатека",
    "tg.kb_lang": "🌐 Язык",
    "tg.lang_menu_title": "🌐 **Выбор языка интерфейса (Telegram и Windows):**\nТекущий язык: **{current}**\n\nНажмите на нужный язык ниже:",
    "tg.lang_changed_toast": "Язык изменён: {lang_name}",
    "tg.lang_changed_msg": "✅ Язык переключён на **{lang_name}**.\nМеню команд, клавиатура в Telegram и интерфейс программы обновлены.",
    "tg.btn_lang": "🌐 Язык ({code})",

    "tg.welcome": (
        "🤖 **Telegram Most for Windows v{version}** ({bridge_name})\n\n"
        "• Пользователь: `{user_id}` (авторизован)\n"
        "• Статус моста: `{status}`\n"
        "• Сессия UUID: `{session_id}`\n"
        "• Язык интерфейса: `{lang_name}`"
    ),
    "tg.session_autodiscover": "Автопоиск",
    "tg.session_unset": "Не задан",
    "tg.status_text": (
        "📊 Диагностика Telegram Most v{version}\n"
        "• Агент: {agent}\n"
        "• Чат: {chat_title}\n"
        "{model_line}"
        "──────────\n"
        "• Статус соединения: {status}\n"
        "• Сессия UUID: {session_id}\n"
        "• REST/MCP Шлюз: 127.0.0.1:{port} (Активен)\n"
        "• Голосовые ответы: {voice_state}\n"
        "• Язык интерфейса: {lang_name}\n"
        "• Очередь Outbox: {outbox_dir}\n"
    ),
    "tg.voice_on": "Включены",
    "tg.voice_off": "Выключены",
    "tg.btn_check_updates": "🔄 Проверить обновления",
    "tg.unauthorized_action": "Действие запрещено: неавторизованный чат",

    "tg.pair_success": "✅ Успешная привязка!\nВаш Telegram ID (`{user_id}`) привязан к мосту **{bridge_name}**.\nТеперь вы можете управлять ИИ напрямую отсюда.",
    "tg.pair_already": "ℹ️ Ваш Telegram ID (`{user_id}`) уже авторизован.",
    "tg.pair_invalid": "❌ Неверный или просроченный токен привязки (действует 120 сек). Сгенерируйте новый в настройках на ПК.",
    "tg.status_connecting": "Запуск сервисов...",
    "tg.status_stopped": "Сервис остановлен.",
    "tg.status_wait_pair": "Ожидание команды /start pair_<token> для привязки...",

    # --- Watch Menu & Flow ---
    "tg.watch_menu_title": "Меню мониторинга:",
    "tg.watch_choose_delete": "Выберите чат для удаления:",
    "tg.watch_prompt_input": "➕ Отправьте `@username` или `Название группы, слово1, слово2`:",
    "tg.watch_prompt_full": (
        "➕ **Добавление чата в отслеживание**\n\n"
        "Отправьте в ответ сообщением:\n"
        "• `@username` (для личного контакта или канала)\n"
        "• Либо `Название группы, слово1, слово2` (с ключевыми словами для фильтрации)\n\n"
        "*Примеры:*\n"
        "• `@durov`\n"
        "• `Логистика, погрузка, договор, склад`\n\n"
        "Для отмены нажмите кнопку ниже:"
    ),
    "tg.watch_await_input_toast": "Ожидаю ввод данных...",
    "tg.watch_btn_cancel": "◀️ Отмена",
    "tg.watch_btn_back": "◀️ Назад в меню",
    "tg.watch_btn_add": "➕ Добавить чат",
    "tg.watch_btn_del": "➖ Удалить чат",
    "tg.watch_btn_refresh": "🔄 Обновить",
    "tg.watch_btn_remove_item": "❌ Удалить: {name}",
    "tg.watch_kw_hint": " (grep: {count} сл.)",
    "tg.watch_kw_line": "\nФильтр слов: `{keywords}`",
    "tg.watch_added_linked": "✅ Чат **{name}** добавлен и связан с контактом:\n**{full_name}**{user_hint} (ID: `{chat_id}`){kw_text}",
    "tg.watch_multi_match": "🔍 Найдено несколько контактов по запросу «{name}». Выберите нужный:",
    "tg.watch_added_pending": "✅ Чат **{name}** добавлен в отслеживание!{kw_text}\nℹ️ *В верхних диалогах не найден — мост автоматически свяжет ID при первом сообщении.*",
    "tg.watch_removed": "🗑️ Чат **{name}** удален из отслеживания.",
    "tg.watch_not_found": "❌ Чат '{name}' не найден.",
    "tg.watch_toggled_ok": "Статус изменен",
    "tg.watch_toggled_err": "Ошибка",
    "tg.watch_del_toast": "Выберите чат для удаления",
    "tg.watch_back_toast": "Главное меню",
    "tg.watch_rm_toast": "Чат удален",
    "tg.watch_ref_toast": "Обновлено",
    "tg.watch_picked_toast": "Контакт выбран!",
    "tg.watch_picked_msg": "✅ Чат **{name}** успешно привязан к:\n**{full_name}**{user_hint} (ID: `{chat_id}`)",
    "tg.watch_choice_expired": "Выбор устарел или не найден",

    # --- Drafts & Responses (W1/W2) ---
    "tg.draft_bad_btn_format": "Некорректный формат кнопки",
    "tg.draft_bad_idx": "Некорректный индекс варианта",
    "tg.draft_not_found": "Черновик не найден или уже отправлен",
    "tg.draft_in_flight": "⏳ Уже отправляется, подождите...",
    "tg.draft_opt_not_found": "Вариант не найден",
    "tg.draft_watcher_inactive": "Ошибка: Watcher не активен",
    "tg.draft_self_target_toast": "🛑 Заблокировано: неверный получатель",
    "tg.draft_self_target_msg": "🛑 **Отправка заблокирована (Anti-Self-Target):** получатель не определён или совпадает с владельцем аккаунта. Черновик сохранён.",
    "tg.draft_react_sending": "⏳ Устанавливаю реакцию {emoji}...",
    "tg.draft_opt_sending": "⏳ Отправляю вариант {num}...",
    "tg.draft_msg_sending": "⏳ Отправляю сообщение...",
    "tg.draft_react_done": "✅ Реакция {emoji} установлена на сообщение {target}.",
    "tg.draft_opt_done": "✅ Вариант {num} отправлен {target}:\n> {text}",
    "tg.draft_msg_done": "✅ Сообщение отправлено {target}!",
    "tg.draft_opt_fail": (
        "⚠️ **Не удалось отправить вариант {num} ({target})**\n"
        "Причина: `{reason}`\n"
        "Черновик сохранён — нажмите кнопку ещё раз для повторной отправки."
    ),
    "tg.draft_msg_fail": (
        "⚠️ **Не удалось отправить сообщение ({target})**\n"
        "Причина: `{reason}`\n"
        "Черновик сохранён — нажмите кнопку ещё раз для повторной отправки."
    ),
    "tg.draft_unknown_err": "неизвестная ошибка MTProto",
    "tg.draft_timeout_err": "TIMEOUT: превышено время ожидания ответа от MTProto (12 сек)",
    "tg.draft_cancelled_toast": "Отменено",
    "tg.draft_cancelled_msg": "❌ Отправка отменена",
    "tg.draft_already_replied": "✅ Вы уже ответили сами — черновик снят.",
    "tg.draft_options_header": "📝 **Варианты ответа для {target}**:",
    "tg.draft_option_block": "\n{badge} **Вариант {num}:**\n> {text}",
    "tg.draft_option_btn": "{badge} Вариант {num}: {preview}",
    "tg.draft_btn_send": "✅ Отправить",
    "tg.draft_btn_cancel": "❌ Отменить",
    "tg.draft_single_header": "📝 **Подготовлен ответ для {target}**:\n> {text}",
    "tg.draft_default_target": "собеседника",

    # --- Chat Selection Menu ---
    "tg.chat_choose": "Выберите активный чат:",
    "tg.chat_pin_current": "📌 Закрепить текущий: {title}",
    "tg.chat_btn_pin": "➕ Закрепить",
    "tg.chat_btn_unpin": "➖ Открепить",
    "tg.chat_btn_refresh": "🔄 Обновить",
    "tg.chat_btn_all": "📚 Все диалоги Antigravity (из базы)",
    "tg.chat_btn_unpin_item": "❌ Открепить: {name}",
    "tg.chat_btn_back": "◀️ Назад",
    "tg.chat_btn_prev": "⬅️ Назад",
    "tg.chat_btn_next": "Вперед ➡️",
    "tg.chat_page": "Стр {cur}/{total}",
    "tg.chat_refreshed": "Список обновлен",
    "tg.chat_unpinned": "Профиль откреплен",
    "tg.chat_pinned": "Профиль закреплен",
    "tg.chat_switched_msg": "✅ Активный чат переключен на сессию:\n`{title}`",
    "tg.chat_switched_toast": "Чат переключен",

    # --- HITL & Incoming Media ---
    "tg.hitl_default_prompt": "Требуется подтверждение действия",
    "tg.hitl_action": "⚙️ **Действие:** `{action}`\n\n",
    "tg.hitl_request": "🛡️ **Запрос подтверждения действия (Human-in-the-Loop)**\n\n{action_header}📝 **Описание:**\n{prompt}\n\n⏳ _Ожидание решения пользователя ({timeout}с)..._",
    "tg.hitl_btn_allow": "✅ Разрешить",
    "tg.hitl_btn_deny": "❌ Отклонить",
    "tg.hitl_verdict_allow": "✅ **Разрешено пользователем**",
    "tg.hitl_verdict_deny": "❌ **Отклонено пользователем**",
    "tg.hitl_resolved": "🛡️ **Запрос подтверждения действия**\n\n{action_header}📝 **Описание:**\n{prompt}\n\n📌 **Вердикт:** {verdict}",
    "tg.hitl_timeout": "🛡️ **Запрос подтверждения действия**\n\n{action_header}📝 **Описание:**\n{prompt}\n\n⏳ **Статус:** ⚠️ _Истекло время ожидания подтверждения ({timeout}с). Действие отклонено._",
    "tg.hitl_toast_allow": "Действие разрешено ✅",
    "tg.hitl_toast_deny": "Действие отклонено ❌",
    "tg.hitl_expired": "Запрос более не активен",
    "tg.voice_dl_err": "⚠️ Ошибка загрузки голосового сообщения.",
    "tg.voice_recognized": "🎙️ *Распознано:* {text}",
    "tg.voice_stt_fail": "⚠️ Не удалось распознать голосовую заметку.",
    "tg.photo_too_big": "⚠️ Фотография превышает лимит 20 МБ и не была загружена.",
    "tg.photo_dl_err": "⚠️ Ошибка при скачивании фотографии из Telegram.",
    "tg.video_too_big": "⚠️ Видеозапись превышает лимит 20 МБ и не была загружена.",
    "tg.video_dl_err": "⚠️ Ошибка при скачивании видео из Telegram.",
    "tg.doc_too_big": "⚠️ Документ превышает лимит 20 МБ и не был загружен.",
    "tg.doc_dl_err": "⚠️ Ошибка при скачивании документа из Telegram.",
    "tg.watched_no_caption": "[Скриншот / изображение без подписи]",
    "tg.watched_notify_group": "🔔 **Входящее сообщение в '{chat}' от {sender}**{handle}:\n> {text}",
    "tg.watched_notify_private": "🔔 **Входящее сообщение от {sender}**{handle}:\n> {text}",
    "tg.watched_media_multi": "📸 Медиа из '{source}'",
    "tg.watched_media_single": "📸 Скриншот из '{source}'",
    "tg.media_dir_connected": "✅ **Папка подключена к Медиатеке:**\n`{path}`\n\n{listing}",
    "tg.conv_unset_warn": "⚠️ Внимание: Conversation ID не настроен в приложении. Откройте Настройки для выбора активной сессии.",

    # --- PotPlayer & System Media Remotes ---
    "remote.pot_btn_rw30": "⏪ -30с",
    "remote.pot_btn_play_pause": "⏯️ Плей/Пауза",
    "remote.pot_btn_ff30": "⏩ +30с",
    "remote.pot_btn_voldn": "🔉 Тише",
    "remote.pot_btn_volup": "🔊 Громче",
    "remote.pot_btn_mute": "🔇 Mute",
    "remote.pot_btn_prev": "⏮️ Пред.",
    "remote.pot_btn_fullscreen": "📺 Полный экран",
    "remote.pot_btn_next": "⏭️ След.",
    "remote.pot_btn_launch": "🚀 Запустить плеер",
    "remote.pot_btn_close_player": "🛑 Закрыть плеер",
    "remote.btn_refresh_status": "🔄 Обновить статус",
    "remote.btn_hide": "✖️ Скрыть пульт",
    "remote.btn_to_music": "🎵 Музыка (Яндекс / YouTube / Spotify)",
    "remote.btn_to_cinema": "🎬 Переключить на Кино (PotPlayer)",
    "remote.sys_btn_prev": "⏮️ Пред. трек",
    "remote.sys_btn_play_pause": "⏯️ Плей / Пауза",
    "remote.sys_btn_next": "⏭️ След. трек",
    "remote.pot_header": "🎬 **Сенсорный пульт PotPlayer**",
    "remote.pot_status_line": "{icon} **Статус:** {label}",
    "remote.pot_now_playing": "▶️ **Сейчас играет:**\n`{title}`",
    "remote.pot_controls_hint": "⚡ _Управляйте воспроизведением кнопками ниже:_",
    "remote.pot_closed_status": "⚪ **Статус:** _PotPlayer закрыт_",
    "remote.pot_closed_hint": "Нажмите кнопку ниже для запуска плеера.",
    "remote.state_playing": "Воспроизведение",
    "remote.state_paused": "На паузе",
    "remote.state_stopped": "Остановлен",
    "remote.pot_title_stopped": "Не запущен",
    "remote.pot_title_idle": "Воспроизведение / Ожидание",
    "remote.sys_header_active": "🎵 **Музыкальный пульт ({source})**",
    "remote.sys_source_line": "{icon} **Источник:** {source}",
    "remote.sys_now_playing": "▶️ **Сейчас играет:**\n`{track} ({source})`",
    "remote.sys_hint_active": "⚡ _Глобальное управление мультимедиа Windows:_",
    "remote.sys_header_idle": "🎵 **Музыкальный пульт (Яндекс / Spotify / YouTube)**",
    "remote.sys_status_idle": "⚪ **Статус:** _Активный аудиоплеер не обнаружен_",
    "remote.sys_hint_idle": "Кнопки ниже управляют глобальными медиа-клавишами и системной громкостью Windows.",
    "remote.sys_source_fallback": "Системное аудио Windows",
    "remote.sys_switched": "🎛️ Активный плеер: {source}",
    "remote.sys_btn_fullscreen": "⛶ На весь экран",
    "remote.sys_btn_exit_fullscreen": "↙️ Свернуть",
    "remote.sys_cmd_fullscreen": "⛶ Полный экран (F)",
    "remote.sys_cmd_exit_fullscreen": "↙️ Выход из полного экрана (Esc)",
    "remote.sys_err_no_browser": "⚠️ Окно браузера с YouTube не найдено",
    "remote.sys_track_idle": "Фоновый плеер не обнаружен (кнопки управляют системным звуком)",
    "remote.toast_mode_music": "🎵 Режим: Музыка (Яндекс / YouTube / Spotify)",
    "remote.toast_mode_cinema": "🎬 Режим: Кино (PotPlayer)",
    "remote.toast_hidden": "Пульт скрыт",
    "remote.toast_refreshed": "Статус обновлен",
    "remote.cmd_play_pause": "⏯️ Плей / Пауза",
    "remote.cmd_stop": "⏹️ Стоп",
    "remote.cmd_prev": "⏮️ Пред. серия",
    "remote.cmd_next": "⏭️ След. серия",
    "remote.cmd_rw5": "⏪ Перемотка -5с",
    "remote.cmd_ff5": "⏩ Перемотка +5с",
    "remote.cmd_rw30": "⏪ Перемотка -30с",
    "remote.cmd_ff30": "⏩ Перемотка +30с",
    "remote.cmd_volup": "🔊 Громче",
    "remote.cmd_voldn": "🔉 Тише",
    "remote.cmd_mute": "🔇 Звук вкл/выкл",
    "remote.cmd_audio": "🗣 Смена озвучки",
    "remote.cmd_subs": "💬 Субтитры вкл/выкл",
    "remote.cmd_fullscreen": "⛶ Полный экран",
    "remote.sys_cmd_next": "⏭️ След. трек",
    "remote.sys_cmd_prev": "⏮️ Пред. трек",
    "remote.err_not_running": "⚠️ PotPlayer не запущен",
    "remote.err_win_only": "⚠️ Поддерживается только на Windows",
    "remote.msg_closing": "🛑 PotPlayer закрывается...",
    "remote.err_close_fail": "⚠️ Не удалось закрыть PotPlayer",
    "remote.err_unknown_cmd": "Неизвестная команда: {action}",
    "remote.err_send_cmd": "⚠️ Ошибка отправки команды",
    "remote.err_file_not_found": "⚠️ Файл не найден: {name}",
    "remote.err_bad_ext": "⚠️ Неподдерживаемое расширение файла: {ext}",
    "remote.err_exe_not_found": "⚠️ PotPlayer.exe не найден",
    "remote.msg_started_file": "▶️ Запущен: {name}",
    "remote.msg_launching": "🚀 PotPlayer запускается...",
    "remote.err_launch": "Ошибка запуска: {error}",
    "remote.err_key": "⚠️ Ошибка отправки клавиши: {error}",

    # --- Media Library ---
    "medialib.disabled": "📁 **Медиатека отключена**\n\nВключите проводник медиатеки в настройках приложения.",
    "medialib.btn_close": "✖️ Закрыть",
    "medialib.btn_close_lib": "✖️ Закрыть медиатеку",
    "medialib.btn_add": "➕ Добавить медиатеку",
    "medialib.btn_del": "🗑️ Удалить медиатеку",
    "medialib.btn_back": "↩️ Назад в медиатеку",
    "medialib.btn_root": "📁 В корень медиатеки",
    "medialib.btn_up": "📁 На уровень вверх",
    "medialib.btn_to_roots": "📁 К списку каталогов",
    "medialib.btn_prev": "⬅️ Пред.",
    "medialib.btn_next": "След. ➡️",
    "medialib.no_roots": "📁 **Медиатека**\n\n⚠️ **Не найдено доступных папок с фильмами.**\nПроверенные пути:\n{paths}",
    "medialib.empty_paths": "• _(пусто)_",
    "medialib.folder_missing": "📁 **Медиатека**\n\n⚠️ Папка не найдена или недоступна.",
    "medialib.multi_header": "📁 **Медиатека** (Стр. {cur}/{total})\nВыберите диск или каталог:",
    "medialib.root_header": "📁 **Медиатека** (Стр. {cur}/{total})\nКаталог: `{path}`",
    "medialib.sub_header": "📂 **{crumb}** (Стр. {cur}/{total})",
    "medialib.empty_dir": "\n\n_(В этой папке нет видеофайлов или подпапок)_",
    "medialib.add_title": "➕ **Добавление папки в Медиатеку**\nНажмите на найденный каталог ниже или просто отправьте полный путь сообщением в чат (например: `D:\\Movies` или `C:\\Media`).{found}",
    "medialib.add_found": "\n\n💡 **Найденные каталоги на дисках:**\n{dirs}",
    "medialib.add_none": "\n\n_(Дополнительные папки с фильмами на дисках не найдены)_",
    "medialib.items_count": " ({count} эл.)",
    "medialib.del_title": "🗑️ **Удаление каталога из Медиатеки**\n\nНажмите на папку, которую хотите отключить:\n{dirs}",
    "medialib.toast_closed": "Медиатека закрыта",
    "medialib.toast_added": "✅ Добавлено: {name}",
    "medialib.toast_dir_missing": "Каталог не найден",
    "medialib.toast_removed": "🗑️ Папка отключена",
    "medialib.toast_remove_err": "Ошибка при отключении",
    "medialib.toast_page": "Стр. {page}",
    "medialib.toast_file_missing": "⚠️ Файл не найден или недоступен",
    "medialib.toast_launch_err": "⚠️ Ошибка запуска файла",

    # --- Auto-Updater ---
    "updater.default_notes": "- Улучшения стабильности и безопасности",
    "updater.tg_notify": "🚀 **Доступно обновление Telegram Most v{version}!**\n*Что нового:*\n{notes}\n\n🔒 Контрольная сумма SHA-256 проверена по релизу.",
    "updater.btn_apply": "⬇️ Скачать и обновить",
    "updater.btn_later": "❌ Напомнить позже",
    "updater.checking_toast": "Проверяю обновления на GitHub...",
    "updater.up_to_date_msg": "✅ У вас установлена актуальная версия (**v{version}**).",
    "tray.upd_confirm_title": "Доступно обновление Telegram Most",
    "tray.upd_confirm_body": "Доступна новая версия Telegram Most v{version}.\n\nСкачать и установить сейчас?",
    "updater.post_update_ok": "✅ Обновление Telegram Most до v{version} успешно завершено! Мост снова в сети.",
    "updater.post_update_rollback": "⚠️ Обновление до v{target} не применилось — система вернулась на v{current}.",
    "updater.not_init": "⚠️ Служба обновления не инициализирована.",
    "updater.later_toast": "Напоминание о версии v{version} отложено.",
    "updater.later_msg": "⏸ Обновление до **v{version}** отложено. Вы всегда можете запустить его через меню «Статус».",
    "updater.downloading_toast": "Начинаю загрузку v{version}...",
    "updater.downloading_msg": "⏳ **Скачивание Telegram Most v{version}...**\nПроверяется контрольная сумма SHA-256.",
    "updater.inactive": "⚠️ Служба обновления не активна.",
    "updater.no_metadata": "⚠️ Не удалось получить метаданные релиза.",
    "updater.ready_applying": "✅ Архив **v{version}** скачан и проверен по SHA-256.\n🔄 Выполняется плавная остановка моста и установка обновления (5–10 сек)...",
    "updater.error_msg": "❌ **Ошибка обновления:** {error}",

    # --- UserbotWatcher Errors ---
    "watcher.err_offline": "Юзербот не подключён к MTProto.",
    "watcher.err_inactive": "Юзербот не активен.",
    "watcher.err_rate_limit": "Превышен лимит частоты отправки (TokenBucket cooldown).",
    "watcher.err_invalid_recipient": "Не удалось определить получателя '{target}'.",
    "watcher.err_self_reaction": "Заблокирована попытка поставить реакцию самому себе (Anti-Self-Target).",
    "watcher.err_self_message": "Заблокирована отправка самому себе в «Избранное» (Anti-Self-Target).",
    "watcher.err_flood_wait": "Ограничение Telegram FloodWait ({seconds} сек).",

    # --- Hermes Agent Backend (v1.5.1+) ---
    "gui.bridge_backend": "Агент (Backend):",
    "gui.hermes_profile": "Профиль Hermes:",
    "cmd.profile": "👤 Профиль Hermes",
    "cmd.model": "🧠 Модель Hermes",
    "cmd.kb": "⌨️ Показать/скрыть кнопки",
    "tg.hermes_new_chat": "Новый чат",
    "tg.hermes_new_chat_btn": "➕ Новый чат Hermes",
    "tg.hermes_new_chat_msg": "✨ Режим нового чата Hermes активирован. Следующее сообщение начнёт новую сессию.",
    "tg.hermes_err": "⚠️ Ошибка Hermes: {error}",
    "tg.hermes_profile_btn": "👤 Профиль: {profile}",
    "tg.hermes_model_btn": "🧠 Модель",
    "tg.hermes_profile_menu": "👤 **Выбор профиля Hermes**\nТекущий профиль: `{profile}`\n\nВыберите профиль:",
    "tg.hermes_profile_switched": "✅ Профиль Hermes переключён на `{profile}`.\nВыберите чат этого профиля ниже:",
    "tg.hermes_model_loading": "⏳ Загружаю каталог моделей Hermes (`{profile}`)...",
    "tg.hermes_model_providers_title": "🧠 **Настройка модели Hermes ({profile})**\nТекущая модель: `{model}`\nПровайдер: `{provider}`\n\nВыберите провайдера:",
    "tg.hermes_model_list_title": "🧠 **Модели провайдера {provider}** ({profile})\nТекущая: `{model}`\n\nВыберите модель:",
    "tg.hermes_model_switched": "✅ Модель профиля `{profile}` изменена:\n• Провайдер: `{provider}`\n• Модель: `{model}`\n*(Синхронизировано с config.yaml Гермеса)*",
    "tg.hermes_only_cmd": "ℹ️ Эта команда доступна только для мостов с бэкендом Hermes.",
    "tg.watch_antigravity_only": "ℹ️ Мониторинг личных чатов (/watch) работает только в теме Antigravity.",
    "tg.btn_close": "✖️ Закрыть",
    "tg.panel_closed": "✖️ Меню закрыто.",
    "tg.kb_hide": "🔽 Скрыть",
    "tg.kb_hidden_msg": "🔽 Нижняя панель скрыта. Все команды доступны в кнопке «Меню» или верните панель командой /kb.",
    "tg.kb_shown_msg": "⌨️ Нижняя панель кнопок показана.",
    "tg.btn_toggle_kb_show": "⌨️ Показать панель",
    "tg.btn_toggle_kb_hide": "🔽 Скрыть панель",
    "tg.status_hermes_block": "• Профиль Hermes: `{profile}`\n• Модель: `{model}` (`{provider}`)\n",
    "tg.status_agent_hermes": "🤖 Hermes (профиль: {profile})",
    "tg.status_agent_antigravity": "⚡ Antigravity",
    "tg.status_model_line": "• Модель: {model} ({provider})\n",
    "tg.chat_choose_scoped": "{agent} — выберите активный чат:",
    "cmd.topics": "🧵 Темы агентов (Единый чат)",
    "tg.btn_topics": "🧵 Темы агентов",
    "tg.topics_menu_title": "🧵 **Темы Telegram (Единый бот для всех агентов)**\n{route_info}\n\nКаждая тема хранит свою независимую ленту истории для выбранного агента и профиля.",
    "tg.topics_auto_btn": "✨ Автосоздать темы (Antigravity + Hermes)",
    "tg.topics_bind_ag_btn": "⚡ Привязать эту тему к Antigravity",
    "tg.topics_bind_hermes_btn": "🤖 Привязать к Hermes ({profile})",
    "tg.topics_created_ok": "✅ **Темы созданы в чате с ботом:**\n{list}\n\nОткройте нужную тему в списке и пишите прямо туда — ответы агентов больше не пересекаются.",
    "tg.topics_need_botfather": "⚠️ **Telegram отклонил создание тем:** `{error}`\n\nЧтобы включить отдельные ленты в этом боте:\n1. Откройте **@BotFather** и нажмите синюю кнопку **Open / Открыть** внизу слева (мини-приложение BotFather).\n2. Выберите этого бота → **Bot Settings** → включите **Threaded Mode**.\n3. Нажмите кнопку автосоздания тем ещё раз.",
    "tg.topics_bound_ok": "✅ Эта тема привязана к: `{target}`.",
    "tg.topics_not_in_topic": "ℹ️ Сначала зайдите внутрь нужной темы (или нажмите автосоздание тем).",
    "tg.hermes_working_progress": "⏳ Гермес (`{profile}`) ещё выполняет задачу (шагов: {steps}, ~{mins} мин)…",
    "tg.hermes_waiting_extended": "⏳ Гермес (`{profile}`) жив и ещё готовит ответ (~{mins} мин) — продлеваю ожидание (+{ext_mins} мин)…",
    "tg.hermes_request_accepted": "⏳ Запрос передан Гермесу (`{profile}`), ожидаю ответ…",
}
