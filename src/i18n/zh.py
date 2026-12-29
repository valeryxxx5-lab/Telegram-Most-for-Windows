"""Simplified Chinese locale (zh) for Telegram Most for Windows v1.5.0."""

STRINGS = {
    # --- System Tray ---
    "tray.settings": "⚙️ 设置面板",
    "tray.restart": "🔄 重启 Telegram 桥接",
    "tray.outbox": "📁 Outbox 文件夹",
    "tray.logs": "📜 运行日志",
    "tray.check_updates": "🔄 检查更新",
    "tray.language": "🌐 语言",
    "tray.exit": "❌ 退出",
    "tray.init_tooltip": "Telegram Most (正在初始化…)",
    "tray.started_title": "Telegram Most 已启动",
    "tray.started_body": "程序正在 Windows 系统托盘后台运行",
    "tray.no_bridges": "暂无活动桥接",
    "tray.all_active": "所有桥接运行正常",
    "tray.status_error_prefix": "错误：",
    "tray.connecting": "正在连接…",
    "tray.update_notify_title": "Telegram Most — 发现更新",
    "tray.update_notify_body": "发现新版本 v{version}",
    "tray.up_to_date_body": "当前已是最新版本 (v{version})",

    # --- Settings GUI: Window & Tabs & Bottom Bar ---
    "gui.window_title": "Telegram Most v{version} — 设置",
    "gui.save_apply": "💾 保存并应用",
    "gui.checking": "⏳ 正在检查…",
    "gui.hide_to_tray": "最小化到托盘",
    "gui.language_label": "🌐 语言：",
    "gui.tab_settings": " ⚙️ 桥接设置 ",
    "gui.tab_gateway": " 🌐 REST / MCP 网关 ",
    "gui.tab_remote": " 🎛 遥控器 ",
    "gui.tab_medialib": " 📁 媒体库 ",
    "gui.tab_logs": " 📜 日志 ",

    # --- Settings GUI: Bridge Settings Tab ---
    "gui.bridge_header": "Telegram 桥接配置",
    "gui.bridge_sub": "连接 Telegram 与本地 Antigravity AI 会话的高速桥接网关",
    "gui.select_bridge": "选择 Telegram 桥接：",
    "gui.btn_add": "➕ 添加",
    "gui.btn_del": "🗑️ 删除",
    "gui.token_label": "Telegram Bot Token：",
    "gui.btn_token_help": "❓ 如何获取 Token？",
    "gui.show": "显示",
    "gui.btn_test_token": "🔍 验证 Token",
    "gui.token_checking": "⏳ 正在通过 Telegram API 验证 Token…",
    "gui.bridge_enabled": "启用此桥接",
    "gui.bridge_name": "桥接名称：",
    "gui.uid_label": "允许的用户 ID：",
    "gui.btn_uid_help": "❓ ID 获取说明",
    "gui.btn_quick_pair": "🔗 一键配对",
    "gui.conv_label": "当前对话 ID (AI 会话)：",
    "gui.btn_conv_help": "❓ 什么是 AI 会话？",
    "gui.btn_conv_list": "🔄 刷新对话列表",
    "gui.btn_conv_latest": "⚡ 最近对话",
    "gui.conv_hint": "从下拉列表选择对话，或直接粘贴 Antigravity 会话的准确 UUID",
    "gui.options_group": " 应用选项 ",
    "gui.opt_autostart": "随 Windows 自动启动（开机自启）",
    "gui.opt_minimized": "启动时最小化到系统托盘",
    "gui.opt_voice": "启用语音回复合成 (TTS)",
    "gui.opt_remote_hint": "🎛 遥控器与媒体库：可在 Telegram 中通过按钮或 /remote、/movies 使用",
    "gui.upd_group": " 🔄 软件更新 (GitHub Releases) ",
    "gui.upd_auto_check": "自动检查更新（每 24 小时）",
    "gui.upd_check_now": "🔍 立即检查",
    "gui.upd_status_idle": "状态：请点击“立即检查”",
    "gui.upd_status_checking": "⏳ 正在检查 GitHub 更新…",
    "gui.upd_status_found": "🚀 发现新版本 v{version}！",
    "gui.upd_status_latest": "✅ 您当前运行的是最新版本",
    "gui.upd_status_inactive": "⚠️ 更新服务未激活",
    "gui.upd_status_error": "⚠️ 错误：{error}",
    "gui.upd_install_now": "⬇️ 安装 v{version}",
    "gui.upd_downloading": "⏳ 正在下载 v{version} ({pct}%)…",
    "gui.upd_applying": "🔄 正在安装 v{version} 并重启…",

    # --- Settings GUI: Gateway Tab ---
    "gui.gw_header": "本地 REST 网关与 MCP Proxy",
    "gui.gw_sub": "Outbox 文件的高速替代方案：支持即时投递消息、流式 Token 传输与长轮询。",
    "gui.gw_note_title": "💡 此选项卡无需手动配置！",
    "gui.gw_btn_help": "❓ 详细说明",
    "gui.gw_note_body": (
        "REST 与 MCP 网关仅在您的本机运行 (127.0.0.1)。\n"
        "系统会自动生成 Bearer Token 以保护本地端口免遭未授权访问，\n"
        "普通用户无需在此进行任何手动修改。"
    ),
    "gui.gw_status_group": " 网关状态 ",
    "gui.gw_server_status": "服务器状态：",
    "gui.gw_server_active": "  🟢 运行中 (127.0.0.1)",
    "gui.gw_port_info": "监听端口：{port}  |  绑定范围：仅限本机回环（已防 DNS Rebinding）",
    "gui.gw_token_group": " 网关授权密钥 (Bearer Token) ",
    "gui.gw_copy_token": "📋 复制 Token",
    "gui.gw_token_copied_title": "REST / MCP 网关",
    "gui.gw_token_copied_msg": "Bearer Token 已复制到剪贴板！",
    "gui.gw_mcp_group": " Model Context Protocol (MCP Server) ",
    "gui.gw_stdio_cmd": "STDIO 启动命令：",
    "gui.gw_copy_mcp": "📋 复制 JSON 配置",
    "gui.gw_mcp_copied_title": "MCP Proxy",
    "gui.gw_mcp_copied_msg": "MCP 配置已复制到剪贴板！\n请将其粘贴到 AI 助手的 mcp_config.json 中。",
    "gui.gw_endpoints_group": " 可用 REST 接口 ",
    "gui.gw_ep_outbox": "发送文本与媒体消息",
    "gui.gw_ep_stream": "实时流式输出 Token",
    "gui.gw_ep_wait": "传入消息长轮询接收",
    "gui.gw_ep_health": "网关健康与存活检查",

    # --- Settings GUI: Remote Tab ---
    "gui.rem_header": "🎛 通用媒体遥控器",
    "gui.rem_sub": "双模式控制：Daum PotPlayer 视频播放器与系统音频播放器 (Spotify、YouTube、Yandex Music)。",
    "gui.rem_pot_group": " 🎬 Daum PotPlayer（影院模式）",
    "gui.rem_status": "状态：",
    "gui.rem_checking": "  正在检测…",
    "gui.rem_file": "文件：",
    "gui.rem_pot_running": "  🟢 PotPlayer 正在运行",
    "gui.rem_pot_active_empty": "已启动（未打开文件）",
    "gui.rem_pot_stopped": "  ⚪ PotPlayer 未运行",
    "gui.rem_pot_off": " 播放器已关闭",
    "gui.rem_pot_launch_ok": "🚀 已发送 PotPlayer 启动指令！",
    "gui.rem_pot_launch_fail": "启动失败：{error}",
    "gui.rem_launch": "🚀 启动播放器",
    "gui.rem_close_player": "🛑 关闭播放器",
    "gui.rem_rw30": "⏪ 快退 30 秒",
    "gui.rem_play_pause": "⏯️ 播放 / 暂停",
    "gui.rem_ff30": "⏩ 快进 30 秒",
    "gui.rem_voldn": "🔉 音量 -",
    "gui.rem_mute": "🔇 静音",
    "gui.rem_volup": "🔊 音量 +",
    "gui.rem_prev_ep": "⏮️ 上一集",
    "gui.rem_fullscreen": "📺 全屏",
    "gui.rem_next_ep": "⏭️ 下一集",
    "gui.rem_sys_group": " 🎵 系统音乐 (Spotify / YouTube / Yandex Music) ",
    "gui.rem_bg_player": "后台播放器：",
    "gui.rem_sys_none": "  ⚪ 未检测到播放器（按键将以全局模式发送）",
    "gui.rem_prev_track": "⏮️ 上一曲",
    "gui.rem_next_track": "⏭️ 下一曲",
    "gui.rem_tg_group": " Telegram 集成 ",
    "gui.rem_tg_hint": "从手机远程控制：",
    "gui.rem_btn_send_cinema": "🎬 在 Telegram 中打开影院遥控器",
    "gui.rem_btn_send_music": "🎵 在 Telegram 中打开音乐遥控器",
    "gui.rem_btn_refresh": "🔄 刷新状态",
    "gui.rem_tg_kb_updated": "📱 键盘与遥控器已更新！",
    "gui.rem_tg_sent": "遥控器已发送到您的 Telegram！",
    "gui.rem_tg_send_err": "发送遥控器失败：{error}",

    # --- Settings GUI: Media Library Tab ---
    "gui.ml_header": "📁 媒体库（电影与剧集）",
    "gui.ml_sub": "用于扫描本地视频文件的目录。支持通过 Telegram (/movies) 一键播放。",
    "gui.ml_dirs_group": " 已添加的媒体文件夹 ",
    "gui.ml_btn_add": "➕ 添加文件夹…",
    "gui.ml_btn_remove": "🗑️ 移除文件夹",
    "gui.ml_btn_reset": "🔄 恢复默认",
    "gui.ml_choose_dir": "选择电影/剧集文件夹",
    "gui.ml_opts_group": " 播放选项 ",
    "gui.ml_opt_fullscreen": "从 Telegram 启动视频时自动全屏播放",
    "gui.ml_tg_open_label": "在手机上打开媒体库：",
    "gui.ml_btn_open_tg": "📱 在 Telegram 中打开媒体库",
    "gui.ml_not_init": "当前活动桥接中的媒体库服务尚未初始化！",
    "gui.ml_kb_updated": "📱 快捷键盘已更新！“📁 媒体库”按钮已就绪。",
    "gui.ml_sent_tg": "媒体库浏览器已发送到 Telegram！",
    "gui.ml_send_err": "发送媒体库失败：{error}",

    # --- Settings GUI: Logs Tab ---
    "gui.logs_clear": "🗑️ 清空",
    "gui.logs_export": "💾 导出为 TXT",
    "gui.logs_folder": "📁 日志文件夹",
    "gui.logs_export_title": "导出",
    "gui.logs_export_msg": "日志已成功导出至：\n{path}",

    # --- Settings GUI: Dialogs, Bridges & Validation ---
    "gui.bridge_add_title": "新建 Telegram 桥接",
    "gui.bridge_add_prompt": "请输入新机器人的名称（例如 'Work Jarvis'）：",
    "gui.bridge_del_warn_last": "无法删除最后一个桥接！",
    "gui.bridge_del_confirm_title": "删除",
    "gui.bridge_del_confirm_msg": "确定要删除所选的桥接吗？",
    "gui.btn_close": "关闭",
    "gui.btn_ok": "知道了",
    "gui.help_uid_title": "什么是 Telegram ID 及如何获取",
    "gui.help_uid_action": "⚡ 一键配对",
    "gui.help_uid_body": (
        "什么是 Allowed User ID（允许的用户 ID）？\n\n"
        "这是您个人 Telegram 账号的唯一数字标识符（例如 123456789）。\n"
        "出于安全考虑，程序仅响应此 ID 的指令，并严格拦截来自其他人的任何消息。\n\n"
        "获取与设置方式（两种简单方法）：\n\n"
        "1. 最简单的方法（一键配对）：\n"
        "   点击下方或输入框旁的“⚡ 一键配对”。\n"
        "   配对口令会自动复制到剪贴板，在 Telegram 中发送给您的机器人即可自动绑定！\n\n"
        "2. 通过辅助机器人获取：\n"
        "   在 Telegram 中打开 @userinfobot 或 @getmyid_bot 并发送 /start。\n"
        "   将返回的数字 ID 粘贴到此处即可。"
    ),
    "gui.help_token_title": "如何获取 Telegram Bot Token",
    "gui.help_token_action": "🚀 打开 @BotFather",
    "gui.help_token_body": (
        "如何获取 Telegram 机器人 Token（仅需 1 分钟）：\n\n"
        "1. 在 Telegram 中打开官方机器人 @BotFather\n"
        "   （可点击下方按钮直接打开）。\n\n"
        "2. 发送 /newbot 指令。\n\n"
        "3. 为机器人设置一个显示名称（例如 My Assistant）。\n\n"
        "4. 设置一个以 'bot' 结尾的用户名\n"
        "   （例如 my_jarvis_helper_bot）。\n\n"
        "5. BotFather 会返回格式如下的 API Token：\n"
        "   7123456789:AAHAbc123xyz...\n\n"
        "6. 复制该 Token 并粘贴到“Telegram Bot Token”输入框中。"
    ),
    "gui.help_conv_title": "什么是 AI 会话 (Conversation ID)",
    "gui.help_conv_action": "⚡ 查找最近对话",
    "gui.help_conv_body": (
        "什么是 Active Conversation ID（当前 AI 会话）？\n\n"
        "它是指在 Google Antigravity (Jarvis IDE) 中与您的 Telegram 机器人绑定的\n"
        "具体对话/工作区。您在 Telegram 发送的每条消息都会直接路由到该 AI 对话中。\n\n"
        "您无需手动复制冗长的 UUID：\n\n"
        "• “⚡ 最近对话”可一键自动查找并绑定您最近使用的活动 AI 对话。\n\n"
        "• “🔄 刷新对话列表”会加载当前所有打开的项目对话，\n"
        "  方便您直接用鼠标点选。"
    ),
    "gui.help_gw_title": "REST 网关与 Bearer Token 说明",
    "gui.help_gw_body": (
        "什么是 REST / MCP 网关和 Bearer Token？\n\n"
        "1. REST / MCP 网关是仅在您本机 (127.0.0.1) 运行的内部服务，\n"
        "   可让脚本和外部代理零延迟向 Telegram 发送消息。\n\n"
        "2. Bearer Token 是自动生成的安全密钥，所有本地外部脚本\n"
        "   调用网关时都必须出示该密钥。\n\n"
        "重要提示：\n"
        "普通用户无需在此选项卡配置任何内容——一切都会自动启动并轮换密钥。"
    ),
    "gui.quick_pair_title": "一键配对",
    "gui.quick_pair_body": (
        "一键配对口令已生成并复制到剪贴板！\n\n"
        "请在 Telegram 中将以下口令发送给您的机器人：\n{cmd}\n\n"
        "发送后您的 Allowed User ID 将自动完成绑定。\n"
        "（一次性口令，有效期 120 秒）"
    ),
    "gui.conv_pick_title": "选择对话",
    "gui.conv_pick_found": "已选择最近的对话：\n\n{latest}\n\n输入框已更新。",
    "gui.conv_pick_empty": "未找到活动的 AI 会话，请确认 AI 核心正在运行。",
    "gui.err_title": "错误",
    "gui.err_uid_int": "Allowed User ID 必须是整数。",
    "gui.err_token_validation": "Token 验证错误：\n{errors}",
    "gui.save_ok_title": "设置已保存",
    "gui.save_ok_msg": "设置已成功保存，正在重启桥接。",
    "gui.warn_no_bridge": "Telegram 桥接未激活！",
    "gui.warn_no_uid": "设置中尚未填写 Allowed User ID！",
    "gui.ctx_copy": "复制",
    "gui.ctx_paste": "粘贴",
    "gui.ctx_cut": "剪切",
    "gui.ctx_select_all": "全选",

    # --- Telegram Slash Commands (/setMyCommands) ---
    "cmd.remote": "🎛 通用遥控器（影院 ⟷ 音乐）",
    "cmd.music": "🎵 音乐遥控器 (Spotify / YouTube / Yandex)",
    "cmd.movies": "📁 媒体库浏览（电影与剧集）",
    "cmd.media": "📂 打开媒体库",
    "cmd.watch": "👁️ 私聊消息监控",
    "cmd.chat": "🔀 切换对话 / 项目",
    "cmd.status": "📊 桥接状态与诊断",
    "cmd.update": "🔄 检查程序更新",
    "cmd.lang": "🌐 切换语言 (RU/EN/DE/UK/ZH/ES)",
    "cmd.start": "🚀 主菜单与欢迎信息",

    # --- Telegram UI: Keyboards, Commands, Prompts & Alerts ---
    "tg.kb_dialog": "💬 对话：{title} ▾",
    "tg.kb_status": "📊 状态",
    "tg.kb_remote": "🎬 PotPlayer 遥控器",
    "tg.kb_media": "📁 媒体库",
    "tg.kb_lang": "🌐 语言",
    "tg.lang_menu_title": "🌐 **选择界面语言（Telegram 与 Windows）：**\n当前语言：**{current}**\n\n请在下方选择您的偏好语言：",
    "tg.lang_changed_toast": "语言已切换：{lang_name}",
    "tg.lang_changed_msg": "✅ 语言已切换为 **{lang_name}**。\nTelegram 指令、键盘及桌面端设置界面已同步更新。",
    "tg.btn_lang": "🌐 语言 ({code})",

    "tg.welcome": (
        "🤖 **Telegram Most for Windows v{version}** ({bridge_name})\n\n"
        "• 用户：`{user_id}`（已授权）\n"
        "• 桥接状态：`{status}`\n"
        "• 会话 UUID：`{session_id}`\n"
        "• 界面语言：`{lang_name}`"
    ),
    "tg.session_autodiscover": "自动发现",
    "tg.session_unset": "未设置",
    "tg.status_text": (
        "📊 Telegram Most 诊断信息 v{version}\n"
        "• 智能体：{agent}\n"
        "• 对话：{chat_title}\n"
        "{model_line}"
        "──────────\n"
        "• 连接状态：{status}\n"
        "• 会话 UUID：{session_id}\n"
        "• REST/MCP 网关：127.0.0.1:{port}（运行中）\n"
        "• 语音回复：{voice_state}\n"
        "• 界面语言：{lang_name}\n"
        "• Outbox 队列：{outbox_dir}\n"
    ),
    "tg.voice_on": "已开启",
    "tg.voice_off": "已关闭",
    "tg.btn_check_updates": "🔄 检查更新",
    "tg.unauthorized_action": "操作被拒绝：未授权的聊天",

    "tg.pair_success": "✅ 配对成功！\n您的 Telegram ID (`{user_id}`) 已绑定到 **{bridge_name}**。\n您现在可以直接在此控制 AI 助手。",
    "tg.pair_already": "ℹ️ 您的 Telegram ID (`{user_id}`) 已获得授权。",
    "tg.pair_invalid": "❌ 配对口令无效或已过期（有效期 120 秒）。请在电脑设置中重新生成。",
    "tg.status_connecting": "正在启动服务…",
    "tg.status_stopped": "服务已停止。",
    "tg.status_wait_pair": "正在等待 /start pair_<token> 指令…",

    # --- Watch Menu & Flow ---
    "tg.watch_menu_title": "聊天监控菜单：",
    "tg.watch_choose_delete": "请选择要移除的聊天：",
    "tg.watch_prompt_input": "➕ 请发送 `@username` 或 `群组名称, 关键词1, 关键词2`：",
    "tg.watch_prompt_full": (
        "➕ **添加聊天到监控列表**\n\n"
        "请回复一条消息：\n"
        "• `@username`（个人联系人或频道）\n"
        "• 或 `群组名称, 关键词1, 关键词2`（带关键词过滤）\n\n"
        "*示例：*\n"
        "• `@durov`\n"
        "• `物流, 装货, 合同, 仓库`\n\n"
        "点击下方按钮可取消："
    ),
    "tg.watch_await_input_toast": "正在等待输入…",
    "tg.watch_btn_cancel": "◀️ 取消",
    "tg.watch_btn_back": "◀️ 返回菜单",
    "tg.watch_btn_add": "➕ 添加聊天",
    "tg.watch_btn_del": "➖ 移除聊天",
    "tg.watch_btn_refresh": "🔄 刷新",
    "tg.watch_btn_remove_item": "❌ 移除：{name}",
    "tg.watch_kw_hint": "（过滤：{count} 个关键词）",
    "tg.watch_kw_line": "\n关键词过滤：`{keywords}`",
    "tg.watch_added_linked": "✅ 已添加聊天 **{name}** 并关联联系人：\n**{full_name}**{user_hint} (ID: `{chat_id}`){kw_text}",
    "tg.watch_multi_match": "🔍 找到多个匹配“{name}”的联系人，请选择：",
    "tg.watch_added_pending": "✅ 聊天 **{name}** 已添加到监控列表！{kw_text}\nℹ️ *在最近对话中暂未找到 — 收到首条消息时将自动绑定 ID。*",
    "tg.watch_removed": "🗑️ 已将聊天 **{name}** 从监控列表中移除。",
    "tg.watch_not_found": "❌ 未找到聊天 '{name}'。",
    "tg.watch_toggled_ok": "状态已更新",
    "tg.watch_toggled_err": "错误",
    "tg.watch_del_toast": "请选择要移除的聊天",
    "tg.watch_back_toast": "主菜单",
    "tg.watch_rm_toast": "聊天已移除",
    "tg.watch_ref_toast": "已刷新",
    "tg.watch_picked_toast": "已选择联系人！",
    "tg.watch_picked_msg": "✅ 聊天 **{name}** 已成功关联至：\n**{full_name}**{user_hint} (ID: `{chat_id}`)",
    "tg.watch_choice_expired": "选择已过期或不存在",

    # --- Drafts & Responses (W1/W2) ---
    "tg.draft_bad_btn_format": "按钮格式无效",
    "tg.draft_bad_idx": "选项索引无效",
    "tg.draft_not_found": "草稿不存在或已发送",
    "tg.draft_in_flight": "⏳ 正在发送中，请稍候…",
    "tg.draft_opt_not_found": "未找到该选项",
    "tg.draft_watcher_inactive": "错误：监控器未激活",
    "tg.draft_self_target_toast": "🛑 已拦截：无效的接收人",
    "tg.draft_self_target_msg": "🛑 **发送已拦截 (Anti-Self-Target)：** 接收人为空或与当前账号本人一致，草稿已保留。",
    "tg.draft_react_sending": "⏳ 正在添加回应 {emoji}…",
    "tg.draft_opt_sending": "⏳ 正在发送方案 {num}…",
    "tg.draft_msg_sending": "⏳ 正在发送消息…",
    "tg.draft_react_done": "✅ 已在 {target} 的消息上添加回应 {emoji}。",
    "tg.draft_opt_done": "✅ 已将方案 {num} 发送给 {target}：\n> {text}",
    "tg.draft_msg_done": "✅ 消息已发送给 {target}！",
    "tg.draft_opt_fail": (
        "⚠️ **方案 {num} 发送失败 ({target})**\n"
        "原因：`{reason}`\n"
        "草稿已保留 — 可再次点击按钮重试。"
    ),
    "tg.draft_msg_fail": (
        "⚠️ **消息发送失败 ({target})**\n"
        "原因：`{reason}`\n"
        "草稿已保留 — 可再次点击按钮重试。"
    ),
    "tg.draft_unknown_err": "未知 MTProto 错误",
    "tg.draft_timeout_err": "超时：等待 MTProto 响应超时 (12s)",
    "tg.draft_cancelled_toast": "已取消",
    "tg.draft_cancelled_msg": "❌ 发送已取消",
    "tg.draft_already_replied": "✅ 您已亲自回复 — 草稿已取消。",
    "tg.draft_options_header": "📝 **回复 {target} 的候选方案**：",
    "tg.draft_option_block": "\n{badge} **方案 {num}：**\n> {text}",
    "tg.draft_option_btn": "{badge} 方案 {num}：{preview}",
    "tg.draft_btn_send": "✅ 发送",
    "tg.draft_btn_cancel": "❌ 取消",
    "tg.draft_single_header": "📝 **待发送给 {target} 的回复**：\n> {text}",
    "tg.draft_default_target": "接收人",

    # --- Chat Selection Menu ---
    "tg.chat_choose": "选择当前活动的对话：",
    "tg.chat_pin_current": "📌 置顶当前：{title}",
    "tg.chat_btn_pin": "➕ 置顶",
    "tg.chat_btn_unpin": "➖ 取消置顶",
    "tg.chat_btn_refresh": "🔄 刷新",
    "tg.chat_btn_all": "📚 所有 Antigravity 对话（来自数据库）",
    "tg.chat_btn_unpin_item": "❌ 取消置顶：{name}",
    "tg.chat_btn_back": "◀️ 返回",
    "tg.chat_btn_prev": "⬅️ 上一页",
    "tg.chat_btn_next": "下一页 ➡️",
    "tg.chat_page": "第 {cur}/{total} 页",
    "tg.chat_refreshed": "列表已刷新",
    "tg.chat_unpinned": "已取消置顶",
    "tg.chat_pinned": "已置顶对话",
    "tg.chat_switched_msg": "✅ 当前活动对话已切换为：\n`{title}`",
    "tg.chat_switched_toast": "对话已切换",

    # --- HITL & Incoming Media ---
    "tg.hitl_default_prompt": "需要确认操作",
    "tg.hitl_action": "⚙️ **操作：** `{action}`\n\n",
    "tg.hitl_request": "🛡️ **操作确认请求 (Human-in-the-Loop)**\n\n{action_header}📝 **说明：**\n{prompt}\n\n⏳ _正在等待用户确认 ({timeout}s)…_",
    "tg.hitl_btn_allow": "✅ 允许",
    "tg.hitl_btn_deny": "❌ 拒绝",
    "tg.hitl_verdict_allow": "✅ **用户已批准**",
    "tg.hitl_verdict_deny": "❌ **用户已拒绝**",
    "tg.hitl_resolved": "🛡️ **操作确认请求**\n\n{action_header}📝 **说明：**\n{prompt}\n\n📌 **结果：** {verdict}",
    "tg.hitl_timeout": "🛡️ **操作确认请求**\n\n{action_header}📝 **说明：**\n{prompt}\n\n⏳ **状态：** ⚠️ _等待确认超时 ({timeout}s)，操作已默认拒绝。_",
    "tg.hitl_toast_allow": "操作已允许 ✅",
    "tg.hitl_toast_deny": "操作已拒绝 ❌",
    "tg.hitl_expired": "确认请求已失效",
    "tg.voice_dl_err": "⚠️ 语音消息下载失败。",
    "tg.voice_recognized": "🎙️ *识别结果：* {text}",
    "tg.voice_stt_fail": "⚠️ 无法识别语音内容。",
    "tg.photo_too_big": "⚠️ 图片超过 20 MB 限制，已跳过下载。",
    "tg.photo_dl_err": "⚠️ 从 Telegram 下载图片失败。",
    "tg.video_too_big": "⚠️ 视频超过 20 MB 限制，已跳过下载。",
    "tg.video_dl_err": "⚠️ 从 Telegram 下载视频失败。",
    "tg.doc_too_big": "⚠️ 文档超过 20 MB 限制，已跳过下载。",
    "tg.doc_dl_err": "⚠️ 从 Telegram 下载文档失败。",
    "tg.watched_no_caption": "[截图 / 无文字图片]",
    "tg.watched_notify_group": "🔔 **群组 '{chat}' 收到 {sender} 的新消息**{handle}：\n> {text}",
    "tg.watched_notify_private": "🔔 **收到 {sender} 的新消息**{handle}：\n> {text}",
    "tg.watched_media_multi": "📸 来自 '{source}' 的媒体文件",
    "tg.watched_media_single": "📸 来自 '{source}' 的截图",
    "tg.media_dir_connected": "✅ **文件夹已接入媒体库：**\n`{path}`\n\n{listing}",
    "tg.conv_unset_warn": "⚠️ 提示：尚未配置 Conversation ID，请打开电脑设置选择活动会话。",

    # --- PotPlayer & System Media Remotes ---
    "remote.pot_btn_rw30": "⏪ -30秒",
    "remote.pot_btn_play_pause": "⏯️ 播放/暂停",
    "remote.pot_btn_ff30": "⏩ +30秒",
    "remote.pot_btn_voldn": "🔉 音量 -",
    "remote.pot_btn_volup": "🔊 音量 +",
    "remote.pot_btn_mute": "🔇 静音",
    "remote.pot_btn_prev": "⏮️ 上一集",
    "remote.pot_btn_fullscreen": "📺 全屏",
    "remote.pot_btn_next": "⏭️ 下一集",
    "remote.pot_btn_launch": "🚀 启动播放器",
    "remote.pot_btn_close_player": "🛑 关闭播放器",
    "remote.btn_refresh_status": "🔄 刷新状态",
    "remote.btn_hide": "✖️ 隐藏遥控器",
    "remote.btn_to_music": "🎵 切换到音乐 (Spotify/YouTube)",
    "remote.btn_to_cinema": "🎬 切换到影院 (PotPlayer)",
    "remote.sys_btn_prev": "⏮️ 上一曲",
    "remote.sys_btn_play_pause": "⏯️ 播放 / 暂停",
    "remote.sys_btn_next": "⏭️ 下一曲",
    "remote.pot_header": "🎬 **PotPlayer 触控遥控器**",
    "remote.pot_status_line": "{icon} **状态：** {label}",
    "remote.pot_now_playing": "▶️ **正在播放：**\n`{title}`",
    "remote.pot_controls_hint": "⚡ _请使用下方按钮控制播放：_",
    "remote.pot_closed_status": "⚪ **状态：** _PotPlayer 未运行_",
    "remote.pot_closed_hint": "点击下方按钮可启动播放器。",
    "remote.state_playing": "正在播放",
    "remote.state_paused": "已暂停",
    "remote.state_stopped": "已停止",
    "remote.pot_title_stopped": "未运行",
    "remote.pot_title_idle": "播放中 / 待机",
    "remote.sys_header_active": "🎵 **音乐遥控器 ({source})**",
    "remote.sys_source_line": "{icon} **来源：** {source}",
    "remote.sys_now_playing": "▶️ **正在播放：**\n`{track} ({source})`",
    "remote.sys_hint_active": "⚡ _Windows 全局媒体控制：_",
    "remote.sys_header_idle": "🎵 **音乐遥控器 (Spotify / YouTube / Yandex)**",
    "remote.sys_status_idle": "⚪ **状态：** _未检测到活动的音频播放器_",
    "remote.sys_hint_idle": "下方按钮将通过全局媒体键与系统音量进行控制。",
    "remote.sys_source_fallback": "Windows 系统音频",
    "remote.sys_switched": "🎛️ 当前播放器：{source}",
    "remote.sys_btn_fullscreen": "⛶ 全屏",
    "remote.sys_btn_exit_fullscreen": "↙️ 退出全屏",
    "remote.sys_cmd_fullscreen": "⛶ 全屏 (F)",
    "remote.sys_cmd_exit_fullscreen": "↙️ 退出全屏 (Esc)",
    "remote.sys_err_no_browser": "⚠️ 未找到带有 YouTube 的浏览器窗口",
    "remote.sys_track_idle": "未检测到后台播放器（按钮将控制系统音量）",
    "remote.toast_mode_music": "🎵 模式：音乐 (Spotify / YouTube)",
    "remote.toast_mode_cinema": "🎬 模式：影院 (PotPlayer)",
    "remote.toast_hidden": "遥控器已隐藏",
    "remote.toast_refreshed": "状态已刷新",
    "remote.cmd_play_pause": "⏯️ 播放 / 暂停",
    "remote.cmd_stop": "⏹️ 停止",
    "remote.cmd_prev": "⏮️ 上一集",
    "remote.cmd_next": "⏭️ 下一集",
    "remote.cmd_rw5": "⏪ 快退 5 秒",
    "remote.cmd_ff5": "⏩ 快进 5 秒",
    "remote.cmd_rw30": "⏪ 快退 30 秒",
    "remote.cmd_ff30": "⏩ 快进 30 秒",
    "remote.cmd_volup": "🔊 音量增大",
    "remote.cmd_voldn": "🔉 音量减小",
    "remote.cmd_mute": "🔇 静音 / 取消静音",
    "remote.cmd_audio": "🗣 切换音轨",
    "remote.cmd_subs": "💬 字幕开/关",
    "remote.cmd_fullscreen": "⛶ 全屏",
    "remote.sys_cmd_next": "⏭️ 下一曲",
    "remote.sys_cmd_prev": "⏮️ 上一曲",
    "remote.err_not_running": "⚠️ PotPlayer 未运行",
    "remote.err_win_only": "⚠️ 仅支持 Windows 系统",
    "remote.msg_closing": "🛑 正在关闭 PotPlayer…",
    "remote.err_close_fail": "⚠️ 关闭 PotPlayer 失败",
    "remote.err_unknown_cmd": "未知指令：{action}",
    "remote.err_send_cmd": "⚠️ 发送指令出错",
    "remote.err_file_not_found": "⚠️ 未找到文件：{name}",
    "remote.err_bad_ext": "⚠️ 不支持的文件格式：{ext}",
    "remote.err_exe_not_found": "⚠️ 未找到 PotPlayer.exe",
    "remote.msg_started_file": "▶️ 已启动：{name}",
    "remote.msg_launching": "🚀 正在启动 PotPlayer…",
    "remote.err_launch": "启动失败：{error}",
    "remote.err_key": "⚠️ 发送媒体按键失败：{error}",

    # --- Media Library ---
    "medialib.disabled": "📁 **媒体库已禁用**\n\n请在桌面设置中启用媒体库浏览功能。",
    "medialib.btn_close": "✖️ 关闭",
    "medialib.btn_close_lib": "✖️ 关闭媒体库",
    "medialib.btn_add": "➕ 添加文件夹",
    "medialib.btn_del": "🗑️ 移除文件夹",
    "medialib.btn_back": "↩️ 返回媒体库",
    "medialib.btn_root": "📁 媒体库根目录",
    "medialib.btn_up": "📁 返回上一级",
    "medialib.btn_to_roots": "📁 返回文件夹列表",
    "medialib.btn_prev": "⬅️ 上一页",
    "medialib.btn_next": "下一页 ➡️",
    "medialib.no_roots": "📁 **媒体库**\n\n⚠️ **未找到可访问的视频文件夹。**\n已检查路径：\n{paths}",
    "medialib.empty_paths": "• _（空）_",
    "medialib.folder_missing": "📁 **媒体库**\n\n⚠️ 文件夹不存在或无法访问。",
    "medialib.multi_header": "📁 **媒体库** (第 {cur}/{total} 页)\n请选择磁盘或文件夹：",
    "medialib.root_header": "📁 **媒体库** (第 {cur}/{total} 页)\n目录：`{path}`",
    "medialib.sub_header": "📂 **{crumb}** (第 {cur}/{total} 页)",
    "medialib.empty_dir": "\n\n_（此目录下没有视频文件或子文件夹）_",
    "medialib.add_title": "➕ **向媒体库添加文件夹**\n点击下方自动发现的文件夹，或直接在聊天中发送完整路径（例如 `D:\\Movies` 或 `C:\\Media`）。{found}",
    "medialib.add_found": "\n\n💡 **磁盘上发现的媒体文件夹：**\n{dirs}",
    "medialib.add_none": "\n\n_（磁盘上未发现其他影视文件夹）_",
    "medialib.items_count": " ({count} 项)",
    "medialib.del_title": "🗑️ **从媒体库移除文件夹**\n\n点击要断开的文件夹：\n{dirs}",
    "medialib.toast_closed": "媒体库已关闭",
    "medialib.toast_added": "✅ 已添加：{name}",
    "medialib.toast_dir_missing": "未找到文件夹",
    "medialib.toast_removed": "🗑️ 文件夹已移除",
    "medialib.toast_remove_err": "移除文件夹出错",
    "medialib.toast_page": "第 {page} 页",
    "medialib.toast_file_missing": "⚠️ 文件不存在或无法访问",
    "medialib.toast_launch_err": "⚠️ 启动文件出错",

    # --- Auto-Updater ---
    "updater.default_notes": "- 稳定性与安全性优化",
    "updater.tg_notify": "🚀 **发现新版本 Telegram Most v{version}！**\n*更新内容：*\n{notes}\n\n🔒 将自动校验发布包的 SHA-256 校验和。",
    "updater.btn_apply": "⬇️ 下载并更新",
    "updater.btn_later": "❌ 稍后提醒",
    "updater.checking_toast": "正在检查 GitHub 更新…",
    "updater.up_to_date_msg": "✅ 您已使用最新版本 (**v{version}**)。",
    "tray.upd_confirm_title": "发现 Telegram Most 更新",
    "tray.upd_confirm_body": "发现新版 Telegram Most (v{version})。\n\n是否立即下载并安装？",
    "updater.post_update_ok": "✅ Telegram Most 已成功更新至 v{version}！桥接服务已重新上线。",
    "updater.post_update_rollback": "⚠️ 更新至 v{target} 失败 — 系统已回滚至 v{current}。",
    "updater.not_init": "⚠️ 更新服务尚未初始化。",
    "updater.later_toast": "已推迟 v{version} 的更新提醒。",
    "updater.later_msg": "⏸ 已推迟更新至 **v{version}**。您随时可在“状态”菜单中发起更新。",
    "updater.downloading_toast": "开始下载 v{version}…",
    "updater.downloading_msg": "⏳ **正在下载 Telegram Most v{version}…**\n正在验证 SHA-256 校验和。",
    "updater.inactive": "⚠️ 更新服务未激活。",
    "updater.no_metadata": "⚠️ 无法获取发布版本元数据。",
    "updater.ready_applying": "✅ 安装包 **v{version}** 已下载并通过 SHA-256 校验。\n🔄 正在平滑停止桥接并应用更新（约 5–10 秒）…",
    "updater.error_msg": "❌ **更新出错：** {error}",

    # --- UserbotWatcher Errors ---
    "watcher.err_offline": "Userbot 未连接到 MTProto。",
    "watcher.err_inactive": "Userbot 未激活。",
    "watcher.err_rate_limit": "已触发发送频率限制 (TokenBucket 冷却中)。",
    "watcher.err_invalid_recipient": "无法解析接收人 '{target}'。",
    "watcher.err_self_reaction": "已拦截对本人消息添加回应的尝试 (Anti-Self-Target)。",
    "watcher.err_self_message": "已拦截发送至收藏夹 / 账号本人的消息 (Anti-Self-Target)。",
    "watcher.err_flood_wait": "触发 Telegram FloodWait 限流（需等待 {seconds} 秒）。",

    # --- Hermes Agent Backend (v1.5.1+) ---
    "gui.bridge_backend": "智能体后端：",
    "gui.hermes_profile": "Hermes 配置集：",
    "cmd.profile": "👤 Hermes 配置集",
    "cmd.model": "🧠 Hermes 模型",
    "cmd.kb": "⌨️ 显示/隐藏键盘",
    "tg.hermes_new_chat": "新对话",
    "tg.hermes_new_chat_btn": "➕ 新建 Hermes 对话",
    "tg.hermes_new_chat_msg": "✨ 已开启 Hermes 新对话模式。您的下一条消息将创建全新的会话。",
    "tg.hermes_err": "⚠️ Hermes 出错：{error}",
    "tg.hermes_profile_btn": "👤 配置集: {profile}",
    "tg.hermes_model_btn": "🧠 模型",
    "tg.hermes_profile_menu": "👤 **选择 Hermes 配置集**\n当前配置集：`{profile}`\n\n请选择：",
    "tg.hermes_profile_switched": "✅ Hermes 配置集已切换为 `{profile}`。\n请在下方选择该配置集的对话：",
    "tg.hermes_model_loading": "⏳ 正在加载 Hermes 模型目录 (`{profile}`)…",
    "tg.hermes_model_providers_title": "🧠 **Hermes 模型设置 ({profile})**\n当前模型：`{model}`\n提供方：`{provider}`\n\n请选择提供方：",
    "tg.hermes_model_list_title": "🧠 **{provider} 模型列表** ({profile})\n当前：`{model}`\n\n请选择模型：",
    "tg.hermes_model_switched": "✅ 已更新配置集 `{profile}` 的模型：\n• 提供方：`{provider}`\n• 模型：`{model}`\n*(已同步写入 Hermes config.yaml)*",
    "tg.hermes_only_cmd": "ℹ️ 此命令仅适用于使用 Hermes 后端的桥接。",
    "tg.watch_antigravity_only": "ℹ️ 私聊监控（/watch）仅在 Antigravity 话题中可用。",
    "tg.btn_close": "✖️ 关闭",
    "tg.panel_closed": "✖️ 面板已关闭。",
    "tg.kb_hide": "🔽 隐藏",
    "tg.kb_hidden_msg": "🔽 底部键盘已隐藏。所有命令仍可在左下角“菜单”中使用，或发送 /kb 重新显示。",
    "tg.kb_shown_msg": "⌨️ 底部键盘已显示。",
    "tg.btn_toggle_kb_show": "⌨️ 显示底部键盘",
    "tg.btn_toggle_kb_hide": "🔽 隐藏底部键盘",
    "tg.status_hermes_block": "• Hermes 配置集：`{profile}`\n• 当前模型：`{model}` (`{provider}`)\n",
    "tg.status_agent_hermes": "🤖 Hermes（配置：{profile}）",
    "tg.status_agent_antigravity": "⚡ Antigravity",
    "tg.status_model_line": "• 模型：{model}（{provider}）\n",
    "tg.chat_choose_scoped": "{agent} — 请选择活动对话：",
    "cmd.topics": "🧵 代理话题（统一机器人）",
    "tg.btn_topics": "🧵 代理话题",
    "tg.topics_menu_title": "🧵 **Telegram 话题（单机器人多代理）**\n{route_info}\n\n每个话题都会为其绑定的代理与配置集保留独立对话历史。",
    "tg.topics_auto_btn": "✨ 自动创建话题 (Antigravity + Hermes)",
    "tg.topics_bind_ag_btn": "⚡ 将此话题绑定到 Antigravity",
    "tg.topics_bind_hermes_btn": "🤖 绑定到 Hermes ({profile})",
    "tg.topics_created_ok": "✅ **已在机器人聊天中创建话题：**\n{list}\n\n打开任意话题直接发送消息，不同代理的回复将完全隔离。",
    "tg.topics_need_botfather": "⚠️ **Telegram 拒绝创建话题：** `{error}`\n\n请先为该机器人启用话题模式：\n1. 打开 **@BotFather** 并点击左下角蓝色 **Open** 按钮（BotFather 小程序）。\n2. 选择此机器人 → **Bot Settings** → 开启 **Threaded Mode**。\n3. 再次点击自动创建话题。",
    "tg.topics_bound_ok": "✅ 当前话题已绑定至：`{target}`。",
    "tg.topics_not_in_topic": "ℹ️ 请先进入一个具体话题（或使用自动创建话题）。",
    "tg.hermes_working_progress": "⏳ Hermes (`{profile}`) 仍在处理中（步数：{steps}，约 {mins} 分钟）…",
    "tg.hermes_waiting_extended": "⏳ Hermes (`{profile}`) 仍在运行并生成回复（约 {mins} 分钟）— 已延长等待（+{ext_mins} 分钟）…",
    "tg.hermes_request_accepted": "⏳ 请求已发送给 Hermes (`{profile}`)，正在等待回复…",
}
