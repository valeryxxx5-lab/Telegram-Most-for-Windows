"""English locale (en) for Telegram Most for Windows v1.4.0."""

STRINGS = {
    # --- System Tray ---
    "tray.settings": "⚙️ Settings Panel",
    "tray.restart": "🔄 Restart Telegram Bridge",
    "tray.outbox": "📁 Outbox Folder",
    "tray.logs": "📜 Event Logs",
    "tray.check_updates": "🔄 Check for Updates",
    "tray.language": "🌐 Language",
    "tray.exit": "❌ Exit",
    "tray.init_tooltip": "Telegram Most (Initializing...)",
    "tray.started_title": "Telegram Most Started",
    "tray.started_body": "Application is running in the Windows system tray",
    "tray.no_bridges": "No active bridges",
    "tray.all_active": "All bridges active",
    "tray.status_error_prefix": "Error: ",
    "tray.connecting": "Connecting...",
    "tray.update_notify_title": "Telegram Most — Update",
    "tray.update_notify_body": "New version v{version} is available",
    "tray.up_to_date_body": "You have the latest version installed (v{version})",

    # --- Settings GUI: Window & Tabs & Bottom Bar ---
    "gui.window_title": "Telegram Most v{version} — Settings",
    "gui.save_apply": "💾 Save & Apply",
    "gui.checking": "⏳ Checking...",
    "gui.hide_to_tray": "Minimize to Tray",
    "gui.language_label": "🌐 Language:",
    "gui.tab_settings": " ⚙️ Bridge Settings ",
    "gui.tab_gateway": " 🌐 REST / MCP Gateway ",
    "gui.tab_remote": " 🎛 Remote Control ",
    "gui.tab_medialib": " 📁 Media Library ",
    "gui.tab_logs": " 📜 Logs ",

    # --- Settings GUI: Bridge Settings Tab ---
    "gui.bridge_header": "Telegram Bridge Configuration",
    "gui.bridge_sub": "High-speed bridge between Telegram and your local Antigravity AI session",
    "gui.select_bridge": "Select Telegram Bridge:",
    "gui.btn_add": "➕ Add",
    "gui.btn_del": "🗑️ Delete",
    "gui.token_label": "Telegram Bot Token:",
    "gui.btn_token_help": "❓ How to get a token?",
    "gui.show": "Show",
    "gui.btn_test_token": "🔍 Verify Token",
    "gui.token_checking": "⏳ Checking token via Telegram API...",
    "gui.bridge_enabled": "Bridge enabled",
    "gui.bridge_name": "Bridge Name:",
    "gui.uid_label": "Allowed User ID:",
    "gui.btn_uid_help": "❓ ID Instructions",
    "gui.btn_quick_pair": "🔗 1-Click Pairing",
    "gui.conv_label": "Active Conversation ID (AI Session):",
    "gui.btn_conv_help": "❓ What is AI Session?",
    "gui.btn_conv_list": "🔄 Refresh Chats",
    "gui.btn_conv_latest": "⚡ Latest Chat",
    "gui.conv_hint": "Select a conversation from the list or paste the exact UUID of your Antigravity session",
    "gui.options_group": " Application Options ",
    "gui.opt_autostart": "Start automatically with Windows (Autostart)",
    "gui.opt_minimized": "Start minimized to the system tray",
    "gui.opt_voice": "Enable voice replies synthesis (TTS)",
    "gui.opt_remote_hint": "🎛 Remote Control & Media Library: available in Telegram via buttons or /remote, /movies",
    "gui.upd_group": " 🔄 Software Updates (GitHub Releases) ",
    "gui.upd_auto_check": "Automatically check for updates (every 24 hours)",
    "gui.upd_check_now": "🔍 Check Now",
    "gui.upd_status_idle": "Status: click «Check Now»",
    "gui.upd_status_checking": "⏳ Checking GitHub for updates...",
    "gui.upd_status_found": "🚀 Found version v{version}!",
    "gui.upd_status_latest": "✅ You are running the latest version",
    "gui.upd_status_inactive": "⚠️ Update service is inactive",
    "gui.upd_status_error": "⚠️ Error: {error}",
    "gui.upd_install_now": "⬇️ Install v{version}",
    "gui.upd_downloading": "⏳ Downloading v{version} ({pct}%)...",
    "gui.upd_applying": "🔄 Installing v{version} & restarting...",

    # --- Settings GUI: Gateway Tab ---
    "gui.gw_header": "Local REST Gateway & MCP Proxy",
    "gui.gw_sub": "High-speed alternative to Outbox files: instant message dispatch, token streaming, and long-polling.",
    "gui.gw_note_title": "💡 No manual configuration needed on this tab!",
    "gui.gw_btn_help": "❓ Detailed Help",
    "gui.gw_note_body": (
        "The REST & MCP gateway runs locally on your machine only (127.0.0.1).\n"
        "A Bearer Token is generated automatically to protect the local port from\n"
        "unauthorized access. No manual user edits are required here."
    ),
    "gui.gw_status_group": " Gateway Status ",
    "gui.gw_server_status": "Server Status:",
    "gui.gw_server_active": "  🟢 ACTIVE (127.0.0.1)",
    "gui.gw_port_info": "Listening Port: {port}  |  Binding: Loopback Only (DNS Rebinding Protected)",
    "gui.gw_token_group": " Gateway Authorization Key (Bearer Token) ",
    "gui.gw_copy_token": "📋 Copy Token",
    "gui.gw_token_copied_title": "REST / MCP Gateway",
    "gui.gw_token_copied_msg": "Bearer Token copied to clipboard!",
    "gui.gw_mcp_group": " Model Context Protocol (MCP Server) ",
    "gui.gw_stdio_cmd": "STDIO Command:",
    "gui.gw_copy_mcp": "📋 Copy JSON Config",
    "gui.gw_mcp_copied_title": "MCP Proxy",
    "gui.gw_mcp_copied_msg": "MCP config copied to clipboard!\nPaste it into your AI assistant's mcp_config.json.",
    "gui.gw_endpoints_group": " Available REST Endpoints ",
    "gui.gw_ep_outbox": "Dispatch text messages and media",
    "gui.gw_ep_stream": "Real-time token streaming",
    "gui.gw_ep_wait": "Inbound message long-polling",
    "gui.gw_ep_health": "Gateway health & liveness check",

    # --- Settings GUI: Remote Tab ---
    "gui.rem_header": "🎛 Universal Media Remote",
    "gui.rem_sub": "Dual-mode control: Daum PotPlayer video player and system audio players (Spotify, YouTube, Yandex Music).",
    "gui.rem_pot_group": " 🎬 Daum PotPlayer (Cinema Mode) ",
    "gui.rem_status": "Status:",
    "gui.rem_checking": "  Checking...",
    "gui.rem_file": "File:",
    "gui.rem_pot_running": "  🟢 PotPlayer is running",
    "gui.rem_pot_active_empty": "Active (no file opened)",
    "gui.rem_pot_stopped": "  ⚪ PotPlayer is not running",
    "gui.rem_pot_off": " Player closed",
    "gui.rem_pot_launch_ok": "🚀 PotPlayer launch command sent!",
    "gui.rem_pot_launch_fail": "Failed to launch: {error}",
    "gui.rem_launch": "🚀 Launch Player",
    "gui.rem_close_player": "🛑 Close Player",
    "gui.rem_rw30": "⏪ -30 sec",
    "gui.rem_play_pause": "⏯️ Play / Pause",
    "gui.rem_ff30": "⏩ +30 sec",
    "gui.rem_voldn": "🔉 Vol -",
    "gui.rem_mute": "🔇 Mute",
    "gui.rem_volup": "🔊 Vol +",
    "gui.rem_prev_ep": "⏮️ Prev Episode",
    "gui.rem_fullscreen": "📺 Fullscreen",
    "gui.rem_next_ep": "⏭️ Next Episode",
    "gui.rem_sys_group": " 🎵 System Music (Spotify / YouTube / Yandex Music) ",
    "gui.rem_bg_player": "Background Player:",
    "gui.rem_sys_none": "  ⚪ No players detected (keys work globally)",
    "gui.rem_prev_track": "⏮️ Prev Track",
    "gui.rem_next_track": "⏭️ Next Track",
    "gui.rem_tg_group": " Telegram Integration ",
    "gui.rem_tg_hint": "Control from your phone:",
    "gui.rem_btn_send_cinema": "🎬 Open Cinema Remote in Telegram",
    "gui.rem_btn_send_music": "🎵 Open Music Remote in Telegram",
    "gui.rem_btn_refresh": "🔄 Refresh Status",
    "gui.rem_tg_kb_updated": "📱 Keyboard & remote updated!",
    "gui.rem_tg_sent": "Remote control sent to your Telegram!",
    "gui.rem_tg_send_err": "Failed to send remote: {error}",

    # --- Settings GUI: Media Library Tab ---
    "gui.ml_header": "📁 Media Library (Movies & Series)",
    "gui.ml_sub": "Folders scanned for local video files. Supports 1-click playback via Telegram (/movies).",
    "gui.ml_dirs_group": " Connected Media Folders ",
    "gui.ml_btn_add": "➕ Add Folder...",
    "gui.ml_btn_remove": "🗑️ Remove Folder",
    "gui.ml_btn_reset": "🔄 Reset Defaults",
    "gui.ml_choose_dir": "Select Movies / Series Folder",
    "gui.ml_opts_group": " Playback Options ",
    "gui.ml_opt_fullscreen": "Open video in fullscreen when launched from Telegram",
    "gui.ml_tg_open_label": "Open Media Library on phone:",
    "gui.ml_btn_open_tg": "📱 Open Media Library in Telegram",
    "gui.ml_not_init": "Media Library service is not initialized in the active bridge!",
    "gui.ml_kb_updated": "📱 Reply keyboard updated! The «📁 Media Library» button is ready.",
    "gui.ml_sent_tg": "Media Library explorer sent to Telegram!",
    "gui.ml_send_err": "Failed to send Media Library: {error}",

    # --- Settings GUI: Logs Tab ---
    "gui.logs_clear": "🗑️ Clear",
    "gui.logs_export": "💾 Export to TXT",
    "gui.logs_folder": "📁 Logs Folder",
    "gui.logs_export_title": "Export",
    "gui.logs_export_msg": "Logs exported successfully to:\n{path}",

    # --- Settings GUI: Dialogs, Bridges & Validation ---
    "gui.bridge_add_title": "New Telegram Bridge",
    "gui.bridge_add_prompt": "Enter a name for the new bot (e.g. 'Work Jarvis'):",
    "gui.bridge_del_warn_last": "Cannot delete the last remaining bridge!",
    "gui.bridge_del_confirm_title": "Delete",
    "gui.bridge_del_confirm_msg": "Delete the selected bridge?",
    "gui.btn_close": "Close",
    "gui.btn_ok": "Got it",
    "gui.help_uid_title": "What is Telegram ID and how to find it",
    "gui.help_uid_action": "⚡ 1-Click Pairing",
    "gui.help_uid_body": (
        "What is Allowed User ID (Telegram ID)?\n\n"
        "It is the unique numeric identifier of your personal Telegram account "
        "(e.g. 123456789).\n"
        "It is required for SECURITY so that the bot responds ONLY to you "
        "and ignores commands from anyone else.\n\n"
        "How to set your ID (2 easy ways):\n\n"
        "1. Easiest way (1-click):\n"
        "   Click '⚡ 1-Click Pairing' below or next to the input field.\n"
        "   The pairing command will be copied to your clipboard. Send it to your bot "
        "in Telegram and your ID will be linked automatically!\n\n"
        "2. Via a helper bot:\n"
        "   Open @userinfobot or @getmyid_bot in Telegram and press /start.\n"
        "   Copy the numeric ID it returns into this field."
    ),
    "gui.help_token_title": "How to get a Telegram Bot Token",
    "gui.help_token_action": "🚀 Open @BotFather",
    "gui.help_token_body": (
        "How to get a Telegram Bot Token (in 1 minute):\n\n"
        "1. Open the official @BotFather bot in Telegram\n"
        "   (click 'Open @BotFather' below).\n\n"
        "2. Send the /newbot command.\n\n"
        "3. Choose a display name for your bot (e.g. My Assistant).\n\n"
        "4. Choose a username ending in 'bot'\n"
        "   (e.g. my_jarvis_helper_bot).\n\n"
        "5. BotFather will reply with an API token looking like:\n"
        "   7123456789:AAHAbc123xyz...\n\n"
        "6. Copy that token and paste it into the 'Telegram Bot Token' field."
    ),
    "gui.help_conv_title": "What is AI Session (Conversation ID)",
    "gui.help_conv_action": "⚡ Find Latest Chat",
    "gui.help_conv_body": (
        "What is Active Conversation ID (AI Session)?\n\n"
        "It is the specific chat/workspace in Google Antigravity (Jarvis IDE)\n"
        "connected to your Telegram bot. Any command you send in Telegram\n"
        "is routed directly into this AI conversation.\n\n"
        "You DO NOT need to copy long UUIDs manually:\n\n"
        "• '⚡ Latest Chat' automatically locates and binds your most recent\n"
        "  active AI conversation in 1 click.\n\n"
        "• '🔄 Refresh Chats' loads all open project chats into the dropdown list\n"
        "  so you can simply pick one with your mouse."
    ),
    "gui.help_gw_title": "REST Gateway & Bearer Token Help",
    "gui.help_gw_body": (
        "What are the REST / MCP Gateway and Bearer Token?\n\n"
        "1. REST / MCP Gateway is an internal server running ONLY locally on your\n"
        "   computer (127.0.0.1). It lets scripts and external agents send messages\n"
        "   to Telegram with zero delay.\n\n"
        "2. Bearer Token is an auto-generated security key. Any external local\n"
        "   script calling the gateway must present this token.\n\n"
        "IMPORTANT:\n"
        "Normal users do NOT need to configure anything on this tab — everything\n"
        "starts and rotates automatically."
    ),
    "gui.quick_pair_title": "1-Click Pairing",
    "gui.quick_pair_body": (
        "Quick-pairing command generated and copied to clipboard!\n\n"
        "Send it to your bot in Telegram:\n{cmd}\n\n"
        "Once sent, your Allowed User ID will be linked automatically.\n"
        "(One-time token, valid for 120 seconds)"
    ),
    "gui.conv_pick_title": "Select Chat",
    "gui.conv_pick_found": "Selected the most recent conversation:\n\n{latest}\n\nField updated.",
    "gui.conv_pick_empty": "No active sessions found in brain. Make sure the AI core is running.",
    "gui.err_title": "Error",
    "gui.err_uid_int": "Allowed User ID must be an integer.",
    "gui.err_token_validation": "Token validation error:\n{errors}",
    "gui.save_ok_title": "Settings Saved",
    "gui.save_ok_msg": "Settings saved successfully. Restarting bridge.",
    "gui.warn_no_bridge": "Telegram bridge is not active!",
    "gui.warn_no_uid": "Allowed User ID is not set in settings!",
    "gui.ctx_copy": "Copy",
    "gui.ctx_paste": "Paste",
    "gui.ctx_cut": "Cut",
    "gui.ctx_select_all": "Select All",

    # --- Telegram Slash Commands (/setMyCommands) ---
    "cmd.remote": "🎛 Universal Remote (Cinema ⟷ Music)",
    "cmd.music": "🎵 Music Remote (Spotify / YouTube / Yandex)",
    "cmd.movies": "📁 Media Library Explorer (Movies & Series)",
    "cmd.media": "📂 Open Media Library",
    "cmd.watch": "👁️ Personal Chat Monitoring",
    "cmd.chat": "🔀 Switch Conversation / Project",
    "cmd.status": "📊 Bridge Status & Diagnostics",
    "cmd.update": "🔄 Check for application updates",
    "cmd.lang": "🌐 Switch Language (RU/EN/DE/UK/ZH/ES)",
    "cmd.start": "🚀 Main Menu & Welcome",

    # --- Telegram UI: Keyboards, Commands, Prompts & Alerts ---
    "tg.kb_dialog": "💬 Chat: {title} ▾",
    "tg.kb_status": "📊 Status",
    "tg.kb_remote": "🎬 PotPlayer Remote",
    "tg.kb_media": "📁 Media Library",
    "tg.kb_lang": "🌐 Language",
    "tg.lang_menu_title": "🌐 **Select Interface Language (Telegram & Windows):**\nCurrent language: **{current}**\n\nChoose your preferred language below:",
    "tg.lang_changed_toast": "Language changed: {lang_name}",
    "tg.lang_changed_msg": "✅ Language switched to **{lang_name}**.\nTelegram commands, keyboard, and desktop app interface have been updated.",
    "tg.btn_lang": "🌐 Language ({code})",

    "tg.welcome": (
        "🤖 **Telegram Most for Windows v{version}** ({bridge_name})\n\n"
        "• User: `{user_id}` (authorized)\n"
        "• Bridge Status: `{status}`\n"
        "• Session UUID: `{session_id}`\n"
        "• Interface Language: `{lang_name}`"
    ),
    "tg.session_autodiscover": "Auto-discover",
    "tg.session_unset": "Not set",
    "tg.status_text": (
        "📊 Telegram Most Diagnostics v{version}\n"
        "• Agent: {agent}\n"
        "• Chat: {chat_title}\n"
        "{model_line}"
        "──────────\n"
        "• Connection Status: {status}\n"
        "• Session UUID: {session_id}\n"
        "• REST/MCP Gateway: 127.0.0.1:{port} (Active)\n"
        "• Voice Replies: {voice_state}\n"
        "• Interface Language: {lang_name}\n"
        "• Outbox Queue: {outbox_dir}\n"
    ),
    "tg.voice_on": "Enabled",
    "tg.voice_off": "Disabled",
    "tg.btn_check_updates": "🔄 Check for Updates",
    "tg.unauthorized_action": "Action denied: unauthorized chat",

    "tg.pair_success": "✅ Pairing Successful!\nYour Telegram ID (`{user_id}`) is now linked to **{bridge_name}**.\nYou can now control your AI assistant directly from here.",
    "tg.pair_already": "ℹ️ Your Telegram ID (`{user_id}`) is already authorized.",
    "tg.pair_invalid": "❌ Invalid or expired pairing token (valid for 120s). Generate a new one in PC settings.",
    "tg.status_connecting": "Starting services...",
    "tg.status_stopped": "Service stopped.",
    "tg.status_wait_pair": "Waiting for /start pair_<token> command...",

    # --- Watch Menu & Flow ---
    "tg.watch_menu_title": "Chat Monitoring Menu:",
    "tg.watch_choose_delete": "Select a chat to remove:",
    "tg.watch_prompt_input": "➕ Send `@username` or `Group Name, word1, word2`:",
    "tg.watch_prompt_full": (
        "➕ **Add Chat to Monitoring**\n\n"
        "Reply with a message:\n"
        "• `@username` (for a personal contact or channel)\n"
        "• Or `Group Name, keyword1, keyword2` (with filter keywords)\n\n"
        "*Examples:*\n"
        "• `@durov`\n"
        "• `Logistics, loading, contract, warehouse`\n\n"
        "Press the button below to cancel:"
    ),
    "tg.watch_await_input_toast": "Waiting for input...",
    "tg.watch_btn_cancel": "◀️ Cancel",
    "tg.watch_btn_back": "◀️ Back to Menu",
    "tg.watch_btn_add": "➕ Add Chat",
    "tg.watch_btn_del": "➖ Remove Chat",
    "tg.watch_btn_refresh": "🔄 Refresh",
    "tg.watch_btn_remove_item": "❌ Remove: {name}",
    "tg.watch_kw_hint": " (grep: {count} kw.)",
    "tg.watch_kw_line": "\nKeyword filter: `{keywords}`",
    "tg.watch_added_linked": "✅ Chat **{name}** added and linked to contact:\n**{full_name}**{user_hint} (ID: `{chat_id}`){kw_text}",
    "tg.watch_multi_match": "🔍 Multiple contacts matched «{name}». Select one:",
    "tg.watch_added_pending": "✅ Chat **{name}** added to monitoring!{kw_text}\nℹ️ *Not found in top dialogs — ID will be linked automatically on the first message.*",
    "tg.watch_removed": "🗑️ Chat **{name}** removed from monitoring.",
    "tg.watch_not_found": "❌ Chat '{name}' not found.",
    "tg.watch_toggled_ok": "Status updated",
    "tg.watch_toggled_err": "Error",
    "tg.watch_del_toast": "Select a chat to remove",
    "tg.watch_back_toast": "Main Menu",
    "tg.watch_rm_toast": "Chat removed",
    "tg.watch_ref_toast": "Refreshed",
    "tg.watch_picked_toast": "Contact selected!",
    "tg.watch_picked_msg": "✅ Chat **{name}** linked successfully to:\n**{full_name}**{user_hint} (ID: `{chat_id}`)",
    "tg.watch_choice_expired": "Selection expired or not found",

    # --- Drafts & Responses (W1/W2) ---
    "tg.draft_bad_btn_format": "Invalid button format",
    "tg.draft_bad_idx": "Invalid option index",
    "tg.draft_not_found": "Draft not found or already sent",
    "tg.draft_in_flight": "⏳ Already sending, please wait...",
    "tg.draft_opt_not_found": "Option not found",
    "tg.draft_watcher_inactive": "Error: Watcher is not active",
    "tg.draft_self_target_toast": "🛑 Blocked: invalid recipient",
    "tg.draft_self_target_msg": "🛑 **Send blocked (Anti-Self-Target):** recipient is missing or matches the owner account. Draft preserved.",
    "tg.draft_react_sending": "⏳ Setting reaction {emoji}...",
    "tg.draft_opt_sending": "⏳ Sending option {num}...",
    "tg.draft_msg_sending": "⏳ Sending message...",
    "tg.draft_react_done": "✅ Reaction {emoji} set on message for {target}.",
    "tg.draft_opt_done": "✅ Option {num} sent to {target}:\n> {text}",
    "tg.draft_msg_done": "✅ Message sent to {target}!",
    "tg.draft_opt_fail": (
        "⚠️ **Failed to send option {num} ({target})**\n"
        "Reason: `{reason}`\n"
        "Draft preserved — click the button again to retry."
    ),
    "tg.draft_msg_fail": (
        "⚠️ **Failed to send message ({target})**\n"
        "Reason: `{reason}`\n"
        "Draft preserved — click the button again to retry."
    ),
    "tg.draft_unknown_err": "unknown MTProto error",
    "tg.draft_timeout_err": "TIMEOUT: MTProto response timed out (12s)",
    "tg.draft_cancelled_toast": "Cancelled",
    "tg.draft_cancelled_msg": "❌ Sending cancelled",
    "tg.draft_already_replied": "✅ You already replied manually — draft dismissed.",
    "tg.draft_options_header": "📝 **Reply options for {target}**:",
    "tg.draft_option_block": "\n{badge} **Option {num}:**\n> {text}",
    "tg.draft_option_btn": "{badge} Option {num}: {preview}",
    "tg.draft_btn_send": "✅ Send",
    "tg.draft_btn_cancel": "❌ Cancel",
    "tg.draft_single_header": "📝 **Prepared reply for {target}**:\n> {text}",
    "tg.draft_default_target": "recipient",

    # --- Chat Selection Menu ---
    "tg.chat_choose": "Select active conversation:",
    "tg.chat_pin_current": "📌 Pin current: {title}",
    "tg.chat_btn_pin": "➕ Pin",
    "tg.chat_btn_unpin": "➖ Unpin",
    "tg.chat_btn_refresh": "🔄 Refresh",
    "tg.chat_btn_all": "📚 All Antigravity Chats (from DB)",
    "tg.chat_btn_unpin_item": "❌ Unpin: {name}",
    "tg.chat_btn_back": "◀️ Back",
    "tg.chat_btn_prev": "⬅️ Prev",
    "tg.chat_btn_next": "Next ➡️",
    "tg.chat_page": "Page {cur}/{total}",
    "tg.chat_refreshed": "List refreshed",
    "tg.chat_unpinned": "Profile unpinned",
    "tg.chat_pinned": "Profile pinned",
    "tg.chat_switched_msg": "✅ Active conversation switched to:\n`{title}`",
    "tg.chat_switched_toast": "Chat switched",

    # --- HITL & Incoming Media ---
    "tg.hitl_default_prompt": "Action confirmation required",
    "tg.hitl_action": "⚙️ **Action:** `{action}`\n\n",
    "tg.hitl_request": "🛡️ **Action Confirmation Request (Human-in-the-Loop)**\n\n{action_header}📝 **Description:**\n{prompt}\n\n⏳ _Waiting for user decision ({timeout}s)..._",
    "tg.hitl_btn_allow": "✅ Allow",
    "tg.hitl_btn_deny": "❌ Deny",
    "tg.hitl_verdict_allow": "✅ **Approved by user**",
    "tg.hitl_verdict_deny": "❌ **Denied by user**",
    "tg.hitl_resolved": "🛡️ **Action Confirmation Request**\n\n{action_header}📝 **Description:**\n{prompt}\n\n📌 **Verdict:** {verdict}",
    "tg.hitl_timeout": "🛡️ **Action Confirmation Request**\n\n{action_header}📝 **Description:**\n{prompt}\n\n⏳ **Status:** ⚠️ _Confirmation timed out ({timeout}s). Action denied._",
    "tg.hitl_toast_allow": "Action allowed ✅",
    "tg.hitl_toast_deny": "Action denied ❌",
    "tg.hitl_expired": "Request is no longer active",
    "tg.voice_dl_err": "⚠️ Failed to download voice message.",
    "tg.voice_recognized": "🎙️ *Transcribed:* {text}",
    "tg.voice_stt_fail": "⚠️ Could not transcribe voice note.",
    "tg.photo_too_big": "⚠️ Photo exceeds 20 MB limit and was not downloaded.",
    "tg.photo_dl_err": "⚠️ Error downloading photo from Telegram.",
    "tg.video_too_big": "⚠️ Video exceeds 20 MB limit and was not downloaded.",
    "tg.video_dl_err": "⚠️ Error downloading video from Telegram.",
    "tg.doc_too_big": "⚠️ Document exceeds 20 MB limit and was not downloaded.",
    "tg.doc_dl_err": "⚠️ Error downloading document from Telegram.",
    "tg.watched_no_caption": "[Screenshot / image without caption]",
    "tg.watched_notify_group": "🔔 **Incoming message in '{chat}' from {sender}**{handle}:\n> {text}",
    "tg.watched_notify_private": "🔔 **Incoming message from {sender}**{handle}:\n> {text}",
    "tg.watched_media_multi": "📸 Media from '{source}'",
    "tg.watched_media_single": "📸 Screenshot from '{source}'",
    "tg.media_dir_connected": "✅ **Folder connected to Media Library:**\n`{path}`\n\n{listing}",
    "tg.conv_unset_warn": "⚠️ Warning: Conversation ID is not configured. Open Settings to select an active session.",

    # --- PotPlayer & System Media Remotes ---
    "remote.pot_btn_rw30": "⏪ -30s",
    "remote.pot_btn_play_pause": "⏯️ Play/Pause",
    "remote.pot_btn_ff30": "⏩ +30s",
    "remote.pot_btn_voldn": "🔉 Vol -",
    "remote.pot_btn_volup": "🔊 Vol +",
    "remote.pot_btn_mute": "🔇 Mute",
    "remote.pot_btn_prev": "⏮️ Prev",
    "remote.pot_btn_fullscreen": "📺 Fullscreen",
    "remote.pot_btn_next": "⏭️ Next",
    "remote.pot_btn_launch": "🚀 Launch Player",
    "remote.pot_btn_close_player": "🛑 Close Player",
    "remote.btn_refresh_status": "🔄 Refresh Status",
    "remote.btn_hide": "✖️ Hide Remote",
    "remote.btn_to_music": "🎵 Switch to Music (Spotify/YouTube)",
    "remote.btn_to_cinema": "🎬 Switch to Cinema (PotPlayer)",
    "remote.sys_btn_prev": "⏮️ Prev Track",
    "remote.sys_btn_play_pause": "⏯️ Play / Pause",
    "remote.sys_btn_next": "⏭️ Next Track",
    "remote.pot_header": "🎬 **PotPlayer Touch Remote**",
    "remote.pot_status_line": "{icon} **Status:** {label}",
    "remote.pot_now_playing": "▶️ **Now Playing:**\n`{title}`",
    "remote.pot_controls_hint": "⚡ _Control playback with the buttons below:_",
    "remote.pot_closed_status": "⚪ **Status:** _PotPlayer is closed_",
    "remote.pot_closed_hint": "Click the button below to launch the player.",
    "remote.state_playing": "Playing",
    "remote.state_paused": "Paused",
    "remote.state_stopped": "Stopped",
    "remote.pot_title_stopped": "Not running",
    "remote.pot_title_idle": "Playing / Idle",
    "remote.sys_header_active": "🎵 **Music Remote ({source})**",
    "remote.sys_source_line": "{icon} **Source:** {source}",
    "remote.sys_now_playing": "▶️ **Now Playing:**\n`{track} ({source})`",
    "remote.sys_hint_active": "⚡ _Global Windows media controls:_",
    "remote.sys_header_idle": "🎵 **Music Remote (Spotify / YouTube / Yandex)**",
    "remote.sys_status_idle": "⚪ **Status:** _No active audio player detected_",
    "remote.sys_hint_idle": "Buttons below control global media keys and Windows system volume.",
    "remote.sys_source_fallback": "Windows System Audio",
    "remote.sys_switched": "🎛️ Active player: {source}",
    "remote.sys_btn_fullscreen": "⛶ Fullscreen",
    "remote.sys_btn_exit_fullscreen": "↙️ Exit Fullscreen",
    "remote.sys_cmd_fullscreen": "⛶ Fullscreen (F)",
    "remote.sys_cmd_exit_fullscreen": "↙️ Exit Fullscreen (Esc)",
    "remote.sys_err_no_browser": "⚠️ Browser window with YouTube not found",
    "remote.sys_track_idle": "No background player detected (buttons control system audio)",
    "remote.toast_mode_music": "🎵 Mode: Music (Spotify / YouTube)",
    "remote.toast_mode_cinema": "🎬 Mode: Cinema (PotPlayer)",
    "remote.toast_hidden": "Remote hidden",
    "remote.toast_refreshed": "Status refreshed",
    "remote.cmd_play_pause": "⏯️ Play / Pause",
    "remote.cmd_stop": "⏹️ Stop",
    "remote.cmd_prev": "⏮️ Prev Episode",
    "remote.cmd_next": "⏭️ Next Episode",
    "remote.cmd_rw5": "⏪ Rewind -5s",
    "remote.cmd_ff5": "⏩ Forward +5s",
    "remote.cmd_rw30": "⏪ Rewind -30s",
    "remote.cmd_ff30": "⏩ Forward +30s",
    "remote.cmd_volup": "🔊 Volume Up",
    "remote.cmd_voldn": "🔉 Volume Down",
    "remote.cmd_mute": "🔇 Mute / Unmute",
    "remote.cmd_audio": "🗣 Switch Audio Track",
    "remote.cmd_subs": "💬 Subtitles On/Off",
    "remote.cmd_fullscreen": "⛶ Fullscreen",
    "remote.sys_cmd_next": "⏭️ Next Track",
    "remote.sys_cmd_prev": "⏮️ Prev Track",
    "remote.err_not_running": "⚠️ PotPlayer is not running",
    "remote.err_win_only": "⚠️ Supported on Windows only",
    "remote.msg_closing": "🛑 Closing PotPlayer...",
    "remote.err_close_fail": "⚠️ Failed to close PotPlayer",
    "remote.err_unknown_cmd": "Unknown command: {action}",
    "remote.err_send_cmd": "⚠️ Error sending command",
    "remote.err_file_not_found": "⚠️ File not found: {name}",
    "remote.err_bad_ext": "⚠️ Unsupported file extension: {ext}",
    "remote.err_exe_not_found": "⚠️ PotPlayer.exe not found",
    "remote.msg_started_file": "▶️ Started: {name}",
    "remote.msg_launching": "🚀 Launching PotPlayer...",
    "remote.err_launch": "Launch error: {error}",
    "remote.err_key": "⚠️ Error sending media key: {error}",

    # --- Media Library ---
    "medialib.disabled": "📁 **Media Library Disabled**\n\nEnable the Media Library browser in application settings.",
    "medialib.btn_close": "✖️ Close",
    "medialib.btn_close_lib": "✖️ Close Library",
    "medialib.btn_add": "➕ Add Folder",
    "medialib.btn_del": "🗑️ Remove Folder",
    "medialib.btn_back": "↩️ Back to Library",
    "medialib.btn_root": "📁 Library Root",
    "medialib.btn_up": "📁 Up One Level",
    "medialib.btn_to_roots": "📁 To Folders List",
    "medialib.btn_prev": "⬅️ Prev",
    "medialib.btn_next": "Next ➡️",
    "medialib.no_roots": "📁 **Media Library**\n\n⚠️ **No accessible video folders found.**\nChecked paths:\n{paths}",
    "medialib.empty_paths": "• _(empty)_",
    "medialib.folder_missing": "📁 **Media Library**\n\n⚠️ Folder not found or inaccessible.",
    "medialib.multi_header": "📁 **Media Library** (Page {cur}/{total})\nSelect a drive or folder:",
    "medialib.root_header": "📁 **Media Library** (Page {cur}/{total})\nFolder: `{path}`",
    "medialib.sub_header": "📂 **{crumb}** (Page {cur}/{total})",
    "medialib.empty_dir": "\n\n_(No video files or subfolders in this directory)_",
    "medialib.add_title": "➕ **Add Folder to Media Library**\nTap a discovered folder below or send a full path directly in chat (e.g. `D:\\Movies` or `C:\\Media`).{found}",
    "medialib.add_found": "\n\n💡 **Discovered folders on drives:**\n{dirs}",
    "medialib.add_none": "\n\n_(No additional movie folders discovered on drives)_",
    "medialib.items_count": " ({count} items)",
    "medialib.del_title": "🗑️ **Remove Folder from Media Library**\n\nTap the folder you want to disconnect:\n{dirs}",
    "medialib.toast_closed": "Media Library closed",
    "medialib.toast_added": "✅ Added: {name}",
    "medialib.toast_dir_missing": "Folder not found",
    "medialib.toast_removed": "🗑️ Folder removed",
    "medialib.toast_remove_err": "Error removing folder",
    "medialib.toast_page": "Page {page}",
    "medialib.toast_file_missing": "⚠️ File not found or inaccessible",
    "medialib.toast_launch_err": "⚠️ Error launching file",

    # --- Auto-Updater ---
    "updater.default_notes": "- Stability and security improvements",
    "updater.tg_notify": "🚀 **Telegram Most v{version} Update Available!**\n*What's new:*\n{notes}\n\n🔒 SHA-256 checksum verified against release.",
    "updater.btn_apply": "⬇️ Download & Update",
    "updater.btn_later": "❌ Remind Me Later",
    "updater.checking_toast": "Checking GitHub for updates...",
    "updater.up_to_date_msg": "✅ You already have the latest version (**v{version}**).",
    "tray.upd_confirm_title": "Telegram Most Update Available",
    "tray.upd_confirm_body": "A new version of Telegram Most (v{version}) is available.\n\nDownload and install it now?",
    "updater.post_update_ok": "✅ Telegram Most update to v{version} completed successfully! The bridge is back online.",
    "updater.post_update_rollback": "⚠️ Update to v{target} did not succeed — rolled back to v{current}.",
    "updater.not_init": "⚠️ Update service is not initialized.",
    "updater.later_toast": "Reminder for v{version} postponed.",
    "updater.later_msg": "⏸ Update to **v{version}** postponed. You can start it anytime from the «Status» menu.",
    "updater.downloading_toast": "Starting download of v{version}...",
    "updater.downloading_msg": "⏳ **Downloading Telegram Most v{version}...**\nVerifying SHA-256 checksum.",
    "updater.inactive": "⚠️ Update service is inactive.",
    "updater.no_metadata": "⚠️ Could not retrieve release metadata.",
    "updater.ready_applying": "✅ Archive **v{version}** downloaded and SHA-256 verified.\n🔄 Stopping bridge gracefully and applying update (5–10s)...",
    "updater.error_msg": "❌ **Update error:** {error}",

    # --- UserbotWatcher Errors ---
    "watcher.err_offline": "Userbot is not connected to MTProto.",
    "watcher.err_inactive": "Userbot is not active.",
    "watcher.err_rate_limit": "Rate limit exceeded (TokenBucket cooldown).",
    "watcher.err_invalid_recipient": "Could not resolve recipient '{target}'.",
    "watcher.err_self_reaction": "Blocked self-targeted reaction attempt (Anti-Self-Target).",
    "watcher.err_self_message": "Blocked sending to Saved Messages / owner (Anti-Self-Target).",
    "watcher.err_flood_wait": "Telegram FloodWait restriction ({seconds}s).",

    # --- Hermes Agent Backend (v1.5.1+) ---
    "gui.bridge_backend": "Agent Backend:",
    "gui.hermes_profile": "Hermes Profile:",
    "cmd.profile": "👤 Hermes Profile",
    "cmd.model": "🧠 Hermes Model",
    "cmd.kb": "⌨️ Show/Hide Keyboard",
    "tg.hermes_new_chat": "New Chat",
    "tg.hermes_new_chat_btn": "➕ New Hermes Chat",
    "tg.hermes_new_chat_msg": "✨ New Hermes chat mode enabled. Your next message will start a fresh session.",
    "tg.hermes_err": "⚠️ Hermes error: {error}",
    "tg.hermes_profile_btn": "👤 Profile: {profile}",
    "tg.hermes_model_btn": "🧠 Model",
    "tg.hermes_profile_menu": "👤 **Select Hermes Profile**\nCurrent profile: `{profile}`\n\nChoose a profile:",
    "tg.hermes_profile_switched": "✅ Switched Hermes profile to `{profile}`.\nSelect a chat from this profile below:",
    "tg.hermes_model_loading": "⏳ Loading Hermes model catalog (`{profile}`)...",
    "tg.hermes_model_providers_title": "🧠 **Hermes Model Settings ({profile})**\nCurrent model: `{model}`\nProvider: `{provider}`\n\nSelect a provider:",
    "tg.hermes_model_list_title": "🧠 **Models for {provider}** ({profile})\nCurrent: `{model}`\n\nSelect a model:",
    "tg.hermes_model_switched": "✅ Updated model for profile `{profile}`:\n• Provider: `{provider}`\n• Model: `{model}`\n*(Synced with Hermes config.yaml)*",
    "tg.hermes_only_cmd": "ℹ️ This command is only available for bridges using the Hermes backend.",
    "tg.watch_antigravity_only": "ℹ️ Personal chat monitoring (/watch) is only available in the Antigravity topic.",
    "tg.btn_close": "✖️ Close",
    "tg.panel_closed": "✖️ Panel closed.",
    "tg.kb_hide": "🔽 Hide",
    "tg.kb_hidden_msg": "🔽 Bottom keyboard hidden. All commands remain available in the Menu button, or restore it with /kb.",
    "tg.kb_shown_msg": "⌨️ Bottom keyboard shown.",
    "tg.btn_toggle_kb_show": "⌨️ Show Keyboard",
    "tg.btn_toggle_kb_hide": "🔽 Hide Keyboard",
    "tg.status_hermes_block": "• Hermes Profile: `{profile}`\n• Model: `{model}` (`{provider}`)\n",
    "tg.status_agent_hermes": "🤖 Hermes (profile: {profile})",
    "tg.status_agent_antigravity": "⚡ Antigravity",
    "tg.status_model_line": "• Model: {model} ({provider})\n",
    "tg.chat_choose_scoped": "{agent} — choose active chat:",
    "cmd.topics": "🧵 Agent Topics (Unified Chat)",
    "tg.btn_topics": "🧵 Agent Topics",
    "tg.topics_menu_title": "🧵 **Telegram Topics (Unified Multi-Agent Bot)**\n{route_info}\n\nEach topic keeps its own separate chat history for its assigned agent and profile.",
    "tg.topics_auto_btn": "✨ Auto-Create Topics (Antigravity + Hermes)",
    "tg.topics_bind_ag_btn": "⚡ Bind This Topic to Antigravity",
    "tg.topics_bind_hermes_btn": "🤖 Bind to Hermes ({profile})",
    "tg.topics_created_ok": "✅ **Topics created in this bot chat:**\n{list}\n\nOpen any topic from the list and message there directly — agent replies stay isolated per topic.",
    "tg.topics_need_botfather": "⚠️ **Telegram rejected topic creation:** `{error}`\n\nTo enable separate threads in this bot:\n1. Open **@BotFather** and tap the blue **Open** button in the bottom-left (BotFather Mini App).\n2. Select this bot → **Bot Settings** → enable **Threaded Mode**.\n3. Tap Auto-Create Topics again.",
    "tg.topics_bound_ok": "✅ This topic is now bound to: `{target}`.",
    "tg.topics_not_in_topic": "ℹ️ Open a specific topic first (or use Auto-Create Topics).",
    "tg.hermes_working_progress": "⏳ Hermes (`{profile}`) is still working (steps: {steps}, ~{mins} min)…",
    "tg.hermes_waiting_extended": "⏳ Hermes (`{profile}`) is alive and still preparing the reply (~{mins} min) — extending wait (+{ext_mins} min)…",
    "tg.hermes_request_accepted": "⏳ Request sent to Hermes (`{profile}`), waiting for reply…",
}
