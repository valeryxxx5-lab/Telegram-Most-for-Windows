import webbrowser
"""
Settings Window for Telegram Most for Windows.
Modern Windows 11 styled interface (Fluent Dark Theme) with tabbed navigation,
bot token validator, auto-discovery of brain sessions, and live log viewer.
"""

import os
from pathlib import Path
import sys
import logging
import threading
import queue
import time
import asyncio
from typing import Optional, Callable, Any

from src.config_manager import ConfigManager
from src.services.hermes_backend import HermesBackend
from src.services.updater import __version__ as APP_VERSION
from src.utils.autostart import AutostartManager
from src.ui.log_viewer import GLOBAL_LOG_HANDLER
from src.i18n import t, SUPPORTED_LANGUAGES, LANGUAGE_CODES, get_language

logger = logging.getLogger("TelegramMost.SettingsWindow")

class SettingsWindow:
    """Manages the graphical configuration window and log viewer."""

    def __init__(
        self,
        config_manager: ConfigManager,
        on_save_callback: Optional[Callable[[], None]] = None,
        gui_queue: Optional[queue.Queue] = None,
        app: Optional[Any] = None
    ):
        self.config = config_manager
        self.on_save_callback = on_save_callback
        self.root = None
        self._is_open = False
        self.gui_queue = gui_queue or queue.Queue()
        self.app = app
        
        self.bridges = self.config.get_bridges()
        self.current_bridge_id = self.bridges[0]["id"] if self.bridges else "default"
        self._bridge_form_cache = {}
        self._btn_save = None

        # Media Library state (v1.2.0)
        media_cfg = self.config.get("media_library", {})
        default_dirs = [str(Path.home() / "Videos"), str(Path.home() / "Downloads")]
        self._media_dirs = list(media_cfg.get("directories", default_dirs))
        self.var_media_fullscreen = None
        self.listbox_media_dirs = None
        self._notebook = None
        self._ui_rendered_lang = get_language()

    def run_mainloop(self, shutdown_event: threading.Event) -> None:
        import tkinter as tk
        from tkinter import ttk, messagebox, filedialog
        self._create_gui()
        
        self.root.withdraw()

        def check_queue():
            if shutdown_event.is_set():
                self.root.quit()
                return
            try:
                while True:
                    cmd, data = self.gui_queue.get_nowait()
                    if cmd == 'show':
                        self._show()
                    elif cmd == 'quit':
                        self.root.quit()
                        return
                    elif cmd == 'log':
                        self._append_log_record_ui(data)
                    elif cmd == 'active_chat_changed':
                        if hasattr(self, 'var_conv_id'):
                            self.var_conv_id.set(str(data))
                            self._refresh_conversation_list()
                    elif cmd == 'token_status':
                        text, color = data
                        if hasattr(self, 'lbl_token_status') and self.lbl_token_status:
                            self.lbl_token_status.configure(text=text, foreground=color)
                    elif cmd == 'do_save':
                        self._finish_save(data)
                    elif cmd == 'show_error':
                        self._show_save_error(data)
                    elif cmd == 'update_status_label':
                        if hasattr(self, 'lbl_update_status') and self.lbl_update_status:
                            self.lbl_update_status.configure(text=str(data))
                    elif cmd == 'update_available_info':
                        self._available_update_info = data
                        if hasattr(self, 'btn_install_upd') and self.btn_install_upd:
                            if data:
                                self.btn_install_upd.configure(
                                    text=t("gui.upd_install_now", version=data.version),
                                    state="normal",
                                )
                                if not self.btn_install_upd.winfo_ismapped():
                                    self.btn_install_upd.pack(side="left", padx=(8, 0))
                            else:
                                if self.btn_install_upd.winfo_ismapped():
                                    self.btn_install_upd.pack_forget()
                    elif cmd == 'language_changed':
                        if self.root and data != self._ui_rendered_lang:
                            self._rebuild_ui_for_language()
            except queue.Empty:
                pass
            self.root.after(100, check_queue)
            
        self.root.after(100, check_queue)
        self.root.mainloop()

    def _show(self) -> None:
        if self._is_open and self.root:
            try:
                self.root.deiconify()
                self.root.lift()
                self.root.focus_force()
                return
            except Exception:
                pass
        if self.root:
            self.root.deiconify()
            self.root.lift()
            self.root.focus_force()
            self._is_open = True

    def _create_gui(self) -> None:
        import tkinter as tk

        self.root = tk.Tk()
        screen_w = self.root.winfo_screenwidth()
        screen_h = self.root.winfo_screenheight()
        win_w = min(940, max(820, screen_w - 80))
        win_h = min(940, max(680, screen_h - 80))
        self.root.geometry(f"{win_w}x{win_h}")
        self.root.minsize(780, 620)

        # Apply dark theme styling
        self._setup_styles(self.root)
        self._build_all_widgets(active_tab_idx=0)
        self.root.protocol("WM_DELETE_WINDOW", self._on_close_to_tray)

    def _build_all_widgets(self, active_tab_idx: int = 0) -> None:
        import tkinter as tk
        from tkinter import ttk

        self._ui_rendered_lang = get_language()
        self.root.title(t("gui.window_title", version=APP_VERSION))

        # Bottom Action Bar - Packed FIRST with side="bottom" so it is NEVER clipped!
        bottom_bar = ttk.Frame(self.root)
        bottom_bar.pack(fill="x", side="bottom", padx=16, pady=(6, 10))

        # Language Selector on the left of bottom bar (always accessible)
        ttk.Label(bottom_bar, text=t("gui.language_label"), font=("Segoe UI", 9, "bold")).pack(side="left", padx=(0, 6))
        lang_labels = [SUPPORTED_LANGUAGES[c] for c in LANGUAGE_CODES]
        cur_lang_code = self.config.get_language() if hasattr(self.config, "get_language") else get_language()
        cur_label = SUPPORTED_LANGUAGES.get(cur_lang_code, SUPPORTED_LANGUAGES["ru"])
        self.var_language = tk.StringVar(value=cur_label)
        self.combo_language = ttk.Combobox(
            bottom_bar,
            textvariable=self.var_language,
            values=lang_labels,
            state="readonly",
            width=18,
        )
        self.combo_language.pack(side="left")
        self.combo_language.bind("<<ComboboxSelected>>", self._on_language_selected)

        btn_save = ttk.Button(
            bottom_bar,
            text=t("gui.save_apply"),
            style="Accent.TButton",
            command=self._on_save
        )
        self._btn_save = btn_save
        btn_save.pack(side="right", padx=(8, 0))

        btn_close = ttk.Button(
            bottom_bar,
            text=t("gui.hide_to_tray"),
            command=self._on_close_to_tray
        )
        btn_close.pack(side="right")

        # Notebook (Tabs) - Takes remaining space above bottom_bar
        notebook = ttk.Notebook(self.root)
        notebook.pack(fill="both", expand=True, padx=12, pady=(12, 6))
        self._notebook = notebook

        tab_settings = ttk.Frame(notebook)
        tab_gateway = ttk.Frame(notebook)
        tab_remote = ttk.Frame(notebook)
        tab_medialib = ttk.Frame(notebook)
        tab_logs = ttk.Frame(notebook)

        notebook.add(tab_settings, text=t("gui.tab_settings"))
        notebook.add(tab_gateway, text=t("gui.tab_gateway"))
        notebook.add(tab_remote, text=t("gui.tab_remote"))
        notebook.add(tab_medialib, text=t("gui.tab_medialib"))
        notebook.add(tab_logs, text=t("gui.tab_logs"))

        self._build_settings_tab(tab_settings)
        self._build_gateway_tab(tab_gateway)
        self._build_remote_tab(tab_remote)
        self._build_medialibrary_tab(tab_medialib)
        self._build_logs_tab(tab_logs)

        self._refresh_conversation_list()
        self._load_bridge_to_form(self.current_bridge_id)

        try:
            if 0 <= active_tab_idx < 5:
                notebook.select(active_tab_idx)
        except Exception:
            pass

    def _on_language_selected(self, event=None) -> None:
        selected_label = self.var_language.get() if hasattr(self, "var_language") else ""
        target_code = next((c for c, lbl in SUPPORTED_LANGUAGES.items() if lbl == selected_label), "ru")
        if hasattr(self.config, "set_language"):
            self.config.set_language(target_code, auto_save=True)
        if target_code != self._ui_rendered_lang:
            self._rebuild_ui_for_language()

    def _rebuild_ui_for_language(self) -> None:
        if not self.root:
            return
        active_idx = 0
        try:
            if self._notebook:
                active_idx = self._notebook.index(self._notebook.select())
        except Exception:
            active_idx = 0

        try:
            self._save_current_form_to_cache()
        except Exception:
            pass

        GLOBAL_LOG_HANDLER.remove_listener(self._queue_log_record)
        for child in list(self.root.winfo_children()):
            try:
                child.destroy()
            except Exception:
                pass
        self._build_all_widgets(active_tab_idx=active_idx)

    def _setup_styles(self, root) -> None:
        import tkinter as tk
        from tkinter import ttk

        root.configure(bg="#202020")
        style = ttk.Style(root)
        style.theme_use("clam")

        style.configure("TFrame", background="#202020")
        style.configure("TLabel", background="#202020", foreground="#F0F0F0", font=("Segoe UI", 10))
        style.configure("Title.TLabel", font=("Segoe UI", 12, "bold"), foreground="#0078D4")
        style.configure("Header.TLabel", font=("Segoe UI", 14, "bold"), foreground="#FFFFFF")
        style.configure("Hint.TLabel", font=("Segoe UI", 9), foreground="#AAAAAA")

        style.configure("TCheckbutton", background="#202020", foreground="#E0E0E0", font=("Segoe UI", 10))
        style.configure("TButton", font=("Segoe UI", 10), padding=6)
        style.configure("Accent.TButton", font=("Segoe UI", 10, "bold"), foreground="#FFFFFF", background="#0078D4")

        style.configure("TLabelframe", background="#202020", foreground="#E0E0E0", bordercolor="#3A3A3A")
        style.configure("TLabelframe.Label", background="#202020", foreground="#0078D4", font=("Segoe UI", 10, "bold"))

        style.configure("TNotebook", background="#202020", tabmargins=[2, 5, 2, 0])
        style.configure("TNotebook.Tab", background="#2D2D2D", foreground="#E0E0E0", padding=[10, 5], font=("Segoe UI", 10))
        style.map("TNotebook.Tab", background=[("selected", "#0078D4")], foreground=[("selected", "#FFFFFF")])

    def _build_settings_tab(self, parent) -> None:
        import tkinter as tk
        from tkinter import ttk, messagebox

        canvas = tk.Canvas(parent, bg="#202020", highlightthickness=0, borderwidth=0)
        vscroll = ttk.Scrollbar(parent, orient="vertical", command=canvas.yview)
        canvas.configure(yscrollcommand=vscroll.set)
        vscroll.pack(side="right", fill="y")
        canvas.pack(side="left", fill="both", expand=True)

        scroll_body = ttk.Frame(canvas)
        win_id = canvas.create_window((0, 0), window=scroll_body, anchor="nw")

        def _on_body_configure(event):
            canvas.configure(scrollregion=canvas.bbox("all"))

        def _on_canvas_configure(event):
            canvas.itemconfigure(win_id, width=event.width)

        def _on_mousewheel(event):
            if scroll_body.winfo_reqheight() > canvas.winfo_height():
                canvas.yview_scroll(int(-1 * (event.delta / 120)), "units")

        def _bind_wheel(event):
            canvas.bind_all("<MouseWheel>", _on_mousewheel)

        def _unbind_wheel(event):
            canvas.unbind_all("<MouseWheel>")

        scroll_body.bind("<Configure>", _on_body_configure)
        canvas.bind("<Configure>", _on_canvas_configure)
        canvas.bind("<Enter>", _bind_wheel)
        canvas.bind("<Leave>", _unbind_wheel)
        canvas.bind("<Destroy>", _unbind_wheel)

        # Title Banner
        lbl_head = ttk.Label(scroll_body, text=t("gui.bridge_header"), style="Header.TLabel")
        lbl_head.pack(anchor="w", padx=16, pady=(10, 2))
        lbl_sub = ttk.Label(scroll_body, text=t("gui.bridge_sub"), style="Hint.TLabel")
        lbl_sub.pack(anchor="w", padx=16, pady=(0, 8))

        content = ttk.Frame(scroll_body)
        content.pack(fill="both", expand=True, padx=16)
        content.columnconfigure(0, weight=1)

        # 0. Bridge Selector
        bridge_selector_frame = ttk.Frame(content)
        bridge_selector_frame.grid(row=0, column=0, columnspan=2, sticky="ew", pady=(0, 8))
        
        ttk.Label(bridge_selector_frame, text=t("gui.select_bridge")).pack(side="left", padx=(0, 8))
        
        self.var_bridge_selector = tk.StringVar()
        self.bridge_selector_combo = ttk.Combobox(bridge_selector_frame, textvariable=self.var_bridge_selector, state="readonly", width=30)
        self.bridge_selector_combo.pack(side="left", padx=(0, 8))
        self.bridge_selector_combo.bind("<<ComboboxSelected>>", self._on_bridge_selected)
        
        btn_add_bridge = ttk.Button(bridge_selector_frame, text=t("gui.btn_add"), command=self._on_add_bridge)
        btn_add_bridge.pack(side="left", padx=(0, 4))
        
        self.btn_del_bridge = ttk.Button(bridge_selector_frame, text=t("gui.btn_del"), command=self._on_delete_bridge)
        self.btn_del_bridge.pack(side="left")
        
        self._update_bridge_selector()

        # 1. Bot Token
        tok_hdr_frame = ttk.Frame(content)
        tok_hdr_frame.grid(row=1, column=0, columnspan=2, sticky="ew", pady=(2, 1))
        ttk.Label(tok_hdr_frame, text=t("gui.token_label"), style="Title.TLabel").pack(side="left")
        btn_tok_help = ttk.Button(tok_hdr_frame, text=t("gui.btn_token_help"), command=self._show_token_help)
        btn_tok_help.pack(side="right")
        token_frame = ttk.Frame(content)
        token_frame.grid(row=2, column=0, columnspan=2, sticky="ew", pady=(0, 4))

        self.var_token = tk.StringVar()
        self.entry_token = ttk.Entry(token_frame, textvariable=self.var_token, show="•", font=("Consolas", 10))
        self.entry_token.pack(side="left", fill="x", expand=True, padx=(0, 8))
        self._setup_entry_clipboard_and_menu(self.entry_token)

        self.var_show_token = tk.BooleanVar(value=False)
        chk_show = ttk.Checkbutton(token_frame, text=t("gui.show"), variable=self.var_show_token, command=self._toggle_token_visibility)
        chk_show.pack(side="left", padx=(0, 8))

        btn_test_token = ttk.Button(token_frame, text=t("gui.btn_test_token"), command=self._test_token_api)
        btn_test_token.pack(side="left")

        self.lbl_token_status = ttk.Label(content, text="", style="Hint.TLabel")
        self.lbl_token_status.grid(row=3, column=0, columnspan=2, sticky="w", pady=(0, 4))
        
        # Bridge Enabled Checkbox
        self.var_bridge_enabled = tk.BooleanVar(value=True)
        self.chk_bridge_enabled = ttk.Checkbutton(content, text=t("gui.bridge_enabled"), variable=self.var_bridge_enabled)
        self.chk_bridge_enabled.grid(row=4, column=0, sticky="w", pady=(0, 4))
        
        # Bridge Name & Agent Backend
        name_block = ttk.Frame(content)
        name_block.grid(row=5, column=0, columnspan=2, sticky="ew", pady=(0, 4))
        name_frame = ttk.Frame(name_block)
        name_frame.pack(fill="x", pady=(0, 4))
        ttk.Label(name_frame, text=t("gui.bridge_name")).pack(side="left", padx=(0, 8))
        self.var_bridge_name = tk.StringVar()
        ttk.Entry(name_frame, textvariable=self.var_bridge_name).pack(side="left", fill="x", expand=True)

        backend_row = ttk.Frame(name_block)
        backend_row.pack(fill="x")
        ttk.Label(backend_row, text=t("gui.bridge_backend")).pack(side="left", padx=(0, 8))
        self.var_backend_type = tk.StringVar(value="antigravity")
        self.combo_backend = ttk.Combobox(
            backend_row,
            textvariable=self.var_backend_type,
            values=["antigravity", "hermes"],
            state="readonly",
            width=13,
        )
        self.combo_backend.pack(side="left", padx=(0, 14))
        ttk.Label(backend_row, text=t("gui.hermes_profile")).pack(side="left", padx=(0, 8))
        self.var_hermes_profile = tk.StringVar(value="default")
        self.combo_hermes_profile = ttk.Combobox(
            backend_row,
            textvariable=self.var_hermes_profile,
            values=HermesBackend().list_profiles(),
            state="disabled",
            width=14,
        )
        self.combo_hermes_profile.pack(side="left")
        self.combo_backend.bind("<<ComboboxSelected>>", self._on_backend_changed)
        self.combo_hermes_profile.bind("<<ComboboxSelected>>", lambda _e: self._refresh_conversation_list())

        # 2. Allowed User ID
        uid_hdr_frame = ttk.Frame(content)
        uid_hdr_frame.grid(row=6, column=0, columnspan=2, sticky="ew", pady=(2, 1))
        ttk.Label(uid_hdr_frame, text=t("gui.uid_label"), style="Title.TLabel").pack(side="left")
        btn_uid_info = ttk.Button(uid_hdr_frame, text=t("gui.btn_uid_help"), command=self._show_uid_help)
        btn_uid_info.pack(side="right")
        uid_frame = ttk.Frame(content)
        uid_frame.grid(row=7, column=0, columnspan=2, sticky="ew", pady=(0, 4))

        self.var_user_id = tk.StringVar(value=str(self.config.allowed_user_id or ""))
        entry_uid = ttk.Entry(uid_frame, textvariable=self.var_user_id, font=("Consolas", 10))
        entry_uid.pack(side="left", fill="x", expand=True, padx=(0, 8))
        self.entry_uid = entry_uid
        self._setup_entry_clipboard_and_menu(self.entry_uid)

        btn_uid_help = ttk.Button(uid_frame, text="ℹ️ ID?", width=6, command=self._show_uid_help)
        btn_uid_help.pack(side="left", padx=(0, 4))

        btn_uid_pair = ttk.Button(uid_frame, text=t("gui.btn_quick_pair"), command=self._on_quick_pair)
        btn_uid_pair.pack(side="left")

        # 3. Conversation ID
        conv_hdr_frame = ttk.Frame(content)
        conv_hdr_frame.grid(row=8, column=0, columnspan=2, sticky="ew", pady=(2, 1))
        ttk.Label(conv_hdr_frame, text=t("gui.conv_label"), style="Title.TLabel").pack(side="left")
        btn_conv_info = ttk.Button(conv_hdr_frame, text=t("gui.btn_conv_help"), command=self._show_conversation_help)
        btn_conv_info.pack(side="right")
        conv_frame = ttk.Frame(content)
        conv_frame.grid(row=9, column=0, columnspan=2, sticky="ew", pady=(0, 2))

        self.var_conv_id = tk.StringVar()
        self.entry_conv = ttk.Combobox(conv_frame, textvariable=self.var_conv_id, font=("Consolas", 10))
        self.entry_conv.pack(side="left", fill="x", expand=True, padx=(0, 8))
        self._setup_entry_clipboard_and_menu(self.entry_conv)

        btn_refresh_conv = ttk.Button(conv_frame, text=t("gui.btn_conv_list"), command=self._refresh_conversation_list)
        btn_refresh_conv.pack(side="left", padx=(0, 4))

        btn_find_conv = ttk.Button(conv_frame, text=t("gui.btn_conv_latest"), command=self._auto_find_conversation)
        btn_find_conv.pack(side="left")

        lbl_conv_hint = ttk.Label(content, text=t("gui.conv_hint"), style="Hint.TLabel")
        lbl_conv_hint.grid(row=10, column=0, columnspan=2, sticky="w", pady=(0, 4))

        # 4. Checkboxes
        opts_frame = ttk.Frame(content)
        opts_frame.grid(row=11, column=0, columnspan=2, sticky="w", pady=(4, 6))

        self.var_autostart = tk.BooleanVar(value=AutostartManager.is_autostart_enabled() or self.config.get("auto_start_with_windows", True))
        chk_autostart = ttk.Checkbutton(opts_frame, text=t("gui.opt_autostart"), variable=self.var_autostart)
        chk_autostart.pack(anchor="w", pady=1)

        self.var_minimized = tk.BooleanVar(value=self.config.get("start_minimized_to_tray", True))
        chk_min = ttk.Checkbutton(opts_frame, text=t("gui.opt_minimized"), variable=self.var_minimized)
        chk_min.pack(anchor="w", pady=1)

        self.var_voice = tk.BooleanVar(value=self.config.voice_enabled)
        chk_voice = ttk.Checkbutton(opts_frame, text=t("gui.opt_voice"), variable=self.var_voice)
        chk_voice.pack(anchor="w", pady=1)

        lbl_pot = ttk.Label(opts_frame, text=t("gui.opt_remote_hint"), style="Hint.TLabel")
        lbl_pot.pack(anchor="w", pady=(2, 2))

        # --- Auto-Updater Block ---
        upd_frame = ttk.LabelFrame(content, text=t("gui.upd_group"), style="TLabelframe", padding=(10, 6))
        upd_frame.grid(row=12, column=0, columnspan=2, sticky="ew", pady=(4, 14))

        upd_cfg = self.config.get("updater", {})
        self.var_auto_update = tk.BooleanVar(value=bool(upd_cfg.get("auto_check_enabled", True)))
        chk_upd = ttk.Checkbutton(
            upd_frame,
            text=t("gui.upd_auto_check"),
            variable=self.var_auto_update,
            command=self._on_toggle_auto_update,
        )
        chk_upd.pack(anchor="w", pady=(0, 4))

        btn_row = ttk.Frame(upd_frame)
        btn_row.pack(fill="x")
        self.btn_check_upd = ttk.Button(btn_row, text=t("gui.upd_check_now"), command=self._on_manual_check_update)
        self.btn_check_upd.pack(side="left")

        cached_upd = (
            self.app.updater.get_cached_update()
            if getattr(self, "app", None) and getattr(self.app, "updater", None)
            else None
        )
        self._available_update_info = cached_upd
        self.btn_install_upd = ttk.Button(
            btn_row,
            text=t("gui.upd_install_now", version=cached_upd.version) if cached_upd else "",
            style="Accent.TButton",
            command=self._on_install_update_clicked,
        )
        if cached_upd:
            self.btn_install_upd.pack(side="left", padx=(8, 0))

        self.lbl_update_status = ttk.Label(
            upd_frame,
            text=t("gui.upd_status_found", version=cached_upd.version) if cached_upd else t("gui.upd_status_idle"),
            style="Hint.TLabel",
        )
        self.lbl_update_status.pack(anchor="w", pady=(4, 0))

    def _on_toggle_auto_update(self) -> None:
        val = self.var_auto_update.get() if hasattr(self, 'var_auto_update') else True
        if getattr(self, "app", None) and getattr(self.app, "updater", None):
            self.app.updater.set_auto_check_enabled(val)

    def _on_manual_check_update(self) -> None:
        if hasattr(self, 'lbl_update_status') and self.lbl_update_status:
            self.lbl_update_status.configure(text=t("gui.upd_status_checking"))
        def _bg():
            found_info = None
            try:
                if getattr(self, "app", None) and getattr(self.app, "updater", None):
                    info = self.app.updater.check_for_updates_sync(manual=True)
                    found_info = info
                    txt = t("gui.upd_status_found", version=info.version) if info else t("gui.upd_status_latest")
                else:
                    txt = t("gui.upd_status_inactive")
            except Exception as ex:
                txt = t("gui.upd_status_error", error=ex)
            self.gui_queue.put(('update_status_label', txt))
            self.gui_queue.put(('update_available_info', found_info))
        threading.Thread(target=_bg, daemon=True).start()

    def _on_install_update_clicked(self) -> None:
        from tkinter import messagebox
        info = getattr(self, "_available_update_info", None)
        updater = getattr(self.app, "updater", None) if getattr(self, "app", None) else None
        if not info or not updater:
            return

        if hasattr(self, 'btn_install_upd') and self.btn_install_upd:
            self.btn_install_upd.configure(state="disabled")
        if hasattr(self, 'btn_check_upd') and self.btn_check_upd:
            self.btn_check_upd.configure(state="disabled")
        self.gui_queue.put(('update_status_label', t("gui.upd_downloading", version=info.version, pct=0)))

        def _install_worker():
            try:
                def _on_prog(downloaded: int, total: int):
                    pct = int((downloaded * 100) / total) if total > 0 else 0
                    self.gui_queue.put((
                        'update_status_label',
                        t("gui.upd_downloading", version=info.version, pct=min(100, max(0, pct))),
                    ))

                zip_path = updater.download_and_verify_sync(info, progress_callback=_on_prog)
                self.gui_queue.put(('update_status_label', t("gui.upd_applying", version=info.version)))
                primary_bridge = None
                if getattr(self, "app", None) and hasattr(self.app, "_get_primary_bridge"):
                    primary_bridge = self.app._get_primary_bridge(require_active=True) or self.app._get_primary_bridge(require_active=False)
                cfg = getattr(self, "config_manager", None) or getattr(getattr(self, "app", None), "config_manager", None)
                launch_kw = {"target_version": info.version}
                allowed_uid = getattr(cfg, "allowed_user_id", None) if cfg else None
                if allowed_uid:
                    launch_kw["notify_chat_id"] = allowed_uid
                if primary_bridge and getattr(primary_bridge, "bridge_id", None):
                    launch_kw["notify_bridge_id"] = primary_bridge.bridge_id
                updater.launch_installer_and_shutdown(zip_path, **launch_kw)
            except Exception as ex:
                err_txt = t("gui.upd_status_error", error=ex)
                self.gui_queue.put(('update_status_label', err_txt))
                if self.root and self.root.winfo_exists():
                    def _restore(msg=str(ex)):
                        if hasattr(self, 'btn_check_upd') and self.btn_check_upd:
                            self.btn_check_upd.configure(state="normal")
                        if hasattr(self, 'btn_install_upd') and self.btn_install_upd:
                            self.btn_install_upd.configure(state="normal")
                        messagebox.showerror(t("gui.err_title"), msg)
                    self.root.after(0, _restore)

        threading.Thread(target=_install_worker, daemon=True, name="GuiUpdateInstaller").start()

    def _build_gateway_tab(self, parent) -> None:
        import tkinter as tk
        from tkinter import ttk, messagebox

        container = ttk.Frame(parent)
        container.pack(fill="both", expand=True, padx=16, pady=12)

        # Header
        ttk.Label(container, text=t("gui.gw_header"), style="Title.TLabel", font=("Segoe UI", 11, "bold")).pack(anchor="w", pady=(0, 2))
        ttk.Label(container, text=t("gui.gw_sub"), style="Hint.TLabel").pack(anchor="w", pady=(0, 10))

        # User Friendly Guidance Card
        note_card = ttk.Frame(container, style="Card.TFrame", padding=10)
        note_card.pack(fill="x", pady=(0, 10))
        
        note_top = ttk.Frame(note_card)
        note_top.pack(fill="x")
        ttk.Label(
            note_top,
            text=t("gui.gw_note_title"),
            font=("Segoe UI", 10, "bold"),
            foreground="#98c379"
        ).pack(side="left")
        ttk.Button(note_top, text=t("gui.gw_btn_help"), command=self._show_gateway_help).pack(side="right")
        
        ttk.Label(
            note_card,
            text=t("gui.gw_note_body"),
            font=("Segoe UI", 9),
            foreground="#dcdfe4"
        ).pack(anchor="w", pady=(4, 0))

        # Status block
        status_frame = ttk.LabelFrame(container, text=t("gui.gw_status_group"))
        status_frame.pack(fill="x", pady=(0, 5), padx=2)

        port = getattr(self.config, "gateway_port", 41782)
        if self.app and getattr(self.app, "gateway_port", None):
            port = self.app.gateway_port

        row1 = ttk.Frame(status_frame)
        row1.pack(fill="x", padx=10, pady=6)
        ttk.Label(row1, text=t("gui.gw_server_status"), font=("Segoe UI", 9, "bold")).pack(side="left")
        ttk.Label(row1, text=t("gui.gw_server_active"), foreground="#4ec9b0", font=("Segoe UI", 9, "bold")).pack(side="left")

        row2 = ttk.Frame(status_frame)
        row2.pack(fill="x", padx=10, pady=(0, 6))
        ttk.Label(row2, text=t("gui.gw_port_info", port=port), font=("Segoe UI", 9)).pack(side="left")

        # Bearer Token block
        token_frame = ttk.LabelFrame(container, text=t("gui.gw_token_group"))
        token_frame.pack(fill="x", pady=(0, 5), padx=2)

        t_row = ttk.Frame(token_frame)
        t_row.pack(fill="x", padx=10, pady=6)

        token_val = getattr(self.config, "gateway_token", "") or "gateway-local-token"
        var_gw_token = tk.StringVar(value=token_val)
        entry_gw_token = ttk.Entry(t_row, textvariable=var_gw_token, show="•", font=("Consolas", 9), state="readonly")
        entry_gw_token.pack(side="left", fill="x", expand=True, padx=(0, 8))

        def copy_gw_token():
            try:
                self.root.clipboard_clear()
                self.root.clipboard_append(token_val)
                self.root.update()
                messagebox.showinfo(t("gui.gw_token_copied_title"), t("gui.gw_token_copied_msg"))
            except Exception:
                pass

        btn_cp_tok = ttk.Button(t_row, text=t("gui.gw_copy_token"), command=copy_gw_token)
        btn_cp_tok.pack(side="left")

        # MCP Proxy block
        mcp_frame = ttk.LabelFrame(container, text=t("gui.gw_mcp_group"))
        mcp_frame.pack(fill="x", pady=(0, 5), padx=2)

        m_row = ttk.Frame(mcp_frame)
        m_row.pack(fill="x", padx=10, pady=6)
        ttk.Label(m_row, text=t("gui.gw_stdio_cmd")).pack(side="left", padx=(0, 6))
        e_cmd = ttk.Entry(m_row, font=("Consolas", 9))
        e_cmd.insert(0, "python -m src.mcp.stdio_server")
        e_cmd.configure(state="readonly")
        e_cmd.pack(side="left", fill="x", expand=True, padx=(0, 8))

        def copy_mcp_config():
            cfg_snippet = '{\n  "mcpServers": {\n    "telegram-most": {\n      "command": "python",\n      "args": ["-m", "src.mcp.stdio_server"],\n      "cwd": "' + str(self.config.base_dir).replace('\\', '/') + '"\n    }\n  }\n}'
            try:
                self.root.clipboard_clear()
                self.root.clipboard_append(cfg_snippet)
                self.root.update()
                messagebox.showinfo(t("gui.gw_mcp_copied_title"), t("gui.gw_mcp_copied_msg"))
            except Exception:
                pass

        btn_cp_mcp = ttk.Button(m_row, text=t("gui.gw_copy_mcp"), command=copy_mcp_config)
        btn_cp_mcp.pack(side="left")

        # Endpoints block
        ep_frame = ttk.LabelFrame(container, text=t("gui.gw_endpoints_group"))
        ep_frame.pack(fill="x", padx=2)

        eps = [
            ("POST", f"http://127.0.0.1:{port}/api/v1/bridges/{{id}}/outbox", t("gui.gw_ep_outbox")),
            ("POST", f"http://127.0.0.1:{port}/api/v1/bridges/{{id}}/stream", t("gui.gw_ep_stream")),
            ("POST", f"http://127.0.0.1:{port}/api/v1/bridges/{{id}}/wait_message", t("gui.gw_ep_wait")),
            ("GET",  f"http://127.0.0.1:{port}/health", t("gui.gw_ep_health"))
        ]

        for method, url, desc in eps:
            r = ttk.Frame(ep_frame)
            r.pack(fill="x", padx=10, pady=2)
            ttk.Label(r, text=method, font=("Consolas", 8, "bold"), width=6, foreground="#569cd6").pack(side="left")
            ttk.Label(r, text=url, font=("Consolas", 8), foreground="#dcdcaa").pack(side="left", padx=(0, 8))
            ttk.Label(r, text=f"— {desc}", font=("Segoe UI", 8), foreground="#9cdcfe").pack(side="left")

    def _build_remote_tab(self, parent) -> None:
        import tkinter as tk
        from tkinter import ttk, messagebox
        from src.services.potplayer_controller import PotPlayerController
        from src.services.system_media_controller import SystemMediaController

        pot = PotPlayerController()
        sysmed = SystemMediaController()

        container = ttk.Frame(parent)
        container.pack(fill="both", expand=True, padx=16, pady=12)

        # Header
        ttk.Label(container, text=t("gui.rem_header"), style="Title.TLabel", font=("Segoe UI", 11, "bold")).pack(anchor="w", pady=(0, 2))
        ttk.Label(container, text=t("gui.rem_sub"), style="Hint.TLabel").pack(anchor="w", pady=(0, 8))

        # --- Section 1: PotPlayer ---
        pot_frame = ttk.LabelFrame(container, text=t("gui.rem_pot_group"))
        pot_frame.pack(fill="x", pady=(0, 4), padx=2)

        pot_st_row = ttk.Frame(pot_frame)
        pot_st_row.pack(fill="x", padx=10, pady=4)
        ttk.Label(pot_st_row, text=t("gui.rem_status"), font=("Segoe UI", 9, "bold")).pack(side="left")
        lbl_pot_status = ttk.Label(pot_st_row, text=t("gui.rem_checking"), font=("Segoe UI", 9, "bold"))
        lbl_pot_status.pack(side="left")

        pot_title_row = ttk.Frame(pot_frame)
        pot_title_row.pack(fill="x", padx=10, pady=(0, 4))
        ttk.Label(pot_title_row, text=t("gui.rem_file"), font=("Segoe UI", 9, "bold")).pack(side="left")
        lbl_pot_title = ttk.Label(pot_title_row, text=" - ", font=("Segoe UI", 9))
        lbl_pot_title.pack(side="left")

        def refresh_pot_status():
            st = pot.get_status()
            if st.get("running"):
                lbl_pot_status.configure(text=t("gui.rem_pot_running"), foreground="#4ec9b0")
                raw_t = st.get('title') or t("gui.rem_pot_active_empty")
                lbl_pot_title.configure(text=f" {raw_t[:60]}")
            else:
                lbl_pot_status.configure(text=t("gui.rem_pot_stopped"), foreground="#888888")
                lbl_pot_title.configure(text=t("gui.rem_pot_off"))

        def launch_pot():
            res = pot.launch_potplayer()
            if res.get("success"):
                messagebox.showinfo("PotPlayer", t("gui.rem_pot_launch_ok"))
                self.root.after(1500, refresh_all_status)
            else:
                messagebox.showwarning("PotPlayer", t("gui.rem_pot_launch_fail", error=res.get('message')))

        def close_pot():
            res = pot.execute_action("close_player")
            if res.get("success"):
                self.root.after(800, refresh_all_status)
            else:
                messagebox.showwarning("PotPlayer", f"{res.get('message')}")

        def send_pot_act(action):
            pot.execute_action(action)
            refresh_pot_status()

        pot_btn_row = ttk.Frame(pot_frame)
        pot_btn_row.pack(fill="x", padx=10, pady=(0, 6))
        ttk.Button(pot_btn_row, text=t("gui.rem_launch"), command=launch_pot).pack(side="left", padx=(0, 6))
        ttk.Button(pot_btn_row, text=t("gui.rem_close_player"), command=close_pot).pack(side="left")

        # Keypad for PotPlayer
        pk_r1 = ttk.Frame(pot_frame)
        pk_r1.pack(pady=2)
        ttk.Button(pk_r1, text=t("gui.rem_rw30"), width=15, command=lambda: send_pot_act("rw30")).pack(side="left", padx=3)
        ttk.Button(pk_r1, text=t("gui.rem_play_pause"), width=18, command=lambda: send_pot_act("play_pause")).pack(side="left", padx=3)
        ttk.Button(pk_r1, text=t("gui.rem_ff30"), width=15, command=lambda: send_pot_act("ff30")).pack(side="left", padx=3)

        pk_r2 = ttk.Frame(pot_frame)
        pk_r2.pack(pady=2)
        ttk.Button(pk_r2, text=t("gui.rem_voldn"), width=15, command=lambda: send_pot_act("voldn")).pack(side="left", padx=3)
        ttk.Button(pk_r2, text=t("gui.rem_mute"), width=18, command=lambda: send_pot_act("mute")).pack(side="left", padx=3)
        ttk.Button(pk_r2, text=t("gui.rem_volup"), width=15, command=lambda: send_pot_act("volup")).pack(side="left", padx=3)

        pk_r3 = ttk.Frame(pot_frame)
        pk_r3.pack(pady=(1, 3))
        ttk.Button(pk_r3, text=t("gui.rem_prev_ep"), width=15, command=lambda: send_pot_act("prev")).pack(side="left", padx=3)
        ttk.Button(pk_r3, text=t("gui.rem_fullscreen"), width=18, command=lambda: send_pot_act("fullscreen")).pack(side="left", padx=3)
        ttk.Button(pk_r3, text=t("gui.rem_next_ep"), width=15, command=lambda: send_pot_act("next")).pack(side="left", padx=3)

        # --- Section 2: System Media (Music Mode) ---
        sys_frame = ttk.LabelFrame(container, text=t("gui.rem_sys_group"))
        sys_frame.pack(fill="x", pady=(0, 4), padx=2)

        sys_st_row = ttk.Frame(sys_frame)
        sys_st_row.pack(fill="x", padx=10, pady=4)
        ttk.Label(sys_st_row, text=t("gui.rem_bg_player"), font=("Segoe UI", 9, "bold")).pack(side="left")
        lbl_sys_status = ttk.Label(sys_st_row, text=t("gui.rem_checking"), font=("Segoe UI", 9))
        lbl_sys_status.pack(side="left")

        def refresh_sys_status():
            st = sysmed.get_status()
            if st.get("running") or st.get("detected"):
                src = st.get("source") or st.get("player") or ""
                trk = st.get("track") or st.get("title") or ""
                lbl_sys_status.configure(text=f"  🟢 {src}: {trk[:50]}", foreground="#4ec9b0")
            else:
                lbl_sys_status.configure(text=t("gui.rem_sys_none"), foreground="#888888")

        def send_sys_act(action):
            if hasattr(sysmed, "execute_action"):
                sysmed.execute_action(action)
            elif hasattr(sysmed, "send_command"):
                sysmed.send_command(action)
            refresh_sys_status()

        sk_r1 = ttk.Frame(sys_frame)
        sk_r1.pack(pady=2)
        ttk.Button(sk_r1, text=t("gui.rem_prev_track"), width=15, command=lambda: send_sys_act("prev")).pack(side="left", padx=3)
        ttk.Button(sk_r1, text=t("gui.rem_play_pause"), width=18, command=lambda: send_sys_act("play_pause")).pack(side="left", padx=3)
        ttk.Button(sk_r1, text=t("gui.rem_next_track"), width=15, command=lambda: send_sys_act("next")).pack(side="left", padx=3)

        sk_r2 = ttk.Frame(sys_frame)
        sk_r2.pack(pady=(1, 3))
        ttk.Button(sk_r2, text=t("gui.rem_voldn"), width=15, command=lambda: send_sys_act("voldn")).pack(side="left", padx=3)
        ttk.Button(sk_r2, text=t("gui.rem_mute"), width=18, command=lambda: send_sys_act("mute")).pack(side="left", padx=3)
        ttk.Button(sk_r2, text=t("gui.rem_volup"), width=15, command=lambda: send_sys_act("volup")).pack(side="left", padx=3)

        def refresh_all_status():
            refresh_pot_status()
            refresh_sys_status()

        # --- Section 3: Telegram Integration ---
        tg_frame = ttk.LabelFrame(container, text=t("gui.rem_tg_group"))
        tg_frame.pack(fill="x", pady=(0, 4), padx=2)

        def send_remote_to_telegram(mode: str = "cinema"):
            try:
                bridges = self.app.get_bridges_list() if self.app else []
                if not bridges:
                    messagebox.showwarning("Telegram", t("gui.warn_no_bridge"))
                    return
                br = bridges[0]
                target_chat = getattr(self.config, "allowed_user_id", 0)
                if not target_chat:
                    messagebox.showwarning("Telegram", t("gui.warn_no_uid"))
                    return
                import asyncio
                if mode == "music":
                    text = br.get_music_remote_text()
                    markup = br.get_music_remote_markup()
                else:
                    text = br.get_potplayer_remote_text()
                    markup = br.get_potplayer_remote_markup()
                reply_kb = br.get_reply_keyboard()
                asyncio.run_coroutine_threadsafe(
                    br.send_telegram_message(target_chat, text, reply_markup=markup),
                    br.loop
                )
                asyncio.run_coroutine_threadsafe(
                    br.send_telegram_message(target_chat, t("gui.rem_tg_kb_updated"), reply_markup=reply_kb),
                    br.loop
                )
                messagebox.showinfo("Telegram", t("gui.rem_tg_sent"))
            except Exception as ex:
                messagebox.showerror(t("gui.err_title"), t("gui.rem_tg_send_err", error=ex))

        tg_row = ttk.Frame(tg_frame)
        tg_row.pack(fill="x", padx=10, pady=6)
        ttk.Button(tg_row, text=t("gui.rem_btn_refresh"), command=refresh_all_status).pack(side="left", padx=(0, 8))
        ttk.Button(tg_row, text=t("gui.rem_btn_send_cinema"), style="Accent.TButton", command=lambda: send_remote_to_telegram("cinema")).pack(side="left", padx=(0, 8))
        ttk.Button(tg_row, text=t("gui.rem_btn_send_music"), command=lambda: send_remote_to_telegram("music")).pack(side="left")

        refresh_all_status()

    # Alias for backward compatibility
    _build_potplayer_tab = _build_remote_tab

    def _refresh_medialib_listbox(self) -> None:
        if not hasattr(self, "listbox_media_dirs") or not self.listbox_media_dirs:
            return
        self.listbox_media_dirs.delete(0, "end")
        for p in self._media_dirs:
            self.listbox_media_dirs.insert("end", p)

    def _on_add_media_dir(self) -> None:
        from tkinter import filedialog
        folder = filedialog.askdirectory(title=t("gui.ml_choose_dir"), parent=self.root)
        if folder:
            normalized = os.path.normpath(folder)
            if normalized not in self._media_dirs:
                self._media_dirs.append(normalized)
                self._refresh_medialib_listbox()

    def _on_remove_media_dir(self) -> None:
        if not self.listbox_media_dirs:
            return
        sel = self.listbox_media_dirs.curselection()
        if sel:
            idx = sel[0]
            del self._media_dirs[idx]
            self._refresh_medialib_listbox()

    def _on_reset_media_dirs(self) -> None:
        self._media_dirs = [str(Path.home() / "Videos"), str(Path.home() / "Downloads")]
        self._refresh_medialib_listbox()

    def _build_medialibrary_tab(self, parent) -> None:
        import tkinter as tk
        from tkinter import ttk, messagebox, filedialog

        container = ttk.Frame(parent)
        container.pack(fill="both", expand=True, padx=16, pady=12)

        # Header
        ttk.Label(container, text=t("gui.ml_header"), style="Title.TLabel", font=("Segoe UI", 11, "bold")).pack(anchor="w", pady=(0, 2))
        ttk.Label(container, text=t("gui.ml_sub"), style="Hint.TLabel").pack(anchor="w", pady=(0, 10))

        # Directories list frame
        dirs_frame = ttk.LabelFrame(container, text=t("gui.ml_dirs_group"))
        dirs_frame.pack(fill="both", expand=True, pady=(0, 10), padx=2)

        list_container = ttk.Frame(dirs_frame)
        list_container.pack(fill="both", expand=True, padx=10, pady=8)

        self.listbox_media_dirs = tk.Listbox(
            list_container,
            bg="#1E1E1E",
            fg="#D4D4D4",
            selectbackground="#0078D4",
            selectforeground="#FFFFFF",
            font=("Segoe UI", 9),
            height=7
        )
        lb_scroll = ttk.Scrollbar(list_container, orient="vertical", command=self.listbox_media_dirs.yview)
        self.listbox_media_dirs.configure(yscrollcommand=lb_scroll.set)

        self.listbox_media_dirs.pack(side="left", fill="both", expand=True)
        lb_scroll.pack(side="right", fill="y")

        self._refresh_medialib_listbox()

        btn_row = ttk.Frame(dirs_frame)
        btn_row.pack(fill="x", padx=10, pady=(0, 8))

        btn_add = ttk.Button(btn_row, text=t("gui.ml_btn_add"), command=self._on_add_media_dir)
        btn_add.pack(side="left", padx=(0, 8))

        btn_remove = ttk.Button(btn_row, text=t("gui.ml_btn_remove"), command=self._on_remove_media_dir)
        btn_remove.pack(side="left", padx=(0, 8))

        btn_reset = ttk.Button(btn_row, text=t("gui.ml_btn_reset"), command=self._on_reset_media_dirs)
        btn_reset.pack(side="left")

        # Options Frame
        opts_frame = ttk.LabelFrame(container, text=t("gui.ml_opts_group"))
        opts_frame.pack(fill="x", pady=(0, 10), padx=2)

        is_fullscreen = bool(self.config.get("media_library", {}).get("fullscreen_on_launch", True))
        self.var_media_fullscreen = tk.BooleanVar(value=is_fullscreen)
        cb_fs = ttk.Checkbutton(
            opts_frame,
            text=t("gui.ml_opt_fullscreen"),
            variable=self.var_media_fullscreen
        )
        cb_fs.pack(anchor="w", padx=10, pady=8)

        # Telegram Integration Frame
        tg_frame = ttk.LabelFrame(container, text=t("gui.rem_tg_group"))
        tg_frame.pack(fill="x", pady=(0, 10), padx=2)

        def send_medialib_to_telegram():
            try:
                bridges = self.app.get_bridges_list() if self.app else []
                if not bridges:
                    messagebox.showwarning("Telegram", t("gui.warn_no_bridge"))
                    return
                br = bridges[0]
                target_chat = getattr(self.config, "allowed_user_id", 0)
                if not target_chat:
                    messagebox.showwarning("Telegram", t("gui.warn_no_uid"))
                    return
                if not hasattr(br, "media_library") and not hasattr(br, "media_service"):
                    messagebox.showwarning(t("gui.ml_header"), t("gui.ml_not_init"))
                    return
                import asyncio
                import threading

                def _dispatch_ml():
                    try:
                        text, markup = br.get_media_library_view(None, 1)
                        reply_kb = br.get_reply_keyboard()
                        if not br.loop:
                            raise RuntimeError("Bridge event loop is not running")
                        fut1 = asyncio.run_coroutine_threadsafe(
                            br.send_telegram_message(target_chat, text, reply_markup=markup),
                            br.loop,
                        )
                        fut2 = asyncio.run_coroutine_threadsafe(
                            br.send_telegram_message(target_chat, t("gui.ml_kb_updated"), reply_markup=reply_kb),
                            br.loop,
                        )
                        fut1.result(timeout=15.0)
                        fut2.result(timeout=15.0)
                        if self.root and self.root.winfo_exists():
                            self.root.after(0, lambda: messagebox.showinfo("Telegram", t("gui.ml_sent_tg")))
                    except Exception as bg_ex:
                        if self.root and self.root.winfo_exists():
                            err_txt = str(bg_ex)
                            self.root.after(0, lambda msg=err_txt: messagebox.showerror(t("gui.err_title"), msg))

                threading.Thread(target=_dispatch_ml, daemon=True, name="SendMediaLibTG").start()
            except Exception as ex:
                messagebox.showerror(t("gui.err_title"), t("gui.ml_send_err", error=ex))

        tg_row = ttk.Frame(tg_frame)
        tg_row.pack(fill="x", padx=10, pady=8)
        ttk.Label(tg_row, text=t("gui.ml_tg_open_label")).pack(side="left", padx=(0, 10))
        ttk.Button(tg_row, text=t("gui.ml_btn_open_tg"), style="Accent.TButton", command=send_medialib_to_telegram).pack(side="left")

    def _build_logs_tab(self, parent) -> None:
        import tkinter as tk
        from tkinter import ttk, filedialog, messagebox

        toolbar = ttk.Frame(parent)
        toolbar.pack(fill="x", padx=16, pady=(12, 6))

        btn_clear = ttk.Button(toolbar, text=t("gui.logs_clear"), command=self._clear_logs)
        btn_clear.pack(side="left", padx=(0, 8))

        btn_export = ttk.Button(toolbar, text=t("gui.logs_export"), command=self._export_logs)
        btn_export.pack(side="left", padx=(0, 8))

        btn_open_folder = ttk.Button(toolbar, text=t("gui.logs_folder"), command=self._open_logs_folder)
        btn_open_folder.pack(side="left")

        log_container = ttk.Frame(parent)
        log_container.pack(fill="both", expand=True, padx=16, pady=(0, 12))

        self.txt_logs = tk.Text(
            log_container,
            bg="#1E1E1E",
            fg="#D4D4D4",
            insertbackground="#FFFFFF",
            font=("Consolas", 9),
            wrap="word"
        )
        scrollbar = ttk.Scrollbar(log_container, orient="vertical", command=self.txt_logs.yview)
        self.txt_logs.configure(yscrollcommand=scrollbar.set)

        self.txt_logs.pack(side="left", fill="both", expand=True)
        scrollbar.pack(side="right", fill="y")

        # Setup log tags
        self.txt_logs.tag_config("INFO", foreground="#4EC9B0")
        self.txt_logs.tag_config("WARNING", foreground="#CE9178")
        self.txt_logs.tag_config("ERROR", foreground="#F44747")

        # Load initial entries
        for r in GLOBAL_LOG_HANDLER.get_entries():
            self._append_log_record_ui(r)

        # Register live listener
        GLOBAL_LOG_HANDLER.add_listener(self._queue_log_record)

    def _queue_log_record(self, record: dict) -> None:
        self.gui_queue.put(('log', record))
        
    def _append_log_record_ui(self, record: dict) -> None:
        if not hasattr(self, "txt_logs") or not self.txt_logs:
            return
        try:
            line = f"[{record['timestamp']}] [{record['level']}] {record['message']}\n"
            self.txt_logs.insert("end", line, record['level'])
            self.txt_logs.see("end")
        except Exception:
            pass

    def _toggle_token_visibility(self) -> None:
        if self.var_show_token.get():
            self.entry_token.configure(show="")
        else:
            self.entry_token.configure(show="•")

    def _update_bridge_selector(self):
        self.bridges = self.config.get_bridges()
        
        display_names = [f"{b['name']} ({b['id']})" for b in self.bridges]
        self.bridge_selector_combo['values'] = display_names
        
        if len(self.bridges) <= 1:
            self.btn_del_bridge.state(['disabled'])
        else:
            self.btn_del_bridge.state(['!disabled'])
            
        current_idx = next((i for i, b in enumerate(self.bridges) if b["id"] == self.current_bridge_id), 0)
        if display_names:
            self.bridge_selector_combo.current(current_idx)

    def _sync_backend_controls(self) -> None:
        is_hermes = getattr(self, "var_backend_type", None) and self.var_backend_type.get().strip().lower() == "hermes"
        if getattr(self, "combo_hermes_profile", None):
            try:
                self.combo_hermes_profile.configure(state="readonly" if is_hermes else "disabled")
            except Exception:
                pass

    def _on_backend_changed(self, _event=None) -> None:
        self._sync_backend_controls()
        self._refresh_conversation_list()

    def _save_current_form_to_cache(self):
        if not self.current_bridge_id:
            return
            
        conv = self.var_conv_id.get().strip()
        if "(" in conv and ")" in conv:
            import re
            m = re.search(r'\(([^()]+)\)\s*$', conv)
            if m:
                conv = m.group(1).strip()

        backend_t = self.var_backend_type.get().strip().lower() if hasattr(self, "var_backend_type") else "antigravity"
        hermes_prof = self.var_hermes_profile.get().strip() if hasattr(self, "var_hermes_profile") else ""
        if hermes_prof.lower() == "default":
            hermes_prof = ""
                
        self._bridge_form_cache[self.current_bridge_id] = {
            "name": self.var_bridge_name.get().strip(),
            "bot_token": self.var_token.get().strip(),
            "enabled": self.var_bridge_enabled.get(),
            "conversation_id": conv,
            "backend_type": backend_t or "antigravity",
            "hermes_profile": hermes_prof,
        }

    def _load_bridge_to_form(self, bridge_id: str):
        if bridge_id in self._bridge_form_cache:
            cache = self._bridge_form_cache[bridge_id]
            self.var_bridge_name.set(cache.get("name", ""))
            self.var_token.set(cache.get("bot_token", ""))
            self.var_bridge_enabled.set(cache.get("enabled", True))
            self.var_conv_id.set(cache.get("conversation_id", ""))
            if hasattr(self, "var_backend_type"):
                self.var_backend_type.set(cache.get("backend_type", "antigravity") or "antigravity")
            if hasattr(self, "var_hermes_profile"):
                self.var_hermes_profile.set(cache.get("hermes_profile") or "default")
        else:
            bridge = self.config.get_bridge_config(bridge_id)
            if bridge:
                self.var_bridge_name.set(bridge.get("name", ""))
                self.var_token.set(bridge.get("bot_token", ""))
                self.var_bridge_enabled.set(bridge.get("enabled", True))
                self.var_conv_id.set(bridge.get("conversation_id", ""))
                if hasattr(self, "var_backend_type"):
                    self.var_backend_type.set(bridge.get("backend_type", "antigravity") or "antigravity")
                if hasattr(self, "var_hermes_profile"):
                    self.var_hermes_profile.set(bridge.get("hermes_profile") or "default")
            else:
                self.var_bridge_name.set("")
                self.var_token.set("")
                self.var_bridge_enabled.set(True)
                self.var_conv_id.set("")
                if hasattr(self, "var_backend_type"):
                    self.var_backend_type.set("antigravity")
                if hasattr(self, "var_hermes_profile"):
                    self.var_hermes_profile.set("default")
        
        self.current_bridge_id = bridge_id
        self._sync_backend_controls()
        self._refresh_conversation_list()
        self.lbl_token_status.configure(text="")

    def _on_bridge_selected(self, event):
        self._save_current_form_to_cache()
        selected_text = self.var_bridge_selector.get()
        import re
        m = re.search(r'\(([^)]+)\)$', selected_text)
        if m:
            new_id = m.group(1)
            self._load_bridge_to_form(new_id)

    def _on_add_bridge(self):
        from tkinter import simpledialog
        name = simpledialog.askstring(t("gui.bridge_add_title"), t("gui.bridge_add_prompt"), parent=self.root)
        if name:
            new_id = self.config.add_bridge_config({"name": name, "enabled": True})
            self._save_current_form_to_cache()
            self._update_bridge_selector()
            self._load_bridge_to_form(new_id)

    def _on_delete_bridge(self):
        from tkinter import messagebox
        if len(self.bridges) <= 1:
            return
            
        if messagebox.askyesno(t("gui.bridge_del_confirm_title"), t("gui.bridge_del_confirm_msg"), parent=self.root):
            if self.config.delete_bridge_config(self.current_bridge_id):
                if self.current_bridge_id in self._bridge_form_cache:
                    del self._bridge_form_cache[self.current_bridge_id]
                self.bridges = self.config.get_bridges()
                self.current_bridge_id = self.bridges[0]["id"]
                self._update_bridge_selector()
                self._load_bridge_to_form(self.current_bridge_id)

    def _test_token_api(self) -> None:
        token = self.var_token.get().strip()
        self.lbl_token_status.configure(text=t("gui.token_checking"), foreground="#E0E0E0")

        def run_test():
            loop = asyncio.new_event_loop()
            asyncio.set_event_loop(loop)
            ok, msg, _ = loop.run_until_complete(self.config.validate_bot_token(token))
            loop.close()
            color = "#4EC9B0" if ok else "#F44747"
            self.gui_queue.put(('token_status', (msg, color)))

        threading.Thread(target=run_test, daemon=True).start()

    def _show_help_dialog(self, title: str, text: str, action_text: str = None, action_cmd = None) -> None:
        """Displays a custom Fluent Dark modal dialog with enlarged 11.5pt crisp font."""
        import tkinter as tk
        from tkinter import ttk

        dialog = tk.Toplevel(self.root)
        dialog.title(title)
        dialog.configure(bg="#202020")
        dialog.geometry("650x500")
        dialog.minsize(580, 440)
        dialog.transient(self.root)
        dialog.grab_set()

        try:
            self.root.update_idletasks()
            x = self.root.winfo_x() + (self.root.winfo_width() - 650) // 2
            y = self.root.winfo_y() + (self.root.winfo_height() - 500) // 2
            dialog.geometry(f"650x500+{max(40, x)}+{max(40, y)}")
        except Exception:
            pass

        content_frame = ttk.Frame(dialog, padding=18)
        content_frame.pack(fill="both", expand=True)

        # Header
        hdr_frame = ttk.Frame(content_frame)
        hdr_frame.pack(fill="x", pady=(0, 10))
        ttk.Label(
            hdr_frame,
            text=f"ℹ️  {title}",
            font=("Segoe UI", 13, "bold"),
            foreground="#0078D4"
        ).pack(anchor="w")

        # Text Card
        text_card = ttk.Frame(content_frame, style="Card.TFrame", padding=14)
        text_card.pack(fill="both", expand=True, pady=(0, 14))

        text_lbl = ttk.Label(
            text_card,
            text=text,
            font=("Segoe UI", 11),
            foreground="#F0F0F0",
            justify="left",
            wraplength=580
        )
        text_lbl.pack(anchor="nw", fill="both", expand=True)

        # Bottom Buttons
        btn_bar = ttk.Frame(content_frame)
        btn_bar.pack(fill="x", side="bottom")

        if action_text and action_cmd:
            act_btn = ttk.Button(
                btn_bar,
                text=action_text,
                style="Accent.TButton",
                command=lambda: [action_cmd(), dialog.destroy()]
            )
            act_btn.pack(side="left")

        close_text = t("gui.btn_close") if action_text else t("gui.btn_ok")
        ok_btn = ttk.Button(
            btn_bar,
            text=close_text,
            command=dialog.destroy
        )
        ok_btn.pack(side="right")

    def _show_uid_help(self) -> None:
        self._show_help_dialog(
            t("gui.help_uid_title"),
            t("gui.help_uid_body"),
            action_text=t("gui.help_uid_action"),
            action_cmd=self._on_quick_pair
        )

    def _show_token_help(self) -> None:
        self._show_help_dialog(
            t("gui.help_token_title"),
            t("gui.help_token_body"),
            action_text=t("gui.help_token_action"),
            action_cmd=lambda: webbrowser.open("https://t.me/BotFather")
        )

    def _show_conversation_help(self) -> None:
        self._show_help_dialog(
            t("gui.help_conv_title"),
            t("gui.help_conv_body"),
            action_text=t("gui.help_conv_action"),
            action_cmd=self._auto_find_conversation
        )

    def _show_gateway_help(self) -> None:
        self._show_help_dialog(
            t("gui.help_gw_title"),
            t("gui.help_gw_body")
        )

    def _on_quick_pair(self) -> None:
        """Generates a cryptographic 120s deep-link pairing token and copies it to clipboard."""
        import tkinter.messagebox as mb
        token = None
        bridge = None
        if self.app and hasattr(self.app, "get_bridge"):
            bridge = self.app.get_bridge(self.current_bridge_id)

        if bridge and hasattr(bridge, "pairing_manager"):
            token = bridge.pairing_manager.generate_token()
        else:
            from src.services.pairing_manager import PairingManager
            if not hasattr(self, "_local_pairing_manager"):
                self._local_pairing_manager = PairingManager(ttl_seconds=120.0)
            token = self._local_pairing_manager.generate_token()

        cmd_text = f"/start pair_{token}"
        try:
            self.root.clipboard_clear()
            self.root.clipboard_append(cmd_text)
            self.root.update()
        except Exception:
            pass

        mb.showinfo(
            t("gui.quick_pair_title"),
            t("gui.quick_pair_body", cmd=cmd_text)
        )

    def _refresh_conversation_list(self) -> None:
        """Populates the combobox dropdown with human-readable chat titles for Antigravity or Hermes."""
        try:
            is_hermes = hasattr(self, "var_backend_type") and self.var_backend_type.get().strip().lower() == "hermes"
            if is_hermes:
                prof = self.var_hermes_profile.get().strip() if hasattr(self, "var_hermes_profile") else ""
                if prof.lower() == "default":
                    prof = ""
                sessions = HermesBackend().list_sessions(profile=prof, limit=30)
                all_vals = [f"💬 {s['title']} ({s['session_id']})" for s in sessions]
            else:
                profile_items = [
                    f"{p.get('icon', '📁')} {p.get('name', 'Чат')} ({p.get('conversation_id', '')})"
                    for p in self.config.get_chat_profiles()
                ]
                all_vals = list(profile_items)

                # Fetch human-readable conversation titles from SQLite
                if hasattr(self.config, 'get_known_conversations'):
                    known = self.config.get_known_conversations()
                    for c in known:
                        cid = c.get("conversation_id", "")
                        title = c.get("title", cid)
                        formatted = f"💬 {title} ({cid})"
                        if not any(cid in p for p in all_vals):
                            all_vals.append(formatted)
                else:
                    convs = self.config.find_active_brain_conversations()
                    for c in convs:
                        if not any(c in p for p in all_vals):
                            all_vals.append(c)

            current = self.var_conv_id.get().strip()
            matched_formatted = None
            for v in all_vals:
                if current and f"({current})" in v:
                    matched_formatted = v
                    break

            if matched_formatted:
                self.var_conv_id.set(matched_formatted)
            elif current and not any(current in v for v in all_vals):
                all_vals.insert(0, current)

            if hasattr(self, 'entry_conv') and self.entry_conv:
                self.entry_conv['values'] = all_vals
        except Exception as e:
            logger.warning(f"Error refreshing conversation list: {e}")

    def _auto_find_conversation(self) -> None:
        import tkinter.messagebox as mb
        is_hermes = hasattr(self, "var_backend_type") and self.var_backend_type.get().strip().lower() == "hermes"
        if is_hermes:
            prof = self.var_hermes_profile.get().strip() if hasattr(self, "var_hermes_profile") else ""
            if prof.lower() == "default":
                prof = ""
            sessions = HermesBackend().list_sessions(profile=prof, limit=1)
            convs = [sessions[0]["session_id"]] if sessions else []
        else:
            convs = self.config.find_active_brain_conversations()
        if convs:
            latest = convs[0]
            self.var_conv_id.set(latest)
            self._refresh_conversation_list()
            mb.showinfo(t("gui.conv_pick_title"), t("gui.conv_pick_found", latest=latest))
        else:
            mb.showwarning(t("gui.conv_pick_title"), t("gui.conv_pick_empty"))

    def _clear_logs(self) -> None:
        GLOBAL_LOG_HANDLER.clear()
        if hasattr(self, "txt_logs"):
            self.txt_logs.delete("1.0", "end")

    def _export_logs(self) -> None:
        from tkinter import filedialog, messagebox
        out = filedialog.asksaveasfilename(defaultextension=".txt", filetypes=[("Text files", "*.txt")])
        if out:
            if GLOBAL_LOG_HANDLER.export_to_file(out):
                messagebox.showinfo(t("gui.logs_export_title"), t("gui.logs_export_msg", path=out))

    def _open_logs_folder(self) -> None:
        import os, sys, subprocess
        p = str(self.config.logs_dir)
        if sys.platform == "win32":
            os.startfile(p)
        elif sys.platform == "darwin":
            subprocess.run(["open", p])
        else:
            subprocess.run(["xdg-open", p])

    def _on_save(self) -> None:
        from tkinter import messagebox
        
        self._save_current_form_to_cache()
        
        uid_str = self.var_user_id.get().strip()
        try:
            uid = int(uid_str) if uid_str else 0
        except ValueError:
            messagebox.showerror(t("gui.err_title"), t("gui.err_uid_int"))
            return

        # Prepare to validate tokens
        bridges_to_check = []
        for bridge in self.config.get_bridges():
            b_id = bridge["id"]
            if b_id in self._bridge_form_cache:
                updates = self._bridge_form_cache[b_id]
            else:
                updates = bridge
                
            if updates.get("enabled", True):
                bridges_to_check.append(updates)
                
        def run_validations():
            loop = asyncio.new_event_loop()
            asyncio.set_event_loop(loop)
            
            invalid_tokens = []
            for b in bridges_to_check:
                tok = b.get("bot_token", "")
                ok, msg, _ = loop.run_until_complete(self.config.validate_bot_token(tok))
                if not ok:
                    invalid_tokens.append(f"{b.get('name', 'Bridge')}: {msg}")
                    
            loop.close()
            
            if invalid_tokens:
                err_msg = "\n".join(invalid_tokens)
                self.gui_queue.put(('show_error', t("gui.err_token_validation", errors=err_msg)))
            else:
                self.gui_queue.put(('do_save', uid))

        if getattr(self, "_btn_save", None):
            try:
                self._btn_save.configure(state='disabled', text=t("gui.checking"))
            except Exception:
                pass

        threading.Thread(target=run_validations, daemon=True).start()

    def _finish_save(self, uid: int) -> None:
        from tkinter import messagebox
        if getattr(self, '_btn_save', None):
            try:
                self._btn_save.configure(state='normal', text=t("gui.save_apply"))
            except Exception:
                pass
        
        # Apply all bridge updates
        self._save_current_form_to_cache()
        for b_id, updates in self._bridge_form_cache.items():
            self.config.update_bridge_config(b_id, updates)

        self.config.set("allowed_user_id", uid, auto_save=False)
        self.config.set("auto_start_with_windows", self.var_autostart.get(), auto_save=False)
        self.config.set("start_minimized_to_tray", self.var_minimized.get(), auto_save=False)
        # Media Library settings (v1.2.0)
        media_lib = {
            "directories": list(self._media_dirs),
            "fullscreen_on_launch": self.var_media_fullscreen.get() if self.var_media_fullscreen is not None else True
        }
        self.config.set("media_library", media_lib, auto_save=False)
        if hasattr(self, 'var_auto_update'):
            upd_cfg = dict(self.config.get("updater", {}))
            upd_cfg["auto_check_enabled"] = self.var_auto_update.get()
            self.config.set("updater", upd_cfg, auto_save=False)
            if getattr(self, "app", None) and getattr(self.app, "updater", None):
                self.app.updater.set_auto_check_enabled(self.var_auto_update.get())
        self.config.set("voice_enabled", self.var_voice.get(), auto_save=True) # last save true
        
        # For legacy fallback, use current bridge data (only for Antigravity bridges)
        if self.current_bridge_id in self._bridge_form_cache:
            current_cache = self._bridge_form_cache[self.current_bridge_id]
            self.config.set("bot_token", current_cache.get("bot_token", ""), auto_save=False)
            if current_cache.get("backend_type", "antigravity") != "hermes":
                self.config.set("conversation_id", current_cache.get("conversation_id", ""), auto_save=False)
                self.config.set("active_conversation_id", current_cache.get("conversation_id", ""), auto_save=True)

        # Update Windows Registry
        AutostartManager.set_autostart(self.var_autostart.get())

        messagebox.showinfo(t("gui.save_ok_title"), t("gui.save_ok_msg"))
        if self.on_save_callback:
            threading.Thread(target=self.on_save_callback, daemon=True, name="BridgeRestartThread").start()

    def _show_save_error(self, msg: str) -> None:
        from tkinter import messagebox
        if getattr(self, '_btn_save', None):
            try:
                self._btn_save.configure(state='normal', text=t("gui.save_apply"))
            except Exception:
                pass
        messagebox.showerror(t("gui.err_title"), msg)


    def _on_close_to_tray(self) -> None:
        if self.root:
            self.root.withdraw()
            self._is_open = False

    def _setup_entry_clipboard_and_menu(self, entry) -> None:
        """Adds RMB context menu and universal clipboard shortcuts (EN/RU keyboard layouts) to Entry widget."""
        import tkinter as tk

        menu = tk.Menu(entry, tearoff=0, bg="#2D2D2D", fg="#FFFFFF", activebackground="#0078D4", activeforeground="#FFFFFF")

        def copy_text():
            try:
                entry.event_generate("<<Copy>>")
            except Exception:
                pass

        def paste_text():
            try:
                entry.event_generate("<<Paste>>")
            except Exception:
                pass

        def cut_text():
            try:
                entry.event_generate("<<Cut>>")
            except Exception:
                pass

        def select_all(event=None):
            try:
                entry.focus_set()
                entry.selection_range(0, tk.END)
                entry.icursor(tk.END)
            except Exception:
                pass
            return "break"

        menu.add_command(label=t("gui.ctx_copy"), command=copy_text)
        menu.add_command(label=t("gui.ctx_paste"), command=paste_text)
        menu.add_command(label=t("gui.ctx_cut"), command=cut_text)
        menu.add_separator()
        menu.add_command(label=t("gui.ctx_select_all"), command=select_all)

        def show_popup(event):
            try:
                entry.focus_set()
                menu.tk_popup(event.x_root, event.y_root)
            finally:
                menu.grab_release()

        entry.bind("<Button-3>", show_popup)

        def handle_clipboard_keys(event):
            # Check Control modifier on Windows (state 4 or 0x4)
            is_ctrl = bool(event.state & 4) or bool(event.state & 0x4)
            if not is_ctrl:
                return None

            k = str(event.keysym).lower()
            # Paste: Ctrl+V or keycode 86 or Cyrillic_em / м
            if event.keycode == 86 or k in ("v", "cyrillic_em", "м"):
                paste_text()
                return "break"
            # Copy: Ctrl+C or keycode 67 or Cyrillic_es / с
            elif event.keycode == 67 or k in ("c", "cyrillic_es", "с"):
                copy_text()
                return "break"
            # Cut: Ctrl+X or keycode 88 or Cyrillic_che / ч
            elif event.keycode == 88 or k in ("x", "cyrillic_che", "ч"):
                cut_text()
                return "break"
            # Select All: Ctrl+A or keycode 65 or Cyrillic_ef / ф
            elif event.keycode == 65 or k in ("a", "cyrillic_ef", "ф"):
                return select_all()

            return None

        entry.bind("<KeyPress>", handle_clipboard_keys, add="+")