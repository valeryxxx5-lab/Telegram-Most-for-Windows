# Архитектурный план и руководство по интеграции подсистемы Auto-Updater (v1.3.0)

## 1. Архитектурное ревью и принципы отказоустойчивости

В ОС Windows ядро блокирует перезапись исполняемого файла (`TelegramMost.exe`) и динамических библиотек (`.dll`, `.pyd`), пока процесс находится в памяти. Подсистема автообновления **Telegram Most for Windows v1.3.0** решает эту задачу через двухфазную архитектуру с выносом файловых операций во внешний процесс (`tools/apply_update.vbs`) и строгим соблюдением принципа **Fail-Closed**:

| Уровень защиты | Техническая реализация | Защищаемый сценарий | 
| ----- | ----- | ----- | 
| **1. Семантическое сравнение версий (`parse_semver`)** | Регулярный разбор `major.minor.patch` и pre-release суффиксов (`-rc1`, `-beta.2`) с приоритетом финального релиза (`1.3.0-rc1 < 1.3.0`) | Исключает ложные срабатывания при совпадении версий (`v1.2.6 == 1.2.6`) или откате на старый тег | 
| **2. Экономия лимитов GitHub API (`ETag` / `If-None-Match`)** | Фоновая проверка раз в 24 часа передаёт заголовок `If-None-Match`; ответ `304 Not Modified` не расходует квоту `60 req/hour` | Защита от блокировки IP при частых перезапусках или работе нескольких копий | 
| **3. Предварительная проверка прав записи (`verify_install_dir_writable`)** | До скачивания архива создаётся и удаляется пробный файл `.update_write_probe_<pid>.tmp` в папке программы | Блокирует запуск апдейтера, если папка защищена от записи (например, `C:\Program Files\` без прав Администратора) | 
| **4. Защита от обрыва связи и битых архивов (`.part` + `SHA-256`)** | Потоковая загрузка в `%TEMP%\TelegramMost_Update\<name>.zip.part`, сверка `Content-Length` и `hmac.compare_digest` по `SHA256_CHECKSUMS.txt` | При обрыве сети или несовпадении хэша `.part`-файл мгновенно удаляется, исключая распаковку повреждённого архива | 
| **5. Полная изоляция пользовательских данных (`%APPDATA%\TelegramMost`)** | Скрипт `apply_update.vbs` обновляет только код и бинарники в папке установки, пропуская `.env`, `settings.json`, `*.session`, `*.db`, `logs\`, `outbox\` | 100% сохранность MTProto-сессий, DPAPI-токенов, базы данных и истории при любом исходе обновления | 
| **6. Транзакционный откат (`Rollback` из `backup_vX.Y.Z`)** | Перед заменой файлов текущая версия копируется в `backup_v<CurrentVersion>`; при любой ошибке копирования/распаковки выполняется автоматический возврат | При переполнении диска или блокировке файла антивирусом старая рабочая версия восстанавливается и перезапускается | 

## 2. Точки интеграции в существующие модули

### А. Настройки по умолчанию в `src/config_manager.py`

Добавьте секцию `"updater"` в словарь `DEFAULT_CONFIG` (`src/config_manager.py`):

```
    "updater": {
        "auto_check_enabled": True,
        "github_repo": "valeryxxx5-lab/Telegram-Most-for-Windows",
        "check_interval_hours": 24
    },

```

### Б. Интеграция в системный трей (`src/ui/tray_controller.py`)

1. В конструктор `TrayController.__init__` добавьте коллбэк `on_check_updates: Optional[Callable[[], None]] = None` и сохраните `self.on_check_updates = on_check_updates`.

2. В `menu_items` внутри `_tray_runner()` добавьте пункт меню:

```
    pystray.MenuItem("🔄 Проверить обновления", self._action_check_updates),

```

3. В `_queue_worker()` добавьте обработку команды всплывающего уведомления (`Balloon tip`):

```
    elif cmd == 'notify':
        title, message = data
        if self._icon:
            try:
                self._icon.notify(message, title)
            except Exception as e:
                logger.debug(f"Tray notify failed: {e}")

```

4. Добавьте потокобезопасный метод `notify_threadsafe(self, title: str, message: str)`:

```
    def notify_threadsafe(self, title: str, message: str) -> None:
        self._cmd_queue.put(('notify', (title, message)))

    def _action_check_updates(self, icon=None, item=None) -> None:
        if self.on_check_updates:
             threading.Thread(target=self.on_check_updates, daemon=True).start()

```

### В. Интеграция в окно настроек (`src/ui/settings_window.py`)

В блок общих настроек (`SettingsWindow._create_gui`) добавьте чекбокс автопроверки и кнопку ручной проверки со статусной строкой:

```
        # --- Блок Автообновления (v1.3.0) ---
        upd_frame = ttk.LabelFrame(general_tab, text=" 🔄 Обновление программы (GitHub Releases) ", padding=10)
        upd_frame.pack(fill="x", padx=10, pady=6)

        upd_cfg = self.config.get("updater", {})
        self.var_auto_update = tk.BooleanVar(value=bool(upd_cfg.get("auto_check_enabled", True)))
        chk_upd = ttk.Checkbutton(
            upd_frame,
            text="Автоматически проверять обновления (раз в 24 часа)",
            variable=self.var_auto_update,
            command=lambda: self.app.updater.set_auto_check_enabled(self.var_auto_update.get()) if getattr(self, "app", None) and getattr(self.app, "updater", None) else None,
        )
        chk_upd.pack(anchor="w", pady=(0, 6))

        btn_row = ttk.Frame(upd_frame)
        btn_row.pack(fill="x")
        self.lbl_update_status = ttk.Label(btn_row, text="Статус: нажмите «Проверить сейчас»")
        self.lbl_update_status.pack(side="left", padx=(8, 0))

        def _on_manual_check():
            self.lbl_update_status.config(text="⏳ Проверка обновлений на GitHub...")
            def _bg():
                try:
                    info = self.app.updater.check_for_updates_sync(manual=True)
                    txt = f"🚀 Найдена версия v{info.version}!" if info else "✅ У вас установлена последняя версия"
                except Exception as ex:
                    txt = f"⚠️ {ex}"
                self.gui_queue.put(("update_status_label", txt))
            threading.Thread(target=_bg, daemon=True).start()

        ttk.Button(btn_row, text="🔍 Проверить сейчас", command=_on_manual_check).pack(side="left")

```

### Г. Интеграция в Telegram-бот (`src/bridge_core.py`)

1. В клавиатуру меню «Статус» добавьте инлайн-кнопку:

```
[{"text": "🔄 Проверить обновления", "callback_data": "upd_check"}]

```

2. В `handle_callback_query` (`src/bridge_core.py`) добавьте обработку `upd_check`, `upd_apply:<ver>` и `upd_later:<ver>` (строго после проверки `chat_id == self.config_manager.allowed_user_id`):

```
        if data == "upd_check":
            await self.answer_callback_query(callback_id, "Проверяю обновления на GitHub...")
            info = await self.app.updater.check_for_updates_async(manual=True)
            if info:
                text, markup = self.app.updater.format_telegram_notification(info)
                await self.send_message(chat_id, text, reply_markup=markup)
            else:
                await self.send_message(chat_id, f"✅ У вас установлена актуальная версия (**v{self.app.updater.current_version}**).")
            return

        if data.startswith("upd_later:"):
            ver = data.split(":", 1)[1]
            self.app.updater.ignore_version_for_session(ver)
            await self.answer_callback_query(callback_id, f"Напоминание о версии v{ver} отложено.")
            await self.edit_message_text(chat_id, message_id, f"⏸ Обновление до **v{ver}** отложено. Вы всегда можете запустить его через меню «Статус».")
            return

        if data.startswith("upd_apply:"):
            ver = data.split(":", 1)[1]
            await self.answer_callback_query(callback_id, f"Начинаю загрузку v{ver}...")
            await self.edit_message_text(chat_id, message_id, f"⏳ **Скачивание Telegram Most v{ver}...**\nПроверяется контрольная сумма SHA-256.")
            try:
                info = self.app.updater.get_cached_update() or await self.app.updater.check_for_updates_async(manual=True)
                if not info:
                    await self.send_message(chat_id, "⚠️ Не удалось получить метаданные релиза.")
                    return
                zip_path = await self.app.updater.download_and_verify_async(info)
                await self.send_message(
                    chat_id,
                    f"✅ Архив **v{info.version}** скачан и проверен по SHA-256.\n"
                    f"🔄 Выполняется плавная остановка моста и установка обновления (5–10 сек)..."
                )
                self.app.updater.launch_installer_and_shutdown(zip_path)
            except Exception as upd_err:
                await self.send_message(chat_id, f"❌ **Ошибка обновления:** {upd_err}")
            return

```

### Д. Инициализация и плавная остановка в `src/app_main.py`

В `TelegramMostApplication.run()` инициализируйте `AutoUpdateService` и остановите его в `shutdown()`:

```
        from src.services.updater import AutoUpdateService
        self.updater = AutoUpdateService(
            config_manager=self.config_manager,
            on_update_available=self._on_update_available,
            on_trigger_shutdown=self.trigger_shutdown,
        )
        self.updater.start_background_checker()

```

Коллбэк `_on_update_available` одновременно отправляет Balloon-уведомление в системный трей и карточку с кнопками подтверждения (HITL) владельцу в Telegram:

```
    def _on_update_available(self, info):
        if self.tray:
            self.tray.notify_threadsafe(
                "Telegram Most — Обновление",
                f"Доступна новая версия v{info.version}"
            )
        primary_bridge = next(iter(self.bridges.values()), None)
        if primary_bridge and primary_bridge.loop and self.config_manager.allowed_user_id:
            text, markup = self.updater.format_telegram_notification(info)
            asyncio.run_coroutine_threadsafe(
                primary_bridge.send_message(self.config_manager.allowed_user_id, text, reply_markup=markup),
                primary_bridge.loop,
            )

```