"""German locale (de) for Telegram Most for Windows v1.4.0."""

STRINGS = {
    # --- System Tray ---
    "tray.settings": "⚙️ Einstellungen",
    "tray.restart": "🔄 Telegram-Bridge neu starten",
    "tray.outbox": "📁 Outbox-Ordner",
    "tray.logs": "📜 Ereignisprotokoll",
    "tray.check_updates": "🔄 Nach Updates suchen",
    "tray.language": "🌐 Sprache",
    "tray.exit": "❌ Beenden",
    "tray.init_tooltip": "Telegram Most (Initialisierung...)",
    "tray.started_title": "Telegram Most gestartet",
    "tray.started_body": "Die Anwendung läuft im Windows-Infobereich",
    "tray.no_bridges": "Keine aktiven Bridges",
    "tray.all_active": "Alle Bridges aktiv",
    "tray.status_error_prefix": "Fehler: ",
    "tray.connecting": "Verbindung wird hergestellt...",
    "tray.update_notify_title": "Telegram Most — Update",
    "tray.update_notify_body": "Neue Version v{version} verfügbar",
    "tray.up_to_date_body": "Sie nutzen die aktuelle Version (v{version})",

    # --- Settings GUI: Window & Tabs & Bottom Bar ---
    "gui.window_title": "Telegram Most v{version} — Einstellungen",
    "gui.save_apply": "💾 Speichern & Anwenden",
    "gui.checking": "⏳ Prüfung...",
    "gui.hide_to_tray": "In den Tray minimieren",
    "gui.language_label": "🌐 Sprache:",
    "gui.tab_settings": " ⚙️ Bridge-Einstellungen ",
    "gui.tab_gateway": " 🌐 REST / MCP Gateway ",
    "gui.tab_remote": " 🎛 Fernbedienung ",
    "gui.tab_medialib": " 📁 Mediathek ",
    "gui.tab_logs": " 📜 Protokoll ",

    # --- Settings GUI: Bridge Settings Tab ---
    "gui.bridge_header": "Konfiguration der Telegram-Bridge",
    "gui.bridge_sub": "Hochgeschwindigkeits-Brücke zwischen Telegram und Ihrer lokalen Antigravity-KI-Sitzung",
    "gui.select_bridge": "Telegram-Bridge auswählen:",
    "gui.btn_add": "➕ Hinzufügen",
    "gui.btn_del": "🗑️ Löschen",
    "gui.token_label": "Telegram Bot Token:",
    "gui.btn_token_help": "❓ Wie erhalte ich ein Token?",
    "gui.show": "Anzeigen",
    "gui.btn_test_token": "🔍 Token prüfen",
    "gui.token_checking": "⏳ Token wird über Telegram API geprüft...",
    "gui.bridge_enabled": "Bridge aktiviert",
    "gui.bridge_name": "Bridge-Name:",
    "gui.uid_label": "Allowed User ID:",
    "gui.btn_uid_help": "❓ ID-Anleitung",
    "gui.btn_quick_pair": "🔗 1-Klick-Kopplung",
    "gui.conv_label": "Active Conversation ID (KI-Sitzung):",
    "gui.btn_conv_help": "❓ Was ist eine KI-Sitzung?",
    "gui.btn_conv_list": "🔄 Chats laden",
    "gui.btn_conv_latest": "⚡ Letzter Chat",
    "gui.conv_hint": "Wählen Sie einen Dialog aus der Liste oder fügen Sie die genaue Antigravity-UUID ein",
    "gui.options_group": " Programmoptionen ",
    "gui.opt_autostart": "Automatisch mit Windows starten (Autostart)",
    "gui.opt_minimized": "Minimiert im System-Tray starten",
    "gui.opt_voice": "Sprachantworten-Synthese (TTS) aktivieren",
    "gui.opt_remote_hint": "🎛 Fernbedienung & Mediathek: in Telegram über Tasten oder /remote, /movies verfügbar",
    "gui.upd_group": " 🔄 Programm-Updates (GitHub Releases) ",
    "gui.upd_auto_check": "Automatisch nach Updates suchen (alle 24 Stunden)",
    "gui.upd_check_now": "🔍 Jetzt prüfen",
    "gui.upd_status_idle": "Status: Klicken Sie auf «Jetzt prüfen»",
    "gui.upd_status_checking": "⏳ Suche auf GitHub nach Updates...",
    "gui.upd_status_found": "🚀 Version v{version} gefunden!",
    "gui.upd_status_latest": "✅ Sie verwenden bereits die aktuelle Version",
    "gui.upd_status_inactive": "⚠️ Update-Dienst ist inaktiv",
    "gui.upd_status_error": "⚠️ Fehler: {error}",
    "gui.upd_install_now": "⬇️ v{version} installieren",
    "gui.upd_downloading": "⏳ Lade v{version} herunter ({pct}%)...",
    "gui.upd_applying": "🔄 Installiere v{version} & starte neu...",

    # --- Settings GUI: Gateway Tab ---
    "gui.gw_header": "Lokales REST-Gateway & MCP Proxy",
    "gui.gw_sub": "Schnelle Alternative zu Outbox-Dateien: sofortige Zustellung, Token-Streaming und Long-Polling.",
    "gui.gw_note_title": "💡 Auf diesem Tab muss nichts manuell eingerichtet werden!",
    "gui.gw_btn_help": "❓ Ausführliche Hilfe",
    "gui.gw_note_body": (
        "Das REST- und MCP-Gateway läuft ausschließlich lokal auf Ihrem PC (127.0.0.1).\n"
        "Ein Bearer-Token wird automatisch erstellt, um den lokalen Port vor\n"
        "unbefugtem Zugriff zu schützen. Manuelle Änderungen sind nicht nötig."
    ),
    "gui.gw_status_group": " Gateway-Status ",
    "gui.gw_server_status": "Serverstatus:",
    "gui.gw_server_active": "  🟢 AKTIV (127.0.0.1)",
    "gui.gw_port_info": "Netzwerkport: {port}  |  Bindung: Loopback Only (DNS-Rebinding-geschützt)",
    "gui.gw_token_group": " Gateway-Autorisierungsschlüssel (Bearer Token) ",
    "gui.gw_copy_token": "📋 Token kopieren",
    "gui.gw_token_copied_title": "REST / MCP Gateway",
    "gui.gw_token_copied_msg": "Bearer Token in die Zwischenablage kopiert!",
    "gui.gw_mcp_group": " Model Context Protocol (MCP Server) ",
    "gui.gw_stdio_cmd": "STDIO-Befehl:",
    "gui.gw_copy_mcp": "📋 JSON-Konfig kopieren",
    "gui.gw_mcp_copied_title": "MCP Proxy",
    "gui.gw_mcp_copied_msg": "MCP-Konfiguration in die Zwischenablage kopiert!\nFügen Sie sie in die mcp_config.json Ihres KI-Assistenten ein.",
    "gui.gw_endpoints_group": " Verfügbare REST-Endpunkte ",
    "gui.gw_ep_outbox": "Nachrichten und Medien senden",
    "gui.gw_ep_stream": "Echtzeit-Token-Streaming",
    "gui.gw_ep_wait": "Long-Polling eingehender Nachrichten",
    "gui.gw_ep_health": "Gateway-Funktionsprüfung",

    # --- Settings GUI: Remote Tab ---
    "gui.rem_header": "🎛 Universelle Medien-Fernbedienung",
    "gui.rem_sub": "Dual-Modus-Steuerung: Daum PotPlayer Videoplayer und System-Audioplayer (Spotify, YouTube, Yandex Music).",
    "gui.rem_pot_group": " 🎬 Daum PotPlayer (Kino-Modus) ",
    "gui.rem_status": "Status:",
    "gui.rem_checking": "  Prüfung...",
    "gui.rem_file": "Datei:",
    "gui.rem_pot_running": "  🟢 PotPlayer läuft",
    "gui.rem_pot_active_empty": "Aktiv (keine Datei geöffnet)",
    "gui.rem_pot_stopped": "  ⚪ PotPlayer läuft nicht",
    "gui.rem_pot_off": " Player geschlossen",
    "gui.rem_pot_launch_ok": "🚀 Startbefehl an PotPlayer gesendet!",
    "gui.rem_pot_launch_fail": "Start fehlgeschlagen: {error}",
    "gui.rem_launch": "🚀 Player starten",
    "gui.rem_close_player": "🛑 Player schließen",
    "gui.rem_rw30": "⏪ -30 Sek",
    "gui.rem_play_pause": "⏯️ Play / Pause",
    "gui.rem_ff30": "⏩ +30 Sek",
    "gui.rem_voldn": "🔉 Leiser",
    "gui.rem_mute": "🔇 Stumm",
    "gui.rem_volup": "🔊 Lauter",
    "gui.rem_prev_ep": "⏮️ Vorh. Folge",
    "gui.rem_fullscreen": "📺 Vollbild",
    "gui.rem_next_ep": "⏭️ Nächs. Folge",
    "gui.rem_sys_group": " 🎵 Systemmusik (Spotify / YouTube / Yandex Music) ",
    "gui.rem_bg_player": "Hintergrund-Player:",
    "gui.rem_sys_none": "  ⚪ Keine Player erkannt (Tasten wirken global)",
    "gui.rem_prev_track": "⏮️ Vorh. Titel",
    "gui.rem_next_track": "⏭️ Nächs. Titel",
    "gui.rem_tg_group": " Telegram-Integration ",
    "gui.rem_tg_hint": "Steuerung vom Handy:",
    "gui.rem_btn_send_cinema": "🎬 Kino-Fernbedienung in Telegram öffnen",
    "gui.rem_btn_send_music": "🎵 Musik-Fernbedienung in Telegram öffnen",
    "gui.rem_btn_refresh": "🔄 Status aktualisieren",
    "gui.rem_tg_kb_updated": "📱 Tastatur & Fernbedienung aktualisiert!",
    "gui.rem_tg_sent": "Fernbedienung an Ihr Telegram gesendet!",
    "gui.rem_tg_send_err": "Fehler beim Senden: {error}",

    # --- Settings GUI: Media Library Tab ---
    "gui.ml_header": "📁 Mediathek (Filme & Serien)",
    "gui.ml_sub": "Ordner für lokale Videodateien. Unterstützt 1-Klick-Wiedergabe über Telegram (/movies).",
    "gui.ml_dirs_group": " Verbundene Medienordner ",
    "gui.ml_btn_add": "➕ Ordner hinzufügen...",
    "gui.ml_btn_remove": "🗑️ Ordner entfernen",
    "gui.ml_btn_reset": "🔄 Standardwerte",
    "gui.ml_choose_dir": "Ordner mit Filmen / Serien auswählen",
    "gui.ml_opts_group": " Wiedergabeoptionen ",
    "gui.ml_opt_fullscreen": "Video beim Start aus Telegram im Vollbild öffnen",
    "gui.ml_tg_open_label": "Mediathek auf dem Handy öffnen:",
    "gui.ml_btn_open_tg": "📱 Mediathek in Telegram öffnen",
    "gui.ml_not_init": "Mediathek-Dienst ist in der aktiven Bridge nicht initialisiert!",
    "gui.ml_kb_updated": "📱 Tastatur aktualisiert! Taste «📁 Mediathek» ist bereit.",
    "gui.ml_sent_tg": "Mediathek-Explorer erfolgreich an Telegram gesendet!",
    "gui.ml_send_err": "Mediathek konnte nicht gesendet werden: {error}",

    # --- Settings GUI: Logs Tab ---
    "gui.logs_clear": "🗑️ Leeren",
    "gui.logs_export": "💾 Als TXT exportieren",
    "gui.logs_folder": "📁 Log-Ordner",
    "gui.logs_export_title": "Export",
    "gui.logs_export_msg": "Protokoll erfolgreich exportiert nach:\n{path}",

    # --- Settings GUI: Dialogs, Bridges & Validation ---
    "gui.bridge_add_title": "Neue Telegram-Bridge",
    "gui.bridge_add_prompt": "Name für den neuen Bot (z. B. 'Arbeit Jarvis'):",
    "gui.bridge_del_warn_last": "Die letzte verbleibende Bridge kann nicht gelöscht werden!",
    "gui.bridge_del_confirm_title": "Löschen",
    "gui.bridge_del_confirm_msg": "Ausgewählte Bridge löschen?",
    "gui.btn_close": "Schließen",
    "gui.btn_ok": "Verstanden",
    "gui.help_uid_title": "Was ist die Telegram-ID und wie findet man sie?",
    "gui.help_uid_action": "⚡ 1-Klick-Kopplung",
    "gui.help_uid_body": (
        "Was ist die Allowed User ID (Telegram ID)?\n\n"
        "Das ist die eindeutige numerische Kennung Ihres persönlichen Telegram-Kontos "
        "(z. B. 123456789).\n"
        "Sie sorgt aus SICHERHEITSGRÜNDEN dafür, dass der Bot NUR auf Sie reagiert "
        "und fremde Benutzer vollständig ignoriert.\n\n"
        "So tragen Sie Ihre ID ein (2 einfache Wege):\n\n"
        "1. Am einfachsten (1-Klick):\n"
        "   Klicken Sie auf '⚡ 1-Klick-Kopplung'.\n"
        "   Der Kopplungsbefehl wird kopiert. Senden Sie ihn Ihrem Bot in Telegram, "
        "und Ihre ID wird automatisch verknüpft!\n\n"
        "2. Über einen Hilfsbot:\n"
        "   Öffnen Sie @userinfobot oder @getmyid_bot in Telegram und senden Sie /start.\n"
        "   Kopieren Sie die angezeigte Zahl hierher."
    ),
    "gui.help_token_title": "So erhalten Sie ein Telegram Bot Token",
    "gui.help_token_action": "🚀 @BotFather öffnen",
    "gui.help_token_body": (
        "So erstellen Sie ein Telegram Bot Token (in 1 Minute):\n\n"
        "1. Öffnen Sie den offiziellen Bot @BotFather in Telegram\n"
        "   (Klicken Sie unten auf '@BotFather öffnen').\n\n"
        "2. Senden Sie ihm den Befehl /newbot.\n\n"
        "3. Wählen Sie einen Anzeigenamen für Ihren Bot (z. B. Mein Assistent).\n\n"
        "4. Wählen Sie einen Benutzernamen, der auf 'bot' endet\n"
        "   (z. B. my_jarvis_helper_bot).\n\n"
        "5. BotFather antwortet mit einem API-Token wie:\n"
        "   7123456789:AAHAbc123xyz...\n\n"
        "6. Kopieren Sie diesen Token in das Feld 'Telegram Bot Token'."
    ),
    "gui.help_conv_title": "Was ist die KI-Sitzung (Conversation ID)?",
    "gui.help_conv_action": "⚡ Letzten Chat finden",
    "gui.help_conv_body": (
        "Was ist die Active Conversation ID (KI-Sitzung)?\n\n"
        "Das ist der konkrete Chat in Google Antigravity (Jarvis IDE),\n"
        "mit dem Ihr Telegram-Bot verbunden ist. Ihre Nachrichten in Telegram\n"
        "werden direkt an diese KI-Unterhaltung weitergeleitet.\n\n"
        "Sie müssen keine langen UUIDs manuell suchen:\n\n"
        "• '⚡ Letzter Chat' findet und verknüpft automatisch Ihren neuesten\n"
        "  aktiven KI-Dialog mit einem Klick.\n\n"
        "• '🔄 Chats laden' lädt alle offenen Projekte in die Auswahlliste."
    ),
    "gui.help_gw_title": "Hilfe zu REST-Gateway & Bearer Token",
    "gui.help_gw_body": (
        "Was sind REST / MCP Gateway und Bearer Token?\n\n"
        "1. Das REST / MCP Gateway ist ein lokaler Dienst auf Ihrem Computer (127.0.0.1),\n"
        "   über den Skripte und Agenten verzögerungsfrei mit Telegram kommunizieren.\n\n"
        "2. Der Bearer Token ist ein automatisch erzeugter Sicherheitsschlüssel für\n"
        "   lokale Anfragen.\n\n"
        "WICHTIG:\n"
        "Normale Nutzer müssen hier NICHTS anpassen — alles arbeitet vollautomatisch."
    ),
    "gui.quick_pair_title": "1-Klick-Kopplung",
    "gui.quick_pair_body": (
        "Kopplungsbefehl erstellt und in die Zwischenablage kopiert!\n\n"
        "Senden Sie ihn an Ihren Bot in Telegram:\n{cmd}\n\n"
        "Danach wird Ihre Allowed User ID automatisch gespeichert.\n"
        "(Einmal-Token, 120 Sekunden gültig)"
    ),
    "gui.conv_pick_title": "Chat-Auswahl",
    "gui.conv_pick_found": "Aktuellster Dialog ausgewählt:\n\n{latest}\n\nFeld aktualisiert.",
    "gui.conv_pick_empty": "Keine aktiven Sitzungen im Brain gefunden. Prüfen Sie, ob der KI-Kern läuft.",
    "gui.err_title": "Fehler",
    "gui.err_uid_int": "Die Allowed User ID muss eine ganze Zahl sein.",
    "gui.err_token_validation": "Token-Validierungsfehler:\n{errors}",
    "gui.save_ok_title": "Einstellungen gespeichert",
    "gui.save_ok_msg": "Einstellungen erfolgreich gespeichert. Bridge wird neu gestartet.",
    "gui.warn_no_bridge": "Telegram-Bridge ist nicht aktiv!",
    "gui.warn_no_uid": "Keine Allowed User ID in den Einstellungen angegeben!",
    "gui.ctx_copy": "Kopieren (Copy)",
    "gui.ctx_paste": "Einfügen (Paste)",
    "gui.ctx_cut": "Ausschneiden (Cut)",
    "gui.ctx_select_all": "Alles auswählen (Select All)",

    # --- Telegram Slash Commands (/setMyCommands) ---
    "cmd.remote": "🎛 Universelle Fernbedienung (Kino ⟷ Musik)",
    "cmd.music": "🎵 Musik-Fernbedienung (Spotify / YouTube)",
    "cmd.movies": "📁 Mediathek-Explorer (Filme & Serien)",
    "cmd.media": "📂 Mediathek öffnen",
    "cmd.watch": "👁️ Überwachung persönlicher Chats",
    "cmd.chat": "🔀 Dialog / Projekt wechseln",
    "cmd.status": "📊 Diagnose & Bridge-Status",
    "cmd.update": "🔄 Nach Programm-Updates suchen",
    "cmd.lang": "🌐 Sprache wählen (RU/EN/DE/UK/ZH/ES)",
    "cmd.start": "🚀 Hauptmenü & Begrüßung",

    # --- Telegram UI: Keyboards, Commands, Prompts & Alerts ---
    "tg.kb_dialog": "💬 Dialog: {title} ▾",
    "tg.kb_status": "📊 Status",
    "tg.kb_remote": "🎬 PotPlayer-Steuerung",
    "tg.kb_media": "📁 Mediathek",
    "tg.kb_lang": "🌐 Sprache",
    "tg.lang_menu_title": "🌐 **Sprache der Oberfläche wählen (Telegram & Windows):**\nAktuelle Sprache: **{current}**\n\nWählen Sie unten eine Sprache aus:",
    "tg.lang_changed_toast": "Sprache geändert: {lang_name}",
    "tg.lang_changed_msg": "✅ Sprache auf **{lang_name}** umgestellt.\nTelegram-Befehle, Tastatur und Desktop-Oberfläche wurden aktualisiert.",
    "tg.btn_lang": "🌐 Sprache ({code})",

    "tg.welcome": (
        "🤖 **Telegram Most for Windows v{version}** ({bridge_name})\n\n"
        "• Benutzer: `{user_id}` (autorisiert)\n"
        "• Bridge-Status: `{status}`\n"
        "• Sitzungs-UUID: `{session_id}`\n"
        "• Sprache: `{lang_name}`"
    ),
    "tg.session_autodiscover": "Automatische Suche",
    "tg.session_unset": "Nicht festgelegt",
    "tg.status_text": (
        "📊 Telegram Most Diagnose v{version}\n"
        "• Agent: {agent}\n"
        "• Chat: {chat_title}\n"
        "{model_line}"
        "──────────\n"
        "• Verbindungsstatus: {status}\n"
        "• Sitzungs-UUID: {session_id}\n"
        "• REST/MCP-Gateway: 127.0.0.1:{port} (Aktiv)\n"
        "• Sprachantworten: {voice_state}\n"
        "• Sprache: {lang_name}\n"
        "• Outbox-Warteschlange: {outbox_dir}\n"
    ),
    "tg.voice_on": "Aktiviert",
    "tg.voice_off": "Deaktiviert",
    "tg.btn_check_updates": "🔄 Nach Updates suchen",
    "tg.unauthorized_action": "Aktion verweigert: nicht autorisierter Chat",

    "tg.pair_success": "✅ Kopplung erfolgreich!\nIhre Telegram-ID (`{user_id}`) ist nun mit **{bridge_name}** verknüpft.\nSie können Ihren KI-Assistenten jetzt direkt von hier steuern.",
    "tg.pair_already": "ℹ️ Ihre Telegram-ID (`{user_id}`) ist bereits autorisiert.",
    "tg.pair_invalid": "❌ Ungültiger oder abgelaufener Kopplungs-Token (120s gültig). Erstellen Sie einen neuen in den PC-Einstellungen.",
    "tg.status_connecting": "Dienste werden gestartet...",
    "tg.status_stopped": "Dienst gestoppt.",
    "tg.status_wait_pair": "Warte auf Befehl /start pair_<token>...",

    # --- Watch Menu & Flow ---
    "tg.watch_menu_title": "Chat-Überwachungsmenü:",
    "tg.watch_choose_delete": "Chat zum Entfernen auswählen:",
    "tg.watch_prompt_input": "➕ Senden Sie `@username` oder `Gruppenname, Wort1, Wort2`:",
    "tg.watch_prompt_full": (
        "➕ **Chat zur Überwachung hinzufügen**\n\n"
        "Antworten Sie mit einer Nachricht:\n"
        "• `@username` (für persönlichen Kontakt oder Kanal)\n"
        "• Oder `Gruppenname, Stichwort1, Stichwort2` (mit Filterwörtern)\n\n"
        "*Beispiele:*\n"
        "• `@durov`\n"
        "• `Logistik, Verladung, Vertrag, Lager`\n\n"
        "Zum Abbrechen unten tippen:"
    ),
    "tg.watch_await_input_toast": "Warte auf Eingabe...",
    "tg.watch_btn_cancel": "◀️ Abbrechen",
    "tg.watch_btn_back": "◀️ Zurück zum Menü",
    "tg.watch_btn_add": "➕ Chat hinzufügen",
    "tg.watch_btn_del": "➖ Chat entfernen",
    "tg.watch_btn_refresh": "🔄 Aktualisieren",
    "tg.watch_btn_remove_item": "❌ Entfernen: {name}",
    "tg.watch_kw_hint": " (grep: {count} W.)",
    "tg.watch_kw_line": "\nWortfilter: `{keywords}`",
    "tg.watch_added_linked": "✅ Chat **{name}** hinzugefügt und verknüpft mit:\n**{full_name}**{user_hint} (ID: `{chat_id}`){kw_text}",
    "tg.watch_multi_match": "🔍 Mehrere Kontakte zu «{name}» gefunden. Bitte wählen:",
    "tg.watch_added_pending": "✅ Chat **{name}** zur Überwachung hinzugefügt!{kw_text}\nℹ️ *Nicht in den obersten Dialogen gefunden — ID wird bei der ersten Nachricht automatisch verknüpft.*",
    "tg.watch_removed": "🗑️ Chat **{name}** aus der Überwachung entfernt.",
    "tg.watch_not_found": "❌ Chat '{name}' nicht gefunden.",
    "tg.watch_toggled_ok": "Status geändert",
    "tg.watch_toggled_err": "Fehler",
    "tg.watch_del_toast": "Chat zum Entfernen wählen",
    "tg.watch_back_toast": "Hauptmenü",
    "tg.watch_rm_toast": "Chat entfernt",
    "tg.watch_ref_toast": "Aktualisiert",
    "tg.watch_picked_toast": "Kontakt ausgewählt!",
    "tg.watch_picked_msg": "✅ Chat **{name}** erfolgreich verknüpft mit:\n**{full_name}**{user_hint} (ID: `{chat_id}`)",
    "tg.watch_choice_expired": "Auswahl abgelaufen oder nicht gefunden",

    # --- Drafts & Responses (W1/W2) ---
    "tg.draft_bad_btn_format": "Ungültiges Tastenformat",
    "tg.draft_bad_idx": "Ungültiger Optionsindex",
    "tg.draft_not_found": "Entwurf nicht gefunden oder bereits gesendet",
    "tg.draft_in_flight": "⏳ Wird bereits gesendet, bitte warten...",
    "tg.draft_opt_not_found": "Option nicht gefunden",
    "tg.draft_watcher_inactive": "Fehler: Watcher nicht aktiv",
    "tg.draft_self_target_toast": "🛑 Blockiert: ungültiger Empfänger",
    "tg.draft_self_target_msg": "🛑 **Senden blockiert (Anti-Self-Target):** Empfänger fehlt oder entspricht dem eigenen Konto. Entwurf gespeichert.",
    "tg.draft_react_sending": "⏳ Setze Reaktion {emoji}...",
    "tg.draft_opt_sending": "⏳ Sende Option {num}...",
    "tg.draft_msg_sending": "⏳ Sende Nachricht...",
    "tg.draft_react_done": "✅ Reaktion {emoji} bei Nachricht an {target} gesetzt.",
    "tg.draft_opt_done": "✅ Option {num} an {target} gesendet:\n> {text}",
    "tg.draft_msg_done": "✅ Nachricht an {target} gesendet!",
    "tg.draft_opt_fail": (
        "⚠️ **Option {num} konnte nicht an {target} gesendet werden**\n"
        "Grund: `{reason}`\n"
        "Entwurf gespeichert — zum Wiederholen Taste erneut drücken."
    ),
    "tg.draft_msg_fail": (
        "⚠️ **Nachricht konnte nicht an {target} gesendet werden**\n"
        "Grund: `{reason}`\n"
        "Entwurf gespeichert — zum Wiederholen Taste erneut drücken."
    ),
    "tg.draft_unknown_err": "unbekannter MTProto-Fehler",
    "tg.draft_timeout_err": "TIMEOUT: Zeitüberschreitung beim Warten auf MTProto (12s)",
    "tg.draft_cancelled_toast": "Abgebrochen",
    "tg.draft_cancelled_msg": "❌ Versand abgebrochen",
    "tg.draft_already_replied": "✅ Sie haben bereits selbst geantwortet — Entwurf entfernt.",
    "tg.draft_options_header": "📝 **Antwortoptionen für {target}**:",
    "tg.draft_option_block": "\n{badge} **Option {num}:**\n> {text}",
    "tg.draft_option_btn": "{badge} Option {num}: {preview}",
    "tg.draft_btn_send": "✅ Senden",
    "tg.draft_btn_cancel": "❌ Abbrechen",
    "tg.draft_single_header": "📝 **Antwortentwurf für {target}**:\n> {text}",
    "tg.draft_default_target": "Empfänger",

    # --- Chat Selection Menu ---
    "tg.chat_choose": "Aktiven Chat auswählen:",
    "tg.chat_pin_current": "📌 Aktuellen anheften: {title}",
    "tg.chat_btn_pin": "➕ Anheften",
    "tg.chat_btn_unpin": "➖ Lösen",
    "tg.chat_btn_refresh": "🔄 Neu laden",
    "tg.chat_btn_all": "📚 Alle Antigravity-Dialoge (Datenbank)",
    "tg.chat_btn_unpin_item": "❌ Lösen: {name}",
    "tg.chat_btn_back": "◀️ Zurück",
    "tg.chat_btn_prev": "⬅️ Zurück",
    "tg.chat_btn_next": "Weiter ➡️",
    "tg.chat_page": "Seite {cur}/{total}",
    "tg.chat_refreshed": "Liste aktualisiert",
    "tg.chat_unpinned": "Profil gelöst",
    "tg.chat_pinned": "Profil angeheftet",
    "tg.chat_switched_msg": "✅ Aktiver Chat gewechselt zu:\n`{title}`",
    "tg.chat_switched_toast": "Chat gewechselt",

    # --- HITL & Incoming Media ---
    "tg.hitl_default_prompt": "Bestätigung der Aktion erforderlich",
    "tg.hitl_action": "⚙️ **Aktion:** `{action}`\n\n",
    "tg.hitl_request": "🛡️ **Bestätigungsanfrage (Human-in-the-Loop)**\n\n{action_header}📝 **Beschreibung:**\n{prompt}\n\n⏳ _Warte auf Benutzerentscheidung ({timeout}s)..._",
    "tg.hitl_btn_allow": "✅ Erlauben",
    "tg.hitl_btn_deny": "❌ Ablehnen",
    "tg.hitl_verdict_allow": "✅ **Vom Benutzer erlaubt**",
    "tg.hitl_verdict_deny": "❌ **Vom Benutzer abgelehnt**",
    "tg.hitl_resolved": "🛡️ **Bestätigungsanfrage**\n\n{action_header}📝 **Beschreibung:**\n{prompt}\n\n📌 **Entscheidung:** {verdict}",
    "tg.hitl_timeout": "🛡️ **Bestätigungsanfrage**\n\n{action_header}📝 **Beschreibung:**\n{prompt}\n\n⏳ **Status:** ⚠️ _Zeitlimit überschritten ({timeout}s). Aktion abgelehnt._",
    "tg.hitl_toast_allow": "Aktion erlaubt ✅",
    "tg.hitl_toast_deny": "Aktion abgelehnt ❌",
    "tg.hitl_expired": "Anfrage ist nicht mehr aktiv",
    "tg.voice_dl_err": "⚠️ Fehler beim Herunterladen der Sprachnachricht.",
    "tg.voice_recognized": "🎙️ *Erkannt:* {text}",
    "tg.voice_stt_fail": "⚠️ Sprachnachricht konnte nicht erkannt werden.",
    "tg.photo_too_big": "⚠️ Foto überschreitet das 20-MB-Limit und wurde nicht geladen.",
    "tg.photo_dl_err": "⚠️ Fehler beim Herunterladen des Fotos aus Telegram.",
    "tg.video_too_big": "⚠️ Video überschreitet das 20-MB-Limit und wurde nicht geladen.",
    "tg.video_dl_err": "⚠️ Fehler beim Herunterladen des Videos aus Telegram.",
    "tg.doc_too_big": "⚠️ Dokument überschreitet das 20-MB-Limit und wurde nicht geladen.",
    "tg.doc_dl_err": "⚠️ Fehler beim Herunterladen des Dokuments aus Telegram.",
    "tg.watched_no_caption": "[Screenshot / Bild ohne Beschriftung]",
    "tg.watched_notify_group": "🔔 **Eingehende Nachricht in '{chat}' von {sender}**{handle}:\n> {text}",
    "tg.watched_notify_private": "🔔 **Eingehende Nachricht von {sender}**{handle}:\n> {text}",
    "tg.watched_media_multi": "📸 Medien aus '{source}'",
    "tg.watched_media_single": "📸 Screenshot aus '{source}'",
    "tg.media_dir_connected": "✅ **Ordner mit Mediathek verbunden:**\n`{path}`\n\n{listing}",
    "tg.conv_unset_warn": "⚠️ Achtung: Conversation ID ist nicht konfiguriert. Öffnen Sie die Einstellungen.",

    # --- PotPlayer & System Media Remotes ---
    "remote.pot_btn_rw30": "⏪ -30s",
    "remote.pot_btn_play_pause": "⏯️ Play/Pause",
    "remote.pot_btn_ff30": "⏩ +30s",
    "remote.pot_btn_voldn": "🔉 Leiser",
    "remote.pot_btn_volup": "🔊 Lauter",
    "remote.pot_btn_mute": "🔇 Stumm",
    "remote.pot_btn_prev": "⏮️ Zurück",
    "remote.pot_btn_fullscreen": "📺 Vollbild",
    "remote.pot_btn_next": "⏭️ Weiter",
    "remote.pot_btn_launch": "🚀 Player starten",
    "remote.pot_btn_close_player": "🛑 Player schließen",
    "remote.btn_refresh_status": "🔄 Status",
    "remote.btn_hide": "✖️ Ausblenden",
    "remote.btn_to_music": "🎵 Zu Musik wechseln (Spotify/YouTube)",
    "remote.btn_to_cinema": "🎬 Zu Kino wechseln (PotPlayer)",
    "remote.sys_btn_prev": "⏮️ Vorh. Titel",
    "remote.sys_btn_play_pause": "⏯️ Play / Pause",
    "remote.sys_btn_next": "⏭️ Weiter",
    "remote.pot_header": "🎬 **PotPlayer Touch-Fernbedienung**",
    "remote.pot_status_line": "{icon} **Status:** {label}",
    "remote.pot_now_playing": "▶️ **Aktuelle Wiedergabe:**\n`{title}`",
    "remote.pot_controls_hint": "⚡ _Steuern Sie die Wiedergabe mit den Tasten unten:_",
    "remote.pot_closed_status": "⚪ **Status:** _PotPlayer geschlossen_",
    "remote.pot_closed_hint": "Drücken Sie unten auf Starten.",
    "remote.state_playing": "Wiedergabe",
    "remote.state_paused": "Pausiert",
    "remote.state_stopped": "Gestoppt",
    "remote.pot_title_stopped": "Läuft nicht",
    "remote.pot_title_idle": "Wiedergabe / Bereit",
    "remote.sys_header_active": "🎵 **Musik-Fernbedienung ({source})**",
    "remote.sys_source_line": "{icon} **Quelle:** {source}",
    "remote.sys_now_playing": "▶️ **Aktueller Titel:**\n`{track} ({source})`",
    "remote.sys_hint_active": "⚡ _Globale Windows-Mediensteuerung:_",
    "remote.sys_header_idle": "🎵 **Musik-Fernbedienung (Spotify / YouTube / Yandex)**",
    "remote.sys_status_idle": "⚪ **Status:** _Kein aktiver Audioplayer erkannt_",
    "remote.sys_hint_idle": "Die Tasten unten steuern globale Medientasten und Systemlautstärke.",
    "remote.sys_source_fallback": "Windows Systemaudio",
    "remote.sys_switched": "🎛️ Aktiver Player: {source}",
    "remote.sys_btn_fullscreen": "⛶ Vollbild",
    "remote.sys_btn_exit_fullscreen": "↙️ Beenden",
    "remote.sys_cmd_fullscreen": "⛶ Vollbild (F)",
    "remote.sys_cmd_exit_fullscreen": "↙️ Vollbild beendet (Esc)",
    "remote.sys_err_no_browser": "⚠️ Browser-Fenster mit YouTube nicht gefunden",
    "remote.sys_track_idle": "Kein Hintergrund-Player erkannt (Systemlautstärke aktiv)",
    "remote.toast_mode_music": "🎵 Modus: Musik (Spotify / YouTube)",
    "remote.toast_mode_cinema": "🎬 Modus: Kino (PotPlayer)",
    "remote.toast_hidden": "Fernbedienung ausgeblendet",
    "remote.toast_refreshed": "Status aktualisiert",
    "remote.cmd_play_pause": "⏯️ Play / Pause",
    "remote.cmd_stop": "⏹️ Stopp",
    "remote.cmd_prev": "⏮️ Vorh. Folge",
    "remote.cmd_next": "⏭️ Nächste Folge",
    "remote.cmd_rw5": "⏪ Zurück -5s",
    "remote.cmd_ff5": "⏩ Vorwärts +5s",
    "remote.cmd_rw30": "⏪ Zurück -30s",
    "remote.cmd_ff30": "⏩ Vorwärts +30s",
    "remote.cmd_volup": "🔊 Lauter",
    "remote.cmd_voldn": "🔉 Leiser",
    "remote.cmd_mute": "🔇 Ton ein/aus",
    "remote.cmd_audio": "🗣 Tonspur wechseln",
    "remote.cmd_subs": "💬 Untertitel ein/aus",
    "remote.cmd_fullscreen": "⛶ Vollbild",
    "remote.sys_cmd_next": "⏭️ Nächster Titel",
    "remote.sys_cmd_prev": "⏮️ Vorh. Titel",
    "remote.err_not_running": "⚠️ PotPlayer läuft nicht",
    "remote.err_win_only": "⚠️ Nur unter Windows unterstützt",
    "remote.msg_closing": "🛑 PotPlayer wird geschlossen...",
    "remote.err_close_fail": "⚠️ PotPlayer konnte nicht geschlossen werden",
    "remote.err_unknown_cmd": "Unbekannter Befehl: {action}",
    "remote.err_send_cmd": "⚠️ Fehler beim Senden des Befehls",
    "remote.err_file_not_found": "⚠️ Datei nicht gefunden: {name}",
    "remote.err_bad_ext": "⚠️ Nicht unterstützte Dateiendung: {ext}",
    "remote.err_exe_not_found": "⚠️ PotPlayer.exe nicht gefunden",
    "remote.msg_started_file": "▶️ Gestartet: {name}",
    "remote.msg_launching": "🚀 PotPlayer wird gestartet...",
    "remote.err_launch": "Startfehler: {error}",
    "remote.err_key": "⚠️ Fehler beim Senden der Taste: {error}",

    # --- Media Library ---
    "medialib.disabled": "📁 **Mediathek deaktiviert**\n\nAktivieren Sie den Mediathek-Browser in den Einstellungen.",
    "medialib.btn_close": "✖️ Schließen",
    "medialib.btn_close_lib": "✖️ Mediathek schließen",
    "medialib.btn_add": "➕ Ordner hinzufügen",
    "medialib.btn_del": "🗑️ Ordner entfernen",
    "medialib.btn_back": "↩️ Zurück",
    "medialib.btn_root": "📁 Zum Hauptverzeichnis",
    "medialib.btn_up": "📁 Ebene höher",
    "medialib.btn_to_roots": "📁 Zur Ordnerliste",
    "medialib.btn_prev": "⬅️ Zurück",
    "medialib.btn_next": "Weiter ➡️",
    "medialib.no_roots": "📁 **Mediathek**\n\n⚠️ **Keine verfügbaren Videoordner gefunden.**\nGeprüfte Pfade:\n{paths}",
    "medialib.empty_paths": "• _(leer)_",
    "medialib.folder_missing": "📁 **Mediathek**\n\n⚠️ Ordner nicht gefunden oder nicht verfügbar.",
    "medialib.multi_header": "📁 **Mediathek** (Seite {cur}/{total})\nLaufwerk oder Ordner wählen:",
    "medialib.root_header": "📁 **Mediathek** (Seite {cur}/{total})\nOrdner: `{path}`",
    "medialib.sub_header": "📂 **{crumb}** (Seite {cur}/{total})",
    "medialib.empty_dir": "\n\n_(Keine Videodateien oder Unterordner vorhanden)_",
    "medialib.add_title": "➕ **Ordner zur Mediathek hinzufügen**\nWählen Sie unten einen gefundenen Ordner oder senden Sie einen vollständigen Pfad (z. B. `D:\\Movies`).{found}",
    "medialib.add_found": "\n\n💡 **Gefundene Ordner auf Laufwerken:**\n{dirs}",
    "medialib.add_none": "\n\n_(Keine weiteren Videoordner gefunden)_",
    "medialib.items_count": " ({count} Eintr.)",
    "medialib.del_title": "🗑️ **Ordner aus Mediathek entfernen**\n\nTippen Sie auf den Ordner, den Sie trennen möchten:\n{dirs}",
    "medialib.toast_closed": "Mediathek geschlossen",
    "medialib.toast_added": "✅ Hinzugefügt: {name}",
    "medialib.toast_dir_missing": "Ordner nicht gefunden",
    "medialib.toast_removed": "🗑️ Ordner getrennt",
    "medialib.toast_remove_err": "Fehler beim Entfernen",
    "medialib.toast_page": "Seite {page}",
    "medialib.toast_file_missing": "⚠️ Datei nicht gefunden oder unzugänglich",
    "medialib.toast_launch_err": "⚠️ Fehler beim Starten der Datei",

    # --- Auto-Updater ---
    "updater.default_notes": "- Stabilitäts- und Sicherheitsverbesserungen",
    "updater.tg_notify": "🚀 **Update Telegram Most v{version} verfügbar!**\n*Neuerungen:*\n{notes}\n\n🔒 SHA-256-Prüfsumme gegen Release verifiziert.",
    "updater.btn_apply": "⬇️ Aktualisieren",
    "updater.btn_later": "❌ Später erinnern",
    "updater.checking_toast": "Suche auf GitHub nach Updates...",
    "updater.up_to_date_msg": "✅ Sie nutzen bereits die aktuelle Version (**v{version}**).",
    "tray.upd_confirm_title": "Telegram Most Update verfügbar",
    "tray.upd_confirm_body": "Eine neue Version von Telegram Most (v{version}) ist verfügbar.\n\nJetzt herunterladen und installieren?",
    "updater.post_update_ok": "✅ Das Update von Telegram Most auf v{version} wurde erfolgreich abgeschlossen! Die Bridge ist wieder online.",
    "updater.post_update_rollback": "⚠️ Das Update auf v{target} konnte nicht angewendet werden — zurückgesetzt auf v{current}.",
    "updater.not_init": "⚠️ Update-Dienst nicht initialisiert.",
    "updater.later_toast": "Erinnerung für v{version} verschoben.",
    "updater.later_msg": "⏸ Update auf **v{version}** verschoben. Jederzeit über «Status» startbar.",
    "updater.downloading_toast": "Download von v{version} wird gestartet...",
    "updater.downloading_msg": "⏳ **Telegram Most v{version} wird heruntergeladen...**\nSHA-256-Prüfsumme wird verifiziert.",
    "updater.inactive": "⚠️ Update-Dienst ist inaktiv.",
    "updater.no_metadata": "⚠️ Release-Metadaten konnten nicht abgerufen werden.",
    "updater.ready_applying": "✅ Archiv **v{version}** geladen und per SHA-256 verifiziert.\n🔄 Bridge wird gestoppt und Update installiert (5–10s)...",
    "updater.error_msg": "❌ **Update-Fehler:** {error}",

    # --- UserbotWatcher Errors ---
    "watcher.err_offline": "Userbot ist nicht mit MTProto verbunden.",
    "watcher.err_inactive": "Userbot ist nicht aktiv.",
    "watcher.err_rate_limit": "Sendelimit überschritten (TokenBucket Cooldown).",
    "watcher.err_invalid_recipient": "Empfänger '{target}' konnte nicht aufgelöst werden.",
    "watcher.err_self_reaction": "Selbst-gerichtete Reaktion blockiert (Anti-Self-Target).",
    "watcher.err_self_message": "Senden an «Gespeichertes» / eigenes Konto blockiert (Anti-Self-Target).",
    "watcher.err_flood_wait": "Telegram FloodWait-Sperre ({seconds}s).",

    # --- Hermes Agent Backend (v1.5.1+) ---
    "gui.bridge_backend": "Agent-Backend:",
    "gui.hermes_profile": "Hermes-Profil:",
    "cmd.profile": "👤 Hermes-Profil",
    "cmd.model": "🧠 Hermes-Modell",
    "cmd.kb": "⌨️ Tastatur ein-/ausblenden",
    "tg.hermes_new_chat": "Neuer Chat",
    "tg.hermes_new_chat_btn": "➕ Neuer Hermes-Chat",
    "tg.hermes_new_chat_msg": "✨ Neuer Hermes-Chatmodus aktiviert. Ihre nächste Nachricht startet eine neue Sitzung.",
    "tg.hermes_err": "⚠️ Hermes-Fehler: {error}",
    "tg.hermes_profile_btn": "👤 Profil: {profile}",
    "tg.hermes_model_btn": "🧠 Modell",
    "tg.hermes_profile_menu": "👤 **Hermes-Profil wählen**\nAktuelles Profil: `{profile}`\n\nProfil auswählen:",
    "tg.hermes_profile_switched": "✅ Hermes-Profil auf `{profile}` umgeschaltet.\nWählen Sie unten einen Chat dieses Profils:",
    "tg.hermes_model_loading": "⏳ Lade Hermes-Modellkatalog (`{profile}`)...",
    "tg.hermes_model_providers_title": "🧠 **Hermes-Modellkonfiguration ({profile})**\nAktuelles Modell: `{model}`\nAnbieter: `{provider}`\n\nAnbieter wählen:",
    "tg.hermes_model_list_title": "🧠 **Modelle von {provider}** ({profile})\nAktuell: `{model}`\n\nModell wählen:",
    "tg.hermes_model_switched": "✅ Modell für Profil `{profile}` geändert:\n• Anbieter: `{provider}`\n• Modell: `{model}`\n*(Mit Hermes config.yaml synchronisiert)*",
    "tg.hermes_only_cmd": "ℹ️ Dieser Befehl ist nur für Bridges mit Hermes-Backend verfügbar.",
    "tg.watch_antigravity_only": "ℹ️ Die Überwachung privater Chats (/watch) funktioniert nur im Antigravity-Thema.",
    "tg.btn_close": "✖️ Schließen",
    "tg.panel_closed": "✖️ Menü geschlossen.",
    "tg.kb_hide": "🔽 Ausblenden",
    "tg.kb_hidden_msg": "🔽 Untere Tastatur ausgeblendet. Alle Befehle sind im Menü verfügbar oder mit /kb wieder einblendbar.",
    "tg.kb_shown_msg": "⌨️ Untere Tastatur eingeblendet.",
    "tg.btn_toggle_kb_show": "⌨️ Tastatur zeigen",
    "tg.btn_toggle_kb_hide": "🔽 Tastatur ausblenden",
    "tg.status_hermes_block": "• Hermes-Profil: `{profile}`\n• Modell: `{model}` (`{provider}`)\n",
    "tg.status_agent_hermes": "🤖 Hermes (Profil: {profile})",
    "tg.status_agent_antigravity": "⚡ Antigravity",
    "tg.status_model_line": "• Modell: {model} ({provider})\n",
    "tg.chat_choose_scoped": "{agent} — aktiven Chat wählen:",
    "cmd.topics": "🧵 Agenten-Themen (Einzelchat)",
    "tg.btn_topics": "🧵 Agenten-Themen",
    "tg.topics_menu_title": "🧵 **Telegram-Themen (Einzelbot für alle Agenten)**\n{route_info}\n\nJedes Thema führt einen eigenen Verlauf für seinen zugewiesenen Agenten und sein Profil.",
    "tg.topics_auto_btn": "✨ Themen automatisch erstellen (Antigravity + Hermes)",
    "tg.topics_bind_ag_btn": "⚡ Dieses Thema an Antigravity binden",
    "tg.topics_bind_hermes_btn": "🤖 An Hermes binden ({profile})",
    "tg.topics_created_ok": "✅ **Themen im Bot-Chat erstellt:**\n{list}\n\nÖffnen Sie einfach das gewünschte Thema und schreiben Sie dort — Antworten bleiben getrennt.",
    "tg.topics_need_botfather": "⚠️ **Telegram hat die Themenerstellung abgelehnt:** `{error}`\n\nSo aktivieren Sie Themen für diesen Bot:\n1. **@BotFather** öffnen und unten links auf **Open** tippen (BotFather Mini App).\n2. Diesen Bot wählen → **Bot Settings** → **Threaded Mode** aktivieren.\n3. Danach erneut auf Themen erstellen tippen.",
    "tg.topics_bound_ok": "✅ Dieses Thema ist jetzt mit `{target}` verknüpft.",
    "tg.topics_not_in_topic": "ℹ️ Öffnen Sie zuerst ein Thema (oder nutzen Sie die automatische Erstellung).",
    "tg.hermes_working_progress": "⏳ Hermes (`{profile}`) arbeitet noch (Schritte: {steps}, ~{mins} Min.)…",
    "tg.hermes_waiting_extended": "⏳ Hermes (`{profile}`) läuft noch und erstellt die Antwort (~{mins} Min.) — Wartezeit verlängert (+{ext_mins} Min.)…",
    "tg.hermes_request_accepted": "⏳ Anfrage an Hermes (`{profile}`) übergeben, warte auf Antwort…",
}
