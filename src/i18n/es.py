"""Spanish locale (es) for Telegram Most for Windows v1.5.0."""

STRINGS = {
    # --- System Tray ---
    "tray.settings": "⚙️ Panel de ajustes",
    "tray.restart": "🔄 Reiniciar puente de Telegram",
    "tray.outbox": "📁 Carpeta Outbox",
    "tray.logs": "📜 Registro de eventos",
    "tray.check_updates": "🔄 Buscar actualizaciones",
    "tray.language": "🌐 Idioma",
    "tray.exit": "❌ Salir",
    "tray.init_tooltip": "Telegram Most (Inicializando...)",
    "tray.started_title": "Telegram Most iniciado",
    "tray.started_body": "La aplicación se está ejecutando en la bandeja del sistema",
    "tray.no_bridges": "Sin puentes activos",
    "tray.all_active": "Todos los puentes activos",
    "tray.status_error_prefix": "Error: ",
    "tray.connecting": "Conectando...",
    "tray.update_notify_title": "Telegram Most — Actualización",
    "tray.update_notify_body": "Nueva versión v{version} disponible",
    "tray.up_to_date_body": "Ya tienes instalada la última versión (v{version})",

    # --- Settings GUI: Window & Tabs & Bottom Bar ---
    "gui.window_title": "Telegram Most v{version} — Ajustes",
    "gui.save_apply": "💾 Guardar y aplicar",
    "gui.checking": "⏳ Comprobando...",
    "gui.hide_to_tray": "Minimizar a la bandeja",
    "gui.language_label": "🌐 Idioma:",
    "gui.tab_settings": " ⚙️ Ajustes del puente ",
    "gui.tab_gateway": " 🌐 Pasarela REST / MCP ",
    "gui.tab_remote": " 🎛 Control remoto ",
    "gui.tab_medialib": " 📁 Videoteca ",
    "gui.tab_logs": " 📜 Registros ",

    # --- Settings GUI: Bridge Settings Tab ---
    "gui.bridge_header": "Configuración del puente de Telegram",
    "gui.bridge_sub": "Puente de alta velocidad entre Telegram y tu sesión local de Antigravity AI",
    "gui.select_bridge": "Seleccionar puente de Telegram:",
    "gui.btn_add": "➕ Añadir",
    "gui.btn_del": "🗑️ Eliminar",
    "gui.token_label": "Telegram Bot Token:",
    "gui.btn_token_help": "❓ ¿Cómo obtener un token?",
    "gui.show": "Mostrar",
    "gui.btn_test_token": "🔍 Verificar token",
    "gui.token_checking": "⏳ Verificando el token mediante la API de Telegram...",
    "gui.bridge_enabled": "Puente habilitado",
    "gui.bridge_name": "Nombre del puente:",
    "gui.uid_label": "Allowed User ID:",
    "gui.btn_uid_help": "❓ Guía del ID",
    "gui.btn_quick_pair": "🔗 Vincular en 1 clic",
    "gui.conv_label": "Active Conversation ID (Sesión IA):",
    "gui.btn_conv_help": "❓ ¿Qué es la sesión IA?",
    "gui.btn_conv_list": "🔄 Actualizar chats",
    "gui.btn_conv_latest": "⚡ Último chat",
    "gui.conv_hint": "Selecciona un diálogo de la lista o pega el UUID exacto de tu sesión en Antigravity",
    "gui.options_group": " Opciones de la aplicación ",
    "gui.opt_autostart": "Iniciar automáticamente con Windows (Inicio automático)",
    "gui.opt_minimized": "Iniciar minimizado en la bandeja del sistema",
    "gui.opt_voice": "Activar síntesis de respuestas de voz (TTS)",
    "gui.opt_remote_hint": "🎛 Control remoto y videoteca: disponibles en Telegram mediante botones o /remote, /movies",
    "gui.upd_group": " 🔄 Actualizaciones del programa (GitHub Releases) ",
    "gui.upd_auto_check": "Buscar actualizaciones automáticamente (cada 24 horas)",
    "gui.upd_check_now": "🔍 Buscar ahora",
    "gui.upd_status_idle": "Estado: haz clic en «Buscar ahora»",
    "gui.upd_status_checking": "⏳ Buscando actualizaciones en GitHub...",
    "gui.upd_status_found": "🚀 ¡Versión v{version} encontrada!",
    "gui.upd_status_latest": "✅ Tienes la versión más reciente",
    "gui.upd_status_inactive": "⚠️ El servicio de actualización está inactivo",
    "gui.upd_status_error": "⚠️ Error: {error}",
    "gui.upd_install_now": "⬇️ Instalar v{version}",
    "gui.upd_downloading": "⏳ Descargando v{version} ({pct}%)...",
    "gui.upd_applying": "🔄 Instalando v{version} y reiniciando...",

    # --- Settings GUI: Gateway Tab ---
    "gui.gw_header": "Pasarela REST local y proxy MCP",
    "gui.gw_sub": "Alternativa rápida a los archivos Outbox: envío instantáneo, streaming de tokens y long-polling.",
    "gui.gw_note_title": "💡 ¡No necesitas configurar nada manualmente en esta pestaña!",
    "gui.gw_btn_help": "❓ Ayuda detallada",
    "gui.gw_note_body": (
        "La pasarela REST y MCP se ejecuta únicamente en tu equipo local (127.0.0.1).\n"
        "El Bearer Token se genera automáticamente para proteger el puerto local\n"
        "frente a accesos no autorizados. No requiere edición manual."
    ),
    "gui.gw_status_group": " Estado de la pasarela ",
    "gui.gw_server_status": "Estado del servidor:",
    "gui.gw_server_active": "  🟢 ACTIVO (127.0.0.1)",
    "gui.gw_port_info": "Puerto de escucha: {port}  |  Enlace: Solo loopback (protección DNS Rebinding)",
    "gui.gw_token_group": " Clave de autorización de la pasarela (Bearer Token) ",
    "gui.gw_copy_token": "📋 Copiar token",
    "gui.gw_token_copied_title": "Pasarela REST / MCP",
    "gui.gw_token_copied_msg": "¡Bearer Token copiado al portapapeles!",
    "gui.gw_mcp_group": " Model Context Protocol (MCP Server) ",
    "gui.gw_stdio_cmd": "Comando STDIO:",
    "gui.gw_copy_mcp": "📋 Copiar config JSON",
    "gui.gw_mcp_copied_title": "MCP Proxy",
    "gui.gw_mcp_copied_msg": "¡Configuración MCP copiada al portapapeles!\nPégala en el archivo mcp_config.json de tu asistente IA.",
    "gui.gw_endpoints_group": " Endpoints REST disponibles ",
    "gui.gw_ep_outbox": "Envío de mensajes de texto y multimedia",
    "gui.gw_ep_stream": "Streaming de tokens en tiempo real",
    "gui.gw_ep_wait": "Recepción de mensajes entrantes por long-polling",
    "gui.gw_ep_health": "Comprobación de estado y disponibilidad de la pasarela",

    # --- Settings GUI: Remote Tab ---
    "gui.rem_header": "🎛 Control remoto multimedia universal",
    "gui.rem_sub": "Modo dual: reproductor de video Daum PotPlayer y reproductores de música del sistema (Spotify, YouTube, Yandex Music).",
    "gui.rem_pot_group": " 🎬 Daum PotPlayer (Modo Cine) ",
    "gui.rem_status": "Estado:",
    "gui.rem_checking": "  Comprobando...",
    "gui.rem_file": "Archivo:",
    "gui.rem_pot_running": "  🟢 PotPlayer en ejecución",
    "gui.rem_pot_active_empty": "Activo (sin archivo abierto)",
    "gui.rem_pot_stopped": "  ⚪ PotPlayer no está en ejecución",
    "gui.rem_pot_off": " Reproductor cerrado",
    "gui.rem_pot_launch_ok": "🚀 ¡Comando de inicio de PotPlayer enviado!",
    "gui.rem_pot_launch_fail": "Error al iniciar: {error}",
    "gui.rem_launch": "🚀 Abrir reproductor",
    "gui.rem_close_player": "🛑 Cerrar reproductor",
    "gui.rem_rw30": "⏪ -30 seg",
    "gui.rem_play_pause": "⏯️ Play/Pausa",
    "gui.rem_ff30": "⏩ +30 seg",
    "gui.rem_voldn": "🔉 Vol -",
    "gui.rem_mute": "🔇 Silenciar",
    "gui.rem_volup": "🔊 Vol +",
    "gui.rem_prev_ep": "⏮️ Cap. ant.",
    "gui.rem_fullscreen": "📺 Pant. completa",
    "gui.rem_next_ep": "⏭️ Cap. sig.",
    "gui.rem_sys_group": " 🎵 Música del sistema (Spotify / YouTube / Yandex Music) ",
    "gui.rem_bg_player": "En segundo plano:",
    "gui.rem_sys_none": "  ⚪ No se detectaron reproductores (las teclas actúan de forma global)",
    "gui.rem_prev_track": "⏮️ Pista ant.",
    "gui.rem_next_track": "⏭️ Pista sig.",
    "gui.rem_tg_group": " Integración con Telegram ",
    "gui.rem_tg_hint": "Controla desde tu teléfono:",
    "gui.rem_btn_send_cinema": "🎬 Abrir control Cine en Telegram",
    "gui.rem_btn_send_music": "🎵 Abrir control Música en Telegram",
    "gui.rem_btn_refresh": "🔄 Actualizar estado",
    "gui.rem_tg_kb_updated": "📱 ¡Teclado y control actualizados!",
    "gui.rem_tg_sent": "¡El control se ha enviado a tu Telegram!",
    "gui.rem_tg_send_err": "Error al enviar el control: {error}",

    # --- Settings GUI: Media Library Tab ---
    "gui.ml_header": "📁 Videoteca (Películas y Series)",
    "gui.ml_sub": "Carpetas analizadas para archivos de video locales. Permite abrirlos en 1 clic desde Telegram (/movies).",
    "gui.ml_dirs_group": " Carpetas conectadas a la videoteca ",
    "gui.ml_btn_add": "➕ Añadir carpeta...",
    "gui.ml_btn_remove": "🗑️ Quitar carpeta",
    "gui.ml_btn_reset": "🔄 Restablecer valores",
    "gui.ml_choose_dir": "Seleccionar carpeta con películas / series",
    "gui.ml_opts_group": " Opciones de reproducción ",
    "gui.ml_opt_fullscreen": "Abrir el video en pantalla completa al iniciarlo desde Telegram",
    "gui.ml_tg_open_label": "Abrir la videoteca en el teléfono:",
    "gui.ml_btn_open_tg": "📱 Abrir videoteca en Telegram",
    "gui.ml_not_init": "¡El servicio de videoteca no está inicializado en el puente activo!",
    "gui.ml_kb_updated": "📱 ¡Teclado actualizado! El botón «📁 Videoteca» está listo.",
    "gui.ml_sent_tg": "¡Explorador de videoteca enviado a Telegram!",
    "gui.ml_send_err": "Error al enviar la videoteca: {error}",

    # --- Settings GUI: Logs Tab ---
    "gui.logs_clear": "🗑️ Limpiar",
    "gui.logs_export": "💾 Exportar a TXT",
    "gui.logs_folder": "📁 Carpeta de registros",
    "gui.logs_export_title": "Exportación",
    "gui.logs_export_msg": "Registros exportados correctamente a:\n{path}",

    # --- Settings GUI: Dialogs, Bridges & Validation ---
    "gui.bridge_add_title": "Nuevo puente de Telegram",
    "gui.bridge_add_prompt": "Ingresa un nombre para el nuevo bot (p. ej. 'Work Jarvis'):",
    "gui.bridge_del_warn_last": "¡No puedes eliminar el último puente!",
    "gui.bridge_del_confirm_title": "Eliminar",
    "gui.bridge_del_confirm_msg": "¿Eliminar el puente seleccionado?",
    "gui.btn_close": "Cerrar",
    "gui.btn_ok": "Entendido",
    "gui.help_uid_title": "Qué es el Telegram ID y cómo encontrarlo",
    "gui.help_uid_action": "⚡ Vincular en 1 clic",
    "gui.help_uid_body": (
        "¿Qué es Allowed User ID (Telegram ID)?\n\n"
        "Es el identificador numérico único de tu cuenta personal de Telegram "
        "(p. ej. 123456789).\n"
        "Es obligatorio por SEGURIDAD: el bot responderá SOLO a tus órdenes e "
        "ignorará mensajes de cualquier otra persona.\n\n"
        "Cómo configurar tu ID (2 formas sencillas):\n\n"
        "1. La forma más rápida (en 1 clic):\n"
        "   Haz clic en «⚡ Vincular en 1 clic» abajo o junto al campo.\n"
        "   El comando se copiará al portapapeles. ¡Envíalo a tu bot en Telegram "
        "y tu ID quedará vinculado automáticamente!\n\n"
        "2. Mediante un bot auxiliar:\n"
        "   Abre @userinfobot o @getmyid_bot en Telegram y toca /start.\n"
        "   Copia el número que devuelve y pégalo aquí."
    ),
    "gui.help_token_title": "Cómo obtener un Telegram Bot Token",
    "gui.help_token_action": "🚀 Abrir @BotFather",
    "gui.help_token_body": (
        "Cómo conseguir el token del bot de Telegram (en 1 minuto):\n\n"
        "1. Abre el bot oficial @BotFather en Telegram\n"
        "   (haz clic en «Abrir @BotFather» abajo).\n\n"
        "2. Envía el comando /newbot.\n\n"
        "3. Elige un nombre visible para tu bot (p. ej. My Assistant).\n\n"
        "4. Elige un nombre de usuario terminado en 'bot'\n"
        "   (p. ej. my_jarvis_helper_bot).\n\n"
        "5. BotFather te entregará un token similar a:\n"
        "   7123456789:AAHAbc123xyz...\n\n"
        "6. Copia ese token y pégalo en el campo «Telegram Bot Token»."
    ),
    "gui.help_conv_title": "Qué es la sesión IA (Conversation ID)",
    "gui.help_conv_action": "⚡ Buscar último chat",
    "gui.help_conv_body": (
        "¿Qué es Active Conversation ID (Sesión IA)?\n\n"
        "Es el chat o espacio de trabajo concreto en Google Antigravity (Jarvis IDE)\n"
        "vinculado con tu bot de Telegram. Cada comando enviado desde Telegram\n"
        "se dirige directamente a esa conversación de IA.\n\n"
        "NO necesitas copiar largos UUID manualmente:\n\n"
        "• «⚡ Último chat» detecta y vincula automáticamente tu conversación\n"
        "  de IA más reciente en 1 clic.\n\n"
        "• «🔄 Actualizar chats» carga en la lista todos los chats de proyecto\n"
        "  abiertos para que elijas con el mouse."
    ),
    "gui.help_gw_title": "Ayuda sobre Pasarela REST y Bearer Token",
    "gui.help_gw_body": (
        "¿Qué son la Pasarela REST / MCP y el Bearer Token?\n\n"
        "1. La pasarela REST / MCP es un servidor interno que funciona SOLO en local\n"
        "   en tu equipo (127.0.0.1). Permite que scripts y agentes envíen mensajes\n"
        "   a Telegram sin retardo.\n\n"
        "2. El Bearer Token es una clave de seguridad generada automáticamente.\n"
        "   Cualquier script local que consulte la pasarela debe incluir este token.\n\n"
        "IMPORTANTE:\n"
        "Los usuarios normales NO necesitan configurar nada aquí: todo se inicia\n"
        "y rota automáticamente."
    ),
    "gui.quick_pair_title": "Vinculación en 1 clic",
    "gui.quick_pair_body": (
        "¡Comando de vinculación rápida generado y copiado al portapapeles!\n\n"
        "Envíaselo a tu bot en Telegram:\n{cmd}\n\n"
        "En cuanto lo envíes, tu Allowed User ID quedará vinculado automáticamente.\n"
        "(Token de un solo uso, válido durante 120 segundos)"
    ),
    "gui.conv_pick_title": "Seleccionar chat",
    "gui.conv_pick_found": "Se ha seleccionado la conversación más reciente:\n\n{latest}\n\nCampo actualizado.",
    "gui.conv_pick_empty": "No se encontraron sesiones activas. Asegúrate de que el núcleo IA esté en ejecución.",
    "gui.err_title": "Error",
    "gui.err_uid_int": "Allowed User ID debe ser un número entero.",
    "gui.err_token_validation": "Error al validar el token:\n{errors}",
    "gui.save_ok_title": "Ajustes guardados",
    "gui.save_ok_msg": "Ajustes guardados correctamente. Reiniciando el puente.",
    "gui.warn_no_bridge": "¡El puente de Telegram no está activo!",
    "gui.warn_no_uid": "¡Allowed User ID no está configurado en los ajustes!",
    "gui.ctx_copy": "Copiar",
    "gui.ctx_paste": "Pegar",
    "gui.ctx_cut": "Cortar",
    "gui.ctx_select_all": "Seleccionar todo",

    # --- Telegram Slash Commands (/setMyCommands) ---
    "cmd.remote": "🎛 Control universal (Cine ⟷ Música)",
    "cmd.music": "🎵 Control de música (Spotify / YouTube / Yandex)",
    "cmd.movies": "📁 Explorador de videoteca (Películas y Series)",
    "cmd.media": "📂 Abrir videoteca",
    "cmd.watch": "👁️ Supervisión de chats personales",
    "cmd.chat": "🔀 Cambiar conversación / proyecto",
    "cmd.status": "📊 Estado y diagnóstico del puente",
    "cmd.update": "🔄 Buscar actualizaciones del programa",
    "cmd.lang": "🌐 Cambiar idioma (RU/EN/DE/UK/ZH/ES)",
    "cmd.start": "🚀 Menú principal y bienvenida",

    # --- Telegram UI: Keyboards, Commands, Prompts & Alerts ---
    "tg.kb_dialog": "💬 Chat: {title} ▾",
    "tg.kb_status": "📊 Estado",
    "tg.kb_remote": "🎬 Control PotPlayer",
    "tg.kb_media": "📁 Videoteca",
    "tg.kb_lang": "🌐 Idioma",
    "tg.lang_menu_title": "🌐 **Selecciona el idioma de la interfaz (Telegram y Windows):**\nIdioma actual: **{current}**\n\nElige tu idioma preferido abajo:",
    "tg.lang_changed_toast": "Idioma cambiado: {lang_name}",
    "tg.lang_changed_msg": "✅ Idioma cambiado a **{lang_name}**.\nLos comandos, el teclado de Telegram y la aplicación de escritorio se han actualizado.",
    "tg.btn_lang": "🌐 Idioma ({code})",

    "tg.welcome": (
        "🤖 **Telegram Most for Windows v{version}** ({bridge_name})\n\n"
        "• Usuario: `{user_id}` (autorizado)\n"
        "• Estado del puente: `{status}`\n"
        "• UUID de sesión: `{session_id}`\n"
        "• Idioma de interfaz: `{lang_name}`"
    ),
    "tg.session_autodiscover": "Detección automática",
    "tg.session_unset": "No configurado",
    "tg.status_text": (
        "📊 Diagnóstico de Telegram Most v{version}\n"
        "• Agente: {agent}\n"
        "• Chat: {chat_title}\n"
        "{model_line}"
        "──────────\n"
        "• Estado de conexión: {status}\n"
        "• UUID de sesión: {session_id}\n"
        "• Pasarela REST/MCP: 127.0.0.1:{port} (Activa)\n"
        "• Respuestas de voz: {voice_state}\n"
        "• Idioma de interfaz: {lang_name}\n"
        "• Cola Outbox: {outbox_dir}\n"
    ),
    "tg.voice_on": "Activadas",
    "tg.voice_off": "Desactivadas",
    "tg.btn_check_updates": "🔄 Buscar actualizaciones",
    "tg.unauthorized_action": "Acción denegada: chat no autorizado",

    "tg.pair_success": "✅ ¡Vinculación completada!\nTu Telegram ID (`{user_id}`) ya está conectado a **{bridge_name}**.\nYa puedes controlar tu asistente IA desde aquí.",
    "tg.pair_already": "ℹ️ Tu Telegram ID (`{user_id}`) ya está autorizado.",
    "tg.pair_invalid": "❌ Token de vinculación inválido o expirado (válido 120s). Genera uno nuevo en los ajustes del equipo.",
    "tg.status_connecting": "Iniciando servicios...",
    "tg.status_stopped": "Servicio detenido.",
    "tg.status_wait_pair": "Esperando el comando /start pair_<token>...",

    # --- Watch Menu & Flow ---
    "tg.watch_menu_title": "Menú de supervisión de chats:",
    "tg.watch_choose_delete": "Selecciona un chat para quitar:",
    "tg.watch_prompt_input": "➕ Envía `@username` o `Nombre del grupo, palabra1, palabra2`:",
    "tg.watch_prompt_full": (
        "➕ **Añadir chat a supervisión**\n\n"
        "Responde con un mensaje:\n"
        "• `@username` (para un contacto personal o canal)\n"
        "• O `Nombre del grupo, palabra1, palabra2` (con filtro por palabras clave)\n\n"
        "*Ejemplos:*\n"
        "• `@durov`\n"
        "• `Logística, carga, contrato, almacén`\n\n"
        "Toca el botón inferior para cancelar:"
    ),
    "tg.watch_await_input_toast": "Esperando entrada...",
    "tg.watch_btn_cancel": "◀️ Cancelar",
    "tg.watch_btn_back": "◀️ Volver al menú",
    "tg.watch_btn_add": "➕ Añadir chat",
    "tg.watch_btn_del": "➖ Quitar chat",
    "tg.watch_btn_refresh": "🔄 Actualizar",
    "tg.watch_btn_remove_item": "❌ Quitar: {name}",
    "tg.watch_kw_hint": " (filtro: {count} pal.)",
    "tg.watch_kw_line": "\nFiltro de palabras clave: `{keywords}`",
    "tg.watch_added_linked": "✅ Chat **{name}** añadido y vinculado al contacto:\n**{full_name}**{user_hint} (ID: `{chat_id}`){kw_text}",
    "tg.watch_multi_match": "🔍 Varios contactos coinciden con «{name}». Elige uno:",
    "tg.watch_added_pending": "✅ ¡Chat **{name}** añadido a supervisión!{kw_text}\nℹ️ *No encontrado en diálogos recientes: el ID se vinculará automáticamente al primer mensaje.*",
    "tg.watch_removed": "🗑️ Chat **{name}** eliminado de la supervisión.",
    "tg.watch_not_found": "❌ Chat '{name}' no encontrado.",
    "tg.watch_toggled_ok": "Estado actualizado",
    "tg.watch_toggled_err": "Error",
    "tg.watch_del_toast": "Elige un chat para quitar",
    "tg.watch_back_toast": "Menú principal",
    "tg.watch_rm_toast": "Chat eliminado",
    "tg.watch_ref_toast": "Actualizado",
    "tg.watch_picked_toast": "¡Contacto seleccionado!",
    "tg.watch_picked_msg": "✅ Chat **{name}** vinculado correctamente con:\n**{full_name}**{user_hint} (ID: `{chat_id}`)",
    "tg.watch_choice_expired": "Selección expirada o no encontrada",

    # --- Drafts & Responses (W1/W2) ---
    "tg.draft_bad_btn_format": "Formato de botón inválido",
    "tg.draft_bad_idx": "Índice de opción inválido",
    "tg.draft_not_found": "Borrador no encontrado o ya enviado",
    "tg.draft_in_flight": "⏳ Ya se está enviando, espera...",
    "tg.draft_opt_not_found": "Opción no encontrada",
    "tg.draft_watcher_inactive": "Error: el supervisor no está activo",
    "tg.draft_self_target_toast": "🛑 Bloqueado: destinatario inválido",
    "tg.draft_self_target_msg": "🛑 **Envío bloqueado (Anti-Self-Target):** falta el destinatario o coincide con tu propia cuenta. Borrador conservado.",
    "tg.draft_react_sending": "⏳ Enviando reacción {emoji}...",
    "tg.draft_opt_sending": "⏳ Enviando opción {num}...",
    "tg.draft_msg_sending": "⏳ Enviando mensaje...",
    "tg.draft_react_done": "✅ Reacción {emoji} añadida al mensaje para {target}.",
    "tg.draft_opt_done": "✅ Opción {num} enviada a {target}:\n> {text}",
    "tg.draft_msg_done": "✅ ¡Mensaje enviado a {target}!",
    "tg.draft_opt_fail": (
        "⚠️ **No se pudo enviar la opción {num} ({target})**\n"
        "Motivo: `{reason}`\n"
        "Borrador conservado — toca el botón de nuevo para reintentar."
    ),
    "tg.draft_msg_fail": (
        "⚠️ **No se pudo enviar el mensaje ({target})**\n"
        "Motivo: `{reason}`\n"
        "Borrador conservado — toca el botón de nuevo para reintentar."
    ),
    "tg.draft_unknown_err": "error desconocido de MTProto",
    "tg.draft_timeout_err": "TIMEOUT: tiempo de espera de MTProto agotado (12s)",
    "tg.draft_cancelled_toast": "Cancelado",
    "tg.draft_cancelled_msg": "❌ Envío cancelado",
    "tg.draft_already_replied": "✅ Ya respondiste manualmente — borrador descartado.",
    "tg.draft_options_header": "📝 **Opciones de respuesta para {target}**:",
    "tg.draft_option_block": "\n{badge} **Opción {num}:**\n> {text}",
    "tg.draft_option_btn": "{badge} Opción {num}: {preview}",
    "tg.draft_btn_send": "✅ Enviar",
    "tg.draft_btn_cancel": "❌ Cancelar",
    "tg.draft_single_header": "📝 **Respuesta preparada para {target}**:\n> {text}",
    "tg.draft_default_target": "destinatario",

    # --- Chat Selection Menu ---
    "tg.chat_choose": "Selecciona la conversación activa:",
    "tg.chat_pin_current": "📌 Fijar actual: {title}",
    "tg.chat_btn_pin": "➕ Fijar",
    "tg.chat_btn_unpin": "➖ Desfijar",
    "tg.chat_btn_refresh": "🔄 Actualizar",
    "tg.chat_btn_all": "📚 Todos los chats de Antigravity (BD)",
    "tg.chat_btn_unpin_item": "❌ Desfijar: {name}",
    "tg.chat_btn_back": "◀️ Atrás",
    "tg.chat_btn_prev": "⬅️ Ant.",
    "tg.chat_btn_next": "Sig. ➡️",
    "tg.chat_page": "Pág. {cur}/{total}",
    "tg.chat_refreshed": "Lista actualizada",
    "tg.chat_unpinned": "Perfil desfijado",
    "tg.chat_pinned": "Perfil fijado",
    "tg.chat_switched_msg": "✅ Conversación activa cambiada a:\n`{title}`",
    "tg.chat_switched_toast": "Chat cambiado",

    # --- HITL & Incoming Media ---
    "tg.hitl_default_prompt": "Se requiere confirmación de acción",
    "tg.hitl_action": "⚙️ **Acción:** `{action}`\n\n",
    "tg.hitl_request": "🛡️ **Solicitud de confirmación de acción (Human-in-the-Loop)**\n\n{action_header}📝 **Descripción:**\n{prompt}\n\n⏳ _Esperando decisión del usuario ({timeout}s)..._",
    "tg.hitl_btn_allow": "✅ Permitir",
    "tg.hitl_btn_deny": "❌ Denegar",
    "tg.hitl_verdict_allow": "✅ **Aprobado por el usuario**",
    "tg.hitl_verdict_deny": "❌ **Denegado por el usuario**",
    "tg.hitl_resolved": "🛡️ **Solicitud de confirmación**\n\n{action_header}📝 **Descripción:**\n{prompt}\n\n📌 **Veredicto:** {verdict}",
    "tg.hitl_timeout": "🛡️ **Solicitud de confirmación**\n\n{action_header}📝 **Descripción:**\n{prompt}\n\n⏳ **Estado:** ⚠️ _Tiempo agotado ({timeout}s). Acción denegada._",
    "tg.hitl_toast_allow": "Acción permitida ✅",
    "tg.hitl_toast_deny": "Acción denegada ❌",
    "tg.hitl_expired": "La solicitud ya no está activa",
    "tg.voice_dl_err": "⚠️ Error al descargar el mensaje de voz.",
    "tg.voice_recognized": "🎙️ *Transcrito:* {text}",
    "tg.voice_stt_fail": "⚠️ No se pudo transcribir la nota de voz.",
    "tg.photo_too_big": "⚠️ La foto supera los 20 MB y no se descargó.",
    "tg.photo_dl_err": "⚠️ Error al descargar la foto de Telegram.",
    "tg.video_too_big": "⚠️ El video supera los 20 MB y no se descargó.",
    "tg.video_dl_err": "⚠️ Error al descargar el video de Telegram.",
    "tg.doc_too_big": "⚠️ El documento supera los 20 MB y no se descargó.",
    "tg.doc_dl_err": "⚠️ Error al descargar el documento de Telegram.",
    "tg.watched_no_caption": "[Captura / imagen sin texto]",
    "tg.watched_notify_group": "🔔 **Mensaje entrante en '{chat}' de {sender}**{handle}:\n> {text}",
    "tg.watched_notify_private": "🔔 **Mensaje entrante de {sender}**{handle}:\n> {text}",
    "tg.watched_media_multi": "📸 Multimedia de '{source}'",
    "tg.watched_media_single": "📸 Captura de '{source}'",
    "tg.media_dir_connected": "✅ **Carpeta conectada a la videoteca:**\n`{path}`\n\n{listing}",
    "tg.conv_unset_warn": "⚠️ Atención: el Conversation ID no está configurado. Abre Ajustes para seleccionar una sesión activa.",

    # --- PotPlayer & System Media Remotes ---
    "remote.pot_btn_rw30": "⏪ -30s",
    "remote.pot_btn_play_pause": "⏯️ Play/Pausa",
    "remote.pot_btn_ff30": "⏩ +30s",
    "remote.pot_btn_voldn": "🔉 Vol -",
    "remote.pot_btn_volup": "🔊 Vol +",
    "remote.pot_btn_mute": "🔇 Silenciar",
    "remote.pot_btn_prev": "⏮️ Ant.",
    "remote.pot_btn_fullscreen": "📺 Completa",
    "remote.pot_btn_next": "⏭️ Sig.",
    "remote.pot_btn_launch": "🚀 Abrir",
    "remote.pot_btn_close_player": "🛑 Cerrar",
    "remote.btn_refresh_status": "🔄 Actualizar",
    "remote.btn_hide": "✖️ Ocultar control",
    "remote.btn_to_music": "🎵 Cambiar a Música (Spotify/YouTube)",
    "remote.btn_to_cinema": "🎬 Cambiar a Cine (PotPlayer)",
    "remote.sys_btn_prev": "⏮️ Pista ant.",
    "remote.sys_btn_play_pause": "⏯️ Play/Pausa",
    "remote.sys_btn_next": "⏭️ Pista sig.",
    "remote.pot_header": "🎬 **Control táctil de PotPlayer**",
    "remote.pot_status_line": "{icon} **Estado:** {label}",
    "remote.pot_now_playing": "▶️ **Reproduciendo ahora:**\n`{title}`",
    "remote.pot_controls_hint": "⚡ _Controla la reproducción con los botones de abajo:_",
    "remote.pot_closed_status": "⚪ **Estado:** _PotPlayer está cerrado_",
    "remote.pot_closed_hint": "Toca el botón inferior para iniciar el reproductor.",
    "remote.state_playing": "Reproduciendo",
    "remote.state_paused": "En pausa",
    "remote.state_stopped": "Detenido",
    "remote.pot_title_stopped": "No iniciado",
    "remote.pot_title_idle": "Reproduciendo / En espera",
    "remote.sys_header_active": "🎵 **Control de música ({source})**",
    "remote.sys_source_line": "{icon} **Fuente:** {source}",
    "remote.sys_now_playing": "▶️ **Reproduciendo ahora:**\n`{track} ({source})`",
    "remote.sys_hint_active": "⚡ _Control multimedia de Windows:_",
    "remote.sys_header_idle": "🎵 **Control de música (Spotify / YouTube / Yandex)**",
    "remote.sys_status_idle": "⚪ **Estado:** _No se detectó ningún reproductor activo_",
    "remote.sys_hint_idle": "Los botones inferiores controlan las teclas multimedia globales y el volumen del sistema.",
    "remote.sys_source_fallback": "Audio del sistema Windows",
    "remote.sys_switched": "🎛️ Reproductor activo: {source}",
    "remote.sys_btn_fullscreen": "⛶ Pantalla comp.",
    "remote.sys_btn_exit_fullscreen": "↙️ Salir p. comp.",
    "remote.sys_cmd_fullscreen": "⛶ Pantalla completa (F)",
    "remote.sys_cmd_exit_fullscreen": "↙️ Salir de pantalla completa (Esc)",
    "remote.sys_err_no_browser": "⚠️ No se encontró la ventana del navegador con YouTube",
    "remote.sys_track_idle": "Sin reproductor en segundo plano (control de audio del sistema)",
    "remote.toast_mode_music": "🎵 Modo: Música (Spotify / YouTube)",
    "remote.toast_mode_cinema": "🎬 Modo: Cine (PotPlayer)",
    "remote.toast_hidden": "Control oculto",
    "remote.toast_refreshed": "Estado actualizado",
    "remote.cmd_play_pause": "⏯️ Reproducir / Pausa",
    "remote.cmd_stop": "⏹️ Detener",
    "remote.cmd_prev": "⏮️ Cap. anterior",
    "remote.cmd_next": "⏭️ Cap. siguiente",
    "remote.cmd_rw5": "⏪ Retroceder -5s",
    "remote.cmd_ff5": "⏩ Avanzar +5s",
    "remote.cmd_rw30": "⏪ Retroceder -30s",
    "remote.cmd_ff30": "⏩ Avanzar +30s",
    "remote.cmd_volup": "🔊 Subir volumen",
    "remote.cmd_voldn": "🔉 Bajar volumen",
    "remote.cmd_mute": "🔇 Silenciar / Activar",
    "remote.cmd_audio": "🗣 Cambiar pista de audio",
    "remote.cmd_subs": "💬 Subtítulos Sí/No",
    "remote.cmd_fullscreen": "⛶ Pantalla completa",
    "remote.sys_cmd_next": "⏭️ Pista siguiente",
    "remote.sys_cmd_prev": "⏮️ Pista anterior",
    "remote.err_not_running": "⚠️ PotPlayer no está en ejecución",
    "remote.err_win_only": "⚠️ Solo compatible con Windows",
    "remote.msg_closing": "🛑 Cerrando PotPlayer...",
    "remote.err_close_fail": "⚠️ No se pudo cerrar PotPlayer",
    "remote.err_unknown_cmd": "Comando desconocido: {action}",
    "remote.err_send_cmd": "⚠️ Error al enviar el comando",
    "remote.err_file_not_found": "⚠️ Archivo no encontrado: {name}",
    "remote.err_bad_ext": "⚠️ Extensión de archivo no compatible: {ext}",
    "remote.err_exe_not_found": "⚠️ No se encontró PotPlayer.exe",
    "remote.msg_started_file": "▶️ Iniciado: {name}",
    "remote.msg_launching": "🚀 Iniciando PotPlayer...",
    "remote.err_launch": "Error al iniciar: {error}",
    "remote.err_key": "⚠️ Error al enviar tecla multimedia: {error}",

    # --- Media Library ---
    "medialib.disabled": "📁 **Videoteca desactivada**\n\nActiva el explorador de la videoteca en los ajustes de la aplicación.",
    "medialib.btn_close": "✖️ Cerrar",
    "medialib.btn_close_lib": "✖️ Cerrar videoteca",
    "medialib.btn_add": "➕ Añadir carpeta",
    "medialib.btn_del": "🗑️ Quitar carpeta",
    "medialib.btn_back": "↩️ Volver",
    "medialib.btn_root": "📁 Raíz de videoteca",
    "medialib.btn_up": "📁 Subir un nivel",
    "medialib.btn_to_roots": "📁 Lista de carpetas",
    "medialib.btn_prev": "⬅️ Ant.",
    "medialib.btn_next": "Sig. ➡️",
    "medialib.no_roots": "📁 **Videoteca**\n\n⚠️ **No se encontraron carpetas de video accesibles.**\nRutas comprobadas:\n{paths}",
    "medialib.empty_paths": "• _(vacío)_",
    "medialib.folder_missing": "📁 **Videoteca**\n\n⚠️ Carpeta no encontrada o inaccesible.",
    "medialib.multi_header": "📁 **Videoteca** (Pág. {cur}/{total})\nElige una unidad o carpeta:",
    "medialib.root_header": "📁 **Videoteca** (Pág. {cur}/{total})\nCarpeta: `{path}`",
    "medialib.sub_header": "📂 **{crumb}** (Pág. {cur}/{total})",
    "medialib.empty_dir": "\n\n_(No hay videos ni subcarpetas en este directorio)_",
    "medialib.add_title": "➕ **Añadir carpeta a la videoteca**\nToca una carpeta detectada abajo o envía la ruta completa en el chat (p. ej. `D:\\Movies` o `C:\\Media`).{found}",
    "medialib.add_found": "\n\n💡 **Carpetas encontradas en las unidades:**\n{dirs}",
    "medialib.add_none": "\n\n_(No se encontraron carpetas adicionales de películas)_",
    "medialib.items_count": " ({count} elem.)",
    "medialib.del_title": "🗑️ **Quitar carpeta de la videoteca**\n\nToca la carpeta que deseas desconectar:\n{dirs}",
    "medialib.toast_closed": "Videoteca cerrada",
    "medialib.toast_added": "✅ Añadida: {name}",
    "medialib.toast_dir_missing": "Carpeta no encontrada",
    "medialib.toast_removed": "🗑️ Carpeta eliminada",
    "medialib.toast_remove_err": "Error al quitar la carpeta",
    "medialib.toast_page": "Página {page}",
    "medialib.toast_file_missing": "⚠️ Archivo no encontrado o inaccesible",
    "medialib.toast_launch_err": "⚠️ Error al abrir el archivo",

    # --- Auto-Updater ---
    "updater.default_notes": "- Mejoras de estabilidad y seguridad",
    "updater.tg_notify": "🚀 **¡Actualización disponible: Telegram Most v{version}!**\n*Novedades:*\n{notes}\n\n🔒 Suma SHA-256 verificada con la publicación.",
    "updater.btn_apply": "⬇️ Actualizar",
    "updater.btn_later": "❌ Más tarde",
    "updater.checking_toast": "Buscando actualizaciones en GitHub...",
    "updater.up_to_date_msg": "✅ Ya utilizas la última versión (**v{version}**).",
    "tray.upd_confirm_title": "Actualización de Telegram Most disponible",
    "tray.upd_confirm_body": "Hay una nueva versión de Telegram Most (v{version}) disponible.\n\n¿Deseas descargarla e instalarla ahora?",
    "updater.post_update_ok": "✅ ¡Actualización de Telegram Most a v{version} completada con éxito! El puente vuelve a estar en línea.",
    "updater.post_update_rollback": "⚠️ No se pudo aplicar la actualización a v{target} — se restauró la versión v{current}.",
    "updater.not_init": "⚠️ El servicio de actualización no está inicializado.",
    "updater.later_toast": "Recordatorio para v{version} pospuesto.",
    "updater.later_msg": "⏸ Actualización a **v{version}** pospuesta. Puedes iniciarla cuando quieras desde «Estado».",
    "updater.downloading_toast": "Iniciando descarga de v{version}...",
    "updater.downloading_msg": "⏳ **Descargando Telegram Most v{version}...**\nVerificando suma SHA-256.",
    "updater.inactive": "⚠️ El servicio de actualización está inactivo.",
    "updater.no_metadata": "⚠️ No se pudieron obtener los metadatos de la versión.",
    "updater.ready_applying": "✅ Paquete **v{version}** descargado y verificado por SHA-256.\n🔄 Deteniendo el puente e instalando la actualización (5–10s)...",
    "updater.error_msg": "❌ **Error de actualización:** {error}",

    # --- UserbotWatcher Errors ---
    "watcher.err_offline": "Userbot no está conectado a MTProto.",
    "watcher.err_inactive": "Userbot no está activo.",
    "watcher.err_rate_limit": "Límite de frecuencia superado (espera TokenBucket).",
    "watcher.err_invalid_recipient": "No se pudo resolver el destinatario '{target}'.",
    "watcher.err_self_reaction": "Bloqueado intento de reacción hacia uno mismo (Anti-Self-Target).",
    "watcher.err_self_message": "Bloqueado envío a Mensajes guardados / propietario (Anti-Self-Target).",
    "watcher.err_flood_wait": "Restricción Telegram FloodWait ({seconds}s).",

    # --- Hermes Agent Backend (v1.5.1+) ---
    "gui.bridge_backend": "Backend de agente:",
    "gui.hermes_profile": "Perfil de Hermes:",
    "cmd.profile": "👤 Perfil de Hermes",
    "cmd.model": "🧠 Modelo de Hermes",
    "cmd.kb": "⌨️ Mostrar/ocultar teclado",
    "tg.hermes_new_chat": "Nuevo chat",
    "tg.hermes_new_chat_btn": "➕ Nuevo chat Hermes",
    "tg.hermes_new_chat_msg": "✨ Modo de nuevo chat Hermes activado. Tu próximo mensaje iniciará una nueva sesión.",
    "tg.hermes_err": "⚠️ Error de Hermes: {error}",
    "tg.hermes_profile_btn": "👤 Perfil: {profile}",
    "tg.hermes_model_btn": "🧠 Modelo",
    "tg.hermes_profile_menu": "👤 **Seleccionar perfil de Hermes**\nPerfil actual: `{profile}`\n\nElige un perfil:",
    "tg.hermes_profile_switched": "✅ Perfil de Hermes cambiado a `{profile}`.\nElige un chat de este perfil abajo:",
    "tg.hermes_model_loading": "⏳ Cargando catálogo de modelos de Hermes (`{profile}`)...",
    "tg.hermes_model_providers_title": "🧠 **Modelo de Hermes ({profile})**\nModelo actual: `{model}`\nProveedor: `{provider}`\n\nElige un proveedor:",
    "tg.hermes_model_list_title": "🧠 **Modelos de {provider}** ({profile})\nActual: `{model}`\n\nElige un modelo:",
    "tg.hermes_model_switched": "✅ Modelo del perfil `{profile}` actualizado:\n• Proveedor: `{provider}`\n• Modelo: `{model}`\n*(Sincronizado con config.yaml de Hermes)*",
    "tg.hermes_only_cmd": "ℹ️ Este comando solo está disponible para puentes con backend Hermes.",
    "tg.watch_antigravity_only": "ℹ️ La supervisión de chats personales (/watch) solo está disponible en el tema de Antigravity.",
    "tg.btn_close": "✖️ Cerrar",
    "tg.panel_closed": "✖️ Panel cerrado.",
    "tg.kb_hide": "🔽 Ocultar",
    "tg.kb_hidden_msg": "🔽 Teclado inferior oculto. Todos los comandos siguen en el botón Menú, o usa /kb para mostrarlo.",
    "tg.kb_shown_msg": "⌨️ Teclado inferior visible.",
    "tg.btn_toggle_kb_show": "⌨️ Mostrar teclado",
    "tg.btn_toggle_kb_hide": "🔽 Ocultar teclado",
    "tg.status_hermes_block": "• Perfil Hermes: `{profile}`\n• Modelo: `{model}` (`{provider}`)\n",
    "tg.status_agent_hermes": "🤖 Hermes (perfil: {profile})",
    "tg.status_agent_antigravity": "⚡ Antigravity",
    "tg.status_model_line": "• Modelo: {model} ({provider})\n",
    "tg.chat_choose_scoped": "{agent} — elige el chat activo:",
    "cmd.topics": "🧵 Temas de agentes (Chat único)",
    "tg.btn_topics": "🧵 Temas de agentes",
    "tg.topics_menu_title": "🧵 **Temas de Telegram (Bot unificado para agentes)**\n{route_info}\n\nCada tema mantiene su propio historial independiente para su agente y perfil asignado.",
    "tg.topics_auto_btn": "✨ Crear temas automáticamente (Antigravity + Hermes)",
    "tg.topics_bind_ag_btn": "⚡ Vincular este tema a Antigravity",
    "tg.topics_bind_hermes_btn": "🤖 Vincular a Hermes ({profile})",
    "tg.topics_created_ok": "✅ **Temas creados en este chat del bot:**\n{list}\n\nAbre cualquier tema y escribe ahí directamente: las respuestas quedarán separadas.",
    "tg.topics_need_botfather": "⚠️ **Telegram rechazó la creación de temas:** `{error}`\n\nPara activar hilos en este bot:\n1. Abre **@BotFather** y pulsa el botón azul **Open** abajo a la izquierda (Mini App de BotFather).\n2. Elige este bot → **Bot Settings** → activa **Threaded Mode**.\n3. Pulsa otra vez en crear temas automáticamente.",
    "tg.topics_bound_ok": "✅ Este tema ha quedado vinculado a: `{target}`.",
    "tg.topics_not_in_topic": "ℹ️ Entra primero en un tema concreto (o usa la creación automática).",
    "tg.hermes_working_progress": "⏳ Hermes (`{profile}`) sigue trabajando (pasos: {steps}, ~{mins} min)…",
    "tg.hermes_waiting_extended": "⏳ Hermes (`{profile}`) sigue activo preparando la respuesta (~{mins} min) — ampliando la espera (+{ext_mins} min)…",
    "tg.hermes_request_accepted": "⏳ Solicitud enviada a Hermes (`{profile}`), esperando respuesta…",
}
