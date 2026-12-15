"""
Interactive Graphical Setup Wizard for Telegram Most for Windows (v1.2.2).
Bundles all components into a single standalone installer .exe.
Provides visual installation progress, shortcut creation, autostart configuration,
full Windows Apps & Uninstall Tool integration, and onboarding tips.
"""

import os
import sys
import time
import zipfile
import threading
import subprocess
from pathlib import Path
from typing import Optional, List

# Enable Windows High-DPI Awareness for sharp fonts
if sys.platform == "win32":
    try:
        import ctypes
        ctypes.windll.shcore.SetProcessDpiAwareness(1)
    except Exception:
        try:
            import ctypes
            ctypes.windll.user32.SetProcessDPIAware()
        except Exception:
            pass

import tkinter as tk
from tkinter import ttk, filedialog, messagebox


def get_resource_path(relative_path: str) -> Path:
    """Returns absolute path to resource, working for dev and PyInstaller bundle."""
    if hasattr(sys, "_MEIPASS"):
        return Path(sys._MEIPASS) / relative_path
    return Path(__file__).resolve().parent / relative_path


def get_desktop_dirs() -> List[Path]:
    """Returns all active desktop paths (handles OneDrive, localized, and standard paths)."""
    paths = []
    if sys.platform == "win32":
        try:
            import winreg
            with winreg.OpenKey(
                winreg.HKEY_CURRENT_USER,
                r"Software\Microsoft\Windows\CurrentVersion\Explorer\User Shell Folders"
            ) as k:
                val, _ = winreg.QueryValueEx(k, "Desktop")
                p = Path(os.path.expandvars(val))
                if p.exists() and p not in paths:
                    paths.append(p)
        except Exception:
            pass
    std = Path.home() / "Desktop"
    if std.exists() and std not in paths:
        paths.append(std)
    userp = Path(os.environ.get("USERPROFILE", os.path.expanduser("~"))) / "Desktop"
    if userp.exists() and userp not in paths:
        paths.append(userp)
    return paths or [Path.home() / "Desktop"]


def get_programs_dirs() -> List[Path]:
    """Returns Start Menu Programs folders."""
    paths = []
    if sys.platform == "win32":
        try:
            import winreg
            with winreg.OpenKey(
                winreg.HKEY_CURRENT_USER,
                r"Software\Microsoft\Windows\CurrentVersion\Explorer\User Shell Folders"
            ) as k:
                val, _ = winreg.QueryValueEx(k, "Programs")
                p = Path(os.path.expandvars(val))
                if p.exists() and p not in paths:
                    paths.append(p)
        except Exception:
            pass
    appdata = Path(os.environ.get("APPDATA", os.path.expanduser("~")))
    p_def = appdata / "Microsoft" / "Windows" / "Start Menu" / "Programs"
    if p_def not in paths:
        paths.append(p_def)
    return paths


def create_shortcut(target_exe: str, shortcut_path: str, icon_path: Optional[str] = None, description: str = "Telegram Most"):
    """Creates a Windows .lnk shortcut using WScript.Shell with PowerShell fallback."""
    try:
        import win32com.client
        shell = win32com.client.Dispatch("WScript.Shell")
        shortcut = shell.CreateShortCut(shortcut_path)
        shortcut.TargetPath = target_exe
        shortcut.WorkingDirectory = str(Path(target_exe).parent)
        shortcut.Description = description
        if icon_path and os.path.exists(icon_path):
            shortcut.IconLocation = f"{icon_path},0"
        shortcut.Save()
        return True
    except Exception:
        try:
            def _ps_quote(val):
                s = str(val)
                for q in ("'", "\u2018", "\u2019", "\u201a", "\u201b"):
                    s = s.replace(q, "''")
                return s

            sp = _ps_quote(shortcut_path)
            te = _ps_quote(target_exe)
            wd = _ps_quote(os.path.dirname(target_exe))
            desc = _ps_quote(description)
            ps_cmd = (
                f"$ws = New-Object -ComObject WScript.Shell; "
                f"$s = $ws.CreateShortcut('{sp}'); "
                f"$s.TargetPath = '{te}'; "
                f"$s.WorkingDirectory = '{wd}'; "
                f"$s.Description = '{desc}'; "
            )
            if icon_path and os.path.exists(icon_path):
                ip = _ps_quote(icon_path)
                ps_cmd += f"$s.IconLocation = '{ip},0'; "
            ps_cmd += "$s.Save()"
            flags = getattr(subprocess, "CREATE_NO_WINDOW", 0x08000000)
            subprocess.run(["powershell.exe", "-NoProfile", "-Command", ps_cmd], check=False, creationflags=flags)
            return True
        except Exception:
            return False


def set_autostart(target_exe: str, enable: bool = True):
    """Configures user-level Windows registry autostart for Telegram Most."""
    if sys.platform != "win32":
        return
    import winreg
    key_path = r"Software\Microsoft\Windows\CurrentVersion\Run"
    try:
        with winreg.OpenKey(winreg.HKEY_CURRENT_USER, key_path, 0, winreg.KEY_SET_VALUE) as key:
            if enable:
                winreg.SetValueEx(key, "TelegramMost", 0, winreg.REG_SZ, f'"{target_exe}" --minimized')
            else:
                try:
                    winreg.DeleteValue(key, "TelegramMost")
                except FileNotFoundError:
                    pass
    except Exception:
        pass


def create_uninstaller_script(target_dir: Path):
    """Creates a robust Unicode-aware uninstall.ps1, uninstall.cmd, and uninstall.vbs."""
    ps1_content = '''[CmdletBinding()]
param(
    [switch]$Silent = $false
)

Add-Type -AssemblyName System.Windows.Forms

$targetDir = $PSScriptRoot
if (-not $targetDir) {
    $targetDir = Split-Path -Parent $MyInvocation.MyCommand.Path
}

if (-not $Silent) {
    $res = [System.Windows.Forms.MessageBox]::Show(
        "Вы действительно хотите удалить Telegram Most for Windows с вашего компьютера?",
        "Удаление Telegram Most",
        [System.Windows.Forms.MessageBoxButtons]::YesNo,
        [System.Windows.Forms.MessageBoxIcon]::Question
    )
    if ($res -ne [System.Windows.Forms.DialogResult]::Yes) {
        exit 0
    }

    $keepDataRes = [System.Windows.Forms.MessageBox]::Show(
        "Удалить также сохранённые настройки и токены бота (%APPDATA%\\TelegramMost)?`n`n(Нажмите 'Нет', чтобы сохранить ваши настройки и токены для будущих установок)",
        "Удаление данных",
        [System.Windows.Forms.MessageBoxButtons]::YesNoCancel,
        [System.Windows.Forms.MessageBoxIcon]::Question
    )
    if ($keepDataRes -eq [System.Windows.Forms.DialogResult]::Cancel) {
        exit 0
    }
    $deleteAppData = ($keepDataRes -eq [System.Windows.Forms.DialogResult]::Yes)
} else {
    $deleteAppData = $false
}

# 1. Terminate running processes
Get-Process -Name "TelegramMost" -ErrorAction SilentlyContinue | Stop-Process -Force -ErrorAction SilentlyContinue
Start-Sleep -Milliseconds 300

# 2. Collect all Desktop folders across Unicode registry, user profile, and OneDrive
$desktops = @()
try {
    $regPath = "HKCU:\\Software\\Microsoft\\Windows\\CurrentVersion\\Explorer\\User Shell Folders"
    $val = (Get-ItemProperty -Path $regPath -Name "Desktop" -ErrorAction SilentlyContinue).Desktop
    if ($val) {
        $exp = [System.Environment]::ExpandEnvironmentVariables($val)
        if (Test-Path $exp) { $desktops += $exp }
    }
} catch {}

$sf = [System.Environment]::GetFolderPath([System.Environment+SpecialFolder]::Desktop)
if ($sf -and (Test-Path $sf)) { $desktops += $sf }

$prof = Join-Path $env:USERPROFILE "Desktop"
if (Test-Path $prof) { $desktops += $prof }

if ($env:PUBLIC) {
    $pub = Join-Path $env:PUBLIC "Desktop"
    if (Test-Path $pub) { $desktops += $pub }
}

if ($env:OneDrive) {
    $od1 = Join-Path $env:OneDrive "Рабочий стол"
    if (Test-Path $od1) { $desktops += $od1 }
    $od2 = Join-Path $env:OneDrive "Desktop"
    if (Test-Path $od2) { $desktops += $od2 }
}

$desktops = $desktops | Select-Object -Unique

# Delete all Telegram Most desktop shortcuts
foreach ($d in $desktops) {
    Get-ChildItem -Path $d -Filter "*Telegram Most*.lnk" -ErrorAction SilentlyContinue | ForEach-Object {
        Remove-Item -LiteralPath $_.FullName -Force -ErrorAction SilentlyContinue
    }
}

# 3. Collect and delete Start Menu shortcuts
$programs = @()
try {
    $regPath = "HKCU:\\Software\\Microsoft\\Windows\\CurrentVersion\\Explorer\\User Shell Folders"
    $pval = (Get-ItemProperty -Path $regPath -Name "Programs" -ErrorAction SilentlyContinue).Programs
    if ($pval) {
        $pexp = [System.Environment]::ExpandEnvironmentVariables($pval)
        if (Test-Path $pexp) { $programs += $pexp }
    }
} catch {}

$psf = [System.Environment]::GetFolderPath([System.Environment+SpecialFolder]::Programs)
if ($psf -and (Test-Path $psf)) { $programs += $psf }

$pdef = Join-Path $env:APPDATA "Microsoft\\Windows\\Start Menu\\Programs"
if (Test-Path $pdef) { $programs += $pdef }

$programs = $programs | Select-Object -Unique
foreach ($p in $programs) {
    Get-ChildItem -Path $p -Filter "*Telegram Most*.lnk" -ErrorAction SilentlyContinue | ForEach-Object {
        Remove-Item -LiteralPath $_.FullName -Force -ErrorAction SilentlyContinue
    }
}

# 4. Remove Windows Registry Run key
try {
    Remove-ItemProperty -Path "HKCU:\\Software\\Microsoft\\Windows\\CurrentVersion\\Run" -Name "TelegramMost" -ErrorAction SilentlyContinue
} catch {}

# 5. Remove Windows Registry Uninstall key
try {
    Remove-Item -Path "HKCU:\\Software\\Microsoft\\Windows\\CurrentVersion\\Uninstall\\TelegramMost" -Recurse -Force -ErrorAction SilentlyContinue
} catch {}

# 6. Remove AppData if requested
if ($deleteAppData) {
    $appdataPath = Join-Path $env:APPDATA "TelegramMost"
    if (Test-Path $appdataPath) {
        Remove-Item -LiteralPath $appdataPath -Recurse -Force -ErrorAction SilentlyContinue
    }
}

# 7. NOTIFY WINDOWS SHELL TO IMMEDIATELY REFRESH DESKTOP (ELIMINATES MANUAL F5)
$csharpCode = @"
using System;
using System.Runtime.InteropServices;

public class ShellNotifier {
    [DllImport("shell32.dll", CharSet = CharSet.Auto, SetLastError = true)]
    public static extern void SHChangeNotify(int wEventId, uint uFlags, IntPtr dwItem1, IntPtr dwItem2);

    [DllImport("shell32.dll", CharSet = CharSet.Unicode, SetLastError = true)]
    public static extern void SHChangeNotify(int wEventId, uint uFlags, string dwItem1, string dwItem2);

    public static void NotifyFull() {
        SHChangeNotify(0x08000000, 0x1000, IntPtr.Zero, IntPtr.Zero);
    }

    public static void NotifyDir(string path) {
        if (!string.IsNullOrEmpty(path)) {
            SHChangeNotify(0x00001000, 0x0005, path, null);
        }
    }
}
"@
try {
    Add-Type -TypeDefinition $csharpCode -ErrorAction SilentlyContinue
    [ShellNotifier]::NotifyFull()
    foreach ($d in $desktops) {
        [ShellNotifier]::NotifyDir($d)
    }
} catch {}

Start-Process -FilePath "ie4uinit.exe" -ArgumentList "-show" -WindowStyle Hidden -ErrorAction SilentlyContinue

# 8. Show completion message
if (-not $Silent) {
    [System.Windows.Forms.MessageBox]::Show(
        "Telegram Most for Windows успешно удалён с вашего компьютера.",
        "Удаление завершено",
        [System.Windows.Forms.MessageBoxButtons]::OK,
        [System.Windows.Forms.MessageBoxIcon]::Information
    )
}

# 9. Clean self-deletion of installation directory
if ($targetDir -and (Test-Path $targetDir)) {
    $rnd = Get-Random -Minimum 10000 -Maximum 99999
    $tempBat = Join-Path $env:TEMP "tgm_rmdir_$rnd.bat"
    $batContent = "@echo off`r`ntimeout /t 1 /nobreak > nul`r`nrmdir /s /q `"$targetDir`"`r`ndel `"%~f0`""
    [System.IO.File]::WriteAllText($tempBat, $batContent, [System.Text.Encoding]::ASCII)
    Start-Process -FilePath $tempBat -WindowStyle Hidden
}
'''
    ps1_path = target_dir / "uninstall.ps1"
    ps1_path.write_text(ps1_content, encoding="utf-8")

    cmd_content = '@echo off\r\npowershell.exe -NoProfile -ExecutionPolicy Bypass -WindowStyle Hidden -File "%~dp0uninstall.ps1"\r\n'
    cmd_path = target_dir / "uninstall.cmd"
    cmd_path.write_text(cmd_content, encoding="utf-8")

    vbs_content = 'Dim objShell, strScript\r\nSet objShell = CreateObject("WScript.Shell")\r\nstrScript = objShell.CurrentDirectory & "\\uninstall.ps1"\r\nIf Not CreateObject("Scripting.FileSystemObject").FileExists(strScript) Then\r\n    strScript = CreateObject("Scripting.FileSystemObject").GetParentFolderName(WScript.ScriptFullName) & "\\uninstall.ps1"\r\nEnd If\r\nobjShell.Run "powershell.exe -NoProfile -ExecutionPolicy Bypass -WindowStyle Hidden -File """ & strScript & """", 0, True\r\n'
    vbs_path = target_dir / "uninstall.vbs"
    vbs_path.write_text(vbs_content, encoding="utf-8")


def register_uninstaller(target_dir: Path, target_exe: Path, total_size_bytes: int):
    """Registers Telegram Most in Windows HKCU Uninstall for Windows Apps & Uninstall Tool."""
    if sys.platform != "win32":
        return
    import winreg
    uninstall_ps1 = target_dir / "uninstall.ps1"
    uninstall_cmd = target_dir / "uninstall.cmd"
    key_path = r"Software\Microsoft\Windows\CurrentVersion\Uninstall\TelegramMost"
    try:
        with winreg.CreateKey(winreg.HKEY_CURRENT_USER, key_path) as k:
            winreg.SetValueEx(k, "DisplayName", 0, winreg.REG_SZ, "Telegram Most for Windows")
            winreg.SetValueEx(k, "DisplayVersion", 0, winreg.REG_SZ, "1.2.2")
            winreg.SetValueEx(k, "Publisher", 0, winreg.REG_SZ, "Telegram Most Team")
            winreg.SetValueEx(k, "InstallLocation", 0, winreg.REG_SZ, str(target_dir))
            winreg.SetValueEx(k, "DisplayIcon", 0, winreg.REG_SZ, f'"{target_exe}",0')
            winreg.SetValueEx(
                k,
                "UninstallString",
                0,
                winreg.REG_SZ,
                f'powershell.exe -NoProfile -ExecutionPolicy Bypass -WindowStyle Hidden -File "{uninstall_ps1}"'
            )
            winreg.SetValueEx(
                k,
                "QuietUninstallString",
                0,
                winreg.REG_SZ,
                f'powershell.exe -NoProfile -ExecutionPolicy Bypass -WindowStyle Hidden -File "{uninstall_ps1}" -Silent'
            )
            winreg.SetValueEx(k, "EstimatedSize", 0, winreg.REG_DWORD, max(1000, total_size_bytes // 1024))
            winreg.SetValueEx(k, "NoModify", 0, winreg.REG_DWORD, 1)
            winreg.SetValueEx(k, "NoRepair", 0, winreg.REG_DWORD, 1)
    except Exception as e:
        print(f"Failed to register uninstaller in registry: {e}")


class SetupWizardApp:
    """Multi-step graphical installer wizard."""

    def __init__(self, root: tk.Tk):
        self.root = root
        self.root.title("Установка Telegram Most v1.2.2")
        self.root.geometry("800x640")
        self.root.minsize(760, 600)
        self.root.configure(bg="#181a1f")

        # Set application icon if present
        ico_cand = get_resource_path("app.ico")
        if ico_cand.exists():
            try:
                self.root.iconbitmap(str(ico_cand))
            except Exception:
                pass

        # Options State
        default_dir = os.path.join(
            os.environ.get("LOCALAPPDATA", os.path.expanduser("~")),
            "Programs",
            "TelegramMost"
        )
        self.install_dir_var = tk.StringVar(value=default_dir)
        self.create_desktop_var = tk.BooleanVar(value=True)
        self.create_startmenu_var = tk.BooleanVar(value=True)
        self.enable_autostart_var = tk.BooleanVar(value=True)
        self.launch_now_var = tk.BooleanVar(value=True)

        self.current_step = 0
        self.frames = []

        self._init_styles()
        self._build_ui()
        self._show_step(0)

    def _init_styles(self):
        style = ttk.Style()
        style.theme_use("clam")

        # Configure custom modern dark styles with large, crisp high-contrast fonts
        style.configure(".", background="#181a1f", foreground="#e6edf3", font=("Segoe UI", 11))
        style.configure("TFrame", background="#181a1f")
        style.configure("Card.TFrame", background="#21252b", relief="solid", borderwidth=1)

        style.configure("TLabel", background="#181a1f", foreground="#e6edf3", font=("Segoe UI", 11))
        style.configure("Header.TLabel", font=("Segoe UI", 18, "bold"), foreground="#ffffff")
        style.configure("Subheader.TLabel", font=("Segoe UI", 12), foreground="#61afef")
        style.configure("CardHeader.TLabel", background="#21252b", font=("Segoe UI", 13, "bold"), foreground="#ffffff")
        style.configure("CardText.TLabel", background="#21252b", font=("Segoe UI", 11), foreground="#e6edf3")

        style.configure("TCheckbutton", background="#181a1f", foreground="#ffffff", font=("Segoe UI", 11))
        style.map("TCheckbutton", background=[("active", "#181a1f")])

        style.configure(
            "Primary.TButton",
            font=("Segoe UI", 11, "bold"),
            background="#4fa6ed",
            foreground="#ffffff",
            padding=(18, 9)
        )
        style.map("Primary.TButton", background=[("active", "#3888c7")])

        style.configure(
            "Secondary.TButton",
            font=("Segoe UI", 11),
            background="#2c313a",
            foreground="#e6edf3",
            padding=(16, 9)
        )
        style.map("Secondary.TButton", background=[("active", "#3e4451")])

        style.configure("Horizontal.TProgressbar", thickness=16, troughcolor="#21252b", background="#4fa6ed")

    def _build_ui(self):
        self.container = ttk.Frame(self.root)
        self.container.pack(fill="both", expand=True)

        # Build 4 wizard pages
        self._build_page_welcome()
        self._build_page_options()
        self._build_page_progress()
        self._build_page_complete()

    def _show_step(self, step_idx: int):
        for f in self.frames:
            f.pack_forget()
        self.current_step = step_idx
        self.frames[step_idx].pack(fill="both", expand=True, padx=24, pady=20)

    # -------------------------------------------------------------
    # PAGE 1: Welcome
    # -------------------------------------------------------------
    def _build_page_welcome(self):
        page = ttk.Frame(self.container)
        self.frames.append(page)

        header = ttk.Label(page, text="⚡ Установка Telegram Most for Windows", style="Header.TLabel")
        header.pack(anchor="w", pady=(0, 4))

        sub = ttk.Label(page, text="Релиз v1.2.2 • Интеллектуальный авто-резолв чатов • Захват и анализ скриншотов", style="Subheader.TLabel")
        sub.pack(anchor="w", pady=(0, 20))

        # Main Info Card
        card = ttk.Frame(page, style="Card.TFrame", padding=18)
        card.pack(fill="x", pady=10)

        card_title = ttk.Label(card, text="Что такое Telegram Most?", style="CardHeader.TLabel")
        card_title.pack(anchor="w", pady=(0, 8))

        bullets = [
            "🤖  Прямое подключение к ядру локального ИИ Antigravity (Jarvis).",
            "📱  Управление агентами и получение отчётов прямо с мобильного телефона.",
            "🎬  Сенсорный пульт ДУ для Daum PotPlayer прямо в Telegram (отклик 50 мс).",
            "🎙️  Голосовое общение: встроенный конвертер аудио FFmpeg (работает из коробки).",
            "🛡️  Human-in-the-Loop: подтверждение критических действий в 1 клик в Telegram.",
            "🔒  Максимальная безопасность: все данные и ключи остаются строго на вашем ПК."
        ]
        for b in bullets:
            lbl = ttk.Label(card, text=b, style="CardText.TLabel")
            lbl.pack(anchor="w", pady=4)

        tip_card = ttk.Frame(page, style="Card.TFrame", padding=14)
        tip_card.pack(fill="x", pady=15)
        tip_text = (
            "💡 Установка полностью автономна. Все необходимые компоненты (включая кодеки)\n"
            "уже упакованы внутрь этого установщика. Никаких дополнительных загрузок не требуется."
        )
        ttk.Label(tip_card, text=tip_text, style="CardText.TLabel").pack(anchor="w")

        # Bottom Buttons
        btn_bar = ttk.Frame(page)
        btn_bar.pack(side="bottom", fill="x", pady=(10, 0))

        next_btn = ttk.Button(btn_bar, text="Начать установку ➔", style="Primary.TButton", command=lambda: self._show_step(1))
        next_btn.pack(side="right")

    # -------------------------------------------------------------
    # PAGE 2: Options
    # -------------------------------------------------------------
    def _build_page_options(self):
        page = ttk.Frame(self.container)
        self.frames.append(page)

        header = ttk.Label(page, text="📁 Выбор места установки и ярлыков", style="Header.TLabel")
        header.pack(anchor="w", pady=(0, 4))

        sub = ttk.Label(page, text="Укажите директорию и параметры запуска", style="Subheader.TLabel")
        sub.pack(anchor="w", pady=(0, 16))

        # Folder selection
        folder_card = ttk.Frame(page, style="Card.TFrame", padding=14)
        folder_card.pack(fill="x", pady=(0, 15))

        ttk.Label(folder_card, text="Папка назначения:", style="CardHeader.TLabel").pack(anchor="w", pady=(0, 6))

        path_row = ttk.Frame(folder_card, style="Card.TFrame")
        path_row.pack(fill="x")

        entry = tk.Entry(
            path_row,
            textvariable=self.install_dir_var,
            bg="#181a1f",
            fg="#ffffff",
            insertbackground="#ffffff",
            font=("Segoe UI", 11),
            relief="solid",
            bd=1
        )
        entry.pack(side="left", fill="x", expand=True, padx=(0, 8), ipady=5)

        browse_btn = ttk.Button(path_row, text="Обзор...", style="Secondary.TButton", command=self._browse_folder)
        browse_btn.pack(side="right")

        rec_lbl = ttk.Label(
            folder_card,
            text="✓ Рекомендуется стандартная папка пользователя (не требует прав администратора).",
            style="CardText.TLabel",
            foreground="#98c379"
        )
        rec_lbl.pack(anchor="w", pady=(8, 0))

        # Shortcuts and Autostart
        opt_card = ttk.Frame(page, style="Card.TFrame", padding=14)
        opt_card.pack(fill="x", pady=(0, 15))

        ttk.Label(opt_card, text="Ярлыки и интеграция с Windows:", style="CardHeader.TLabel").pack(anchor="w", pady=(0, 8))

        cb_desktop = ttk.Checkbutton(
            opt_card,
            text="Создать ярлык на Рабочем столе",
            variable=self.create_desktop_var,
            style="TCheckbutton"
        )
        cb_desktop.pack(anchor="w", pady=4)

        cb_start = ttk.Checkbutton(
            opt_card,
            text="Добавить ярлык в главное меню «Пуск»",
            variable=self.create_startmenu_var,
            style="TCheckbutton"
        )
        cb_start.pack(anchor="w", pady=4)

        cb_auto = ttk.Checkbutton(
            opt_card,
            text="Запускать Telegram Most автоматически при старте Windows",
            variable=self.enable_autostart_var,
            style="TCheckbutton"
        )
        cb_auto.pack(anchor="w", pady=4)

        # Bottom Buttons
        btn_bar = ttk.Frame(page)
        btn_bar.pack(side="bottom", fill="x", pady=(10, 0))

        back_btn = ttk.Button(btn_bar, text="⬅ Назад", style="Secondary.TButton", command=lambda: self._show_step(0))
        back_btn.pack(side="left")

        install_btn = ttk.Button(btn_bar, text="Установить ⚡", style="Primary.TButton", command=self._start_installation)
        install_btn.pack(side="right")

    def _browse_folder(self):
        chosen = filedialog.askdirectory(initialdir=self.install_dir_var.get(), title="Выберите папку для установки")
        if chosen:
            self.install_dir_var.set(os.path.normpath(chosen))

    # -------------------------------------------------------------
    # PAGE 3: Progress
    # -------------------------------------------------------------
    def _build_page_progress(self):
        page = ttk.Frame(self.container)
        self.frames.append(page)

        header = ttk.Label(page, text="📦 Установка файлов и компонентов", style="Header.TLabel")
        header.pack(anchor="w", pady=(0, 4))

        sub = ttk.Label(page, text="Пожалуйста, подождите, идёт развёртывание программы...", style="Subheader.TLabel")
        sub.pack(anchor="w", pady=(0, 30))

        self.progress_bar = ttk.Progressbar(page, style="Horizontal.TProgressbar", mode="determinate")
        self.progress_bar.pack(fill="x", pady=20)

        self.status_label = ttk.Label(page, text="Подготовка к установке...", style="CardHeader.TLabel")
        self.status_label.pack(anchor="w", pady=(0, 6))

        self.detail_label = ttk.Label(page, text="", font=("Segoe UI", 10), foreground="#abb2bf")
        self.detail_label.pack(anchor="w")

    def _start_installation(self):
        target_dir = self.install_dir_var.get().strip()
        if not target_dir:
            messagebox.showerror("Ошибка", "Укажите путь для установки программы.")
            return

        self._show_step(2)
        threading.Thread(target=self._installation_worker, daemon=True).start()

    def _installation_worker(self):
        target_dir = Path(self.install_dir_var.get().strip())
        target_dir.mkdir(parents=True, exist_ok=True)

        zip_cand = get_resource_path("payload.zip")
        if not zip_cand.exists():
            zip_cand = Path(__file__).resolve().parent / "payload.zip"

        if not zip_cand.exists():
            self._update_progress_ui(0, "Ошибка: архив payload.zip не найден!", "")
            messagebox.showerror("Ошибка", "Архив с файлами программы не найден внутри установщика.")
            return

        try:
            self._update_progress_ui(5, "Чтение архива программы...", str(zip_cand.name))
            with zipfile.ZipFile(zip_cand, "r") as zf:
                file_list = zf.infolist()
                total_files = len(file_list)
                total_size = sum(f.file_size for f in file_list)
                extracted_bytes = 0

                for i, item in enumerate(file_list):
                    zf.extract(item, target_dir)
                    extracted_bytes += item.file_size
                    pct = int(10 + (extracted_bytes / max(1, total_size)) * 75)
                    self._update_progress_ui(
                        pct,
                        f"Распаковка компонентов ({i + 1}/{total_files})...",
                        item.filename[:60]
                    )

            target_exe = target_dir / "TelegramMost.exe"
            icon_file = target_dir / "assets" / "icons" / "app.ico"
            icon_str = str(icon_file) if icon_file.exists() else None

            # Shortcuts: Desktop (handles OneDrive, Russian, and local paths)
            self._update_progress_ui(88, "Создание ярлыков...", "")
            if self.create_desktop_var.get():
                for d_dir in get_desktop_dirs():
                    try:
                        d_dir.mkdir(parents=True, exist_ok=True)
                        lnk_path = d_dir / "Telegram Most.lnk"
                        create_shortcut(str(target_exe), str(lnk_path), icon_str, "Запуск Telegram Most for Windows")
                    except Exception as e:
                        print(f"Desktop shortcut error in {d_dir}: {e}")

            # Shortcuts: Start Menu
            if self.create_startmenu_var.get():
                for p_dir in get_programs_dirs():
                    try:
                        p_dir.mkdir(parents=True, exist_ok=True)
                        lnk_start = p_dir / "Telegram Most.lnk"
                        create_shortcut(str(target_exe), str(lnk_start), icon_str, "Telegram Most for Windows")
                    except Exception as e:
                        print(f"Start Menu shortcut error in {p_dir}: {e}")

            # Autostart
            self._update_progress_ui(93, "Настройка автозапуска Windows...", "")
            if self.enable_autostart_var.get():
                set_autostart(str(target_exe), enable=True)

            # Uninstaller Creation & Windows Registry Registration
            self._update_progress_ui(97, "Интеграция с диспетчером удаления Windows...", "")
            create_uninstaller_script(target_dir)
            register_uninstaller(target_dir, target_exe, total_size)

            self._update_progress_ui(100, "Установка успешно завершена!", "")
            time.sleep(0.5)
            self.root.after(100, lambda: self._show_step(3))

        except Exception as e:
            self._update_progress_ui(0, f"Ошибка при установке: {e}", "")
            messagebox.showerror("Ошибка установки", f"Не удалось завершить установку:\n{e}")

    def _update_progress_ui(self, pct: int, status: str, detail: str):
        self.root.after(0, lambda: self._apply_progress(pct, status, detail))

    def _apply_progress(self, pct: int, status: str, detail: str):
        self.progress_bar["value"] = pct
        self.status_label.config(text=status)
        self.detail_label.config(text=detail)

    # -------------------------------------------------------------
    # PAGE 4: Completion & Interactive Onboarding Hints
    # -------------------------------------------------------------
    def _build_page_complete(self):
        page = ttk.Frame(self.container)
        self.frames.append(page)

        header = ttk.Label(page, text="🎉 Telegram Most успешно установлен!", style="Header.TLabel")
        header.pack(anchor="w", pady=(0, 4))

        sub = ttk.Label(page, text="Всё готово к работе! Ниже 3 быстрых подсказки для старта:", style="Subheader.TLabel")
        sub.pack(anchor="w", pady=(0, 14))

        # Hint Card 1: BotFather
        c1 = ttk.Frame(page, style="Card.TFrame", padding=12)
        c1.pack(fill="x", pady=4)
        ttk.Label(c1, text="1️⃣  Создайте бота в Telegram (за 1 минуту):", style="CardHeader.TLabel").pack(anchor="w")
        ttk.Label(
            c1,
            text="Найдите официального бота @BotFather в Telegram, отправьте команду /newbot и скопируйте выданный API токен.",
            style="CardText.TLabel"
        ).pack(anchor="w", pady=(2, 0))

        # Hint Card 2: Token
        c2 = ttk.Frame(page, style="Card.TFrame", padding=12)
        c2.pack(fill="x", pady=4)
        ttk.Label(c2, text="2️⃣  Вставьте токен в программу:", style="CardHeader.TLabel").pack(anchor="w")
        ttk.Label(
            c2,
            text="В открывшемся окне настроек вставьте ваш токен в поле «Telegram Bot Token».",
            style="CardText.TLabel"
        ).pack(anchor="w", pady=(2, 0))

        # Hint Card 3: 1-Click Pairing
        c3 = ttk.Frame(page, style="Card.TFrame", padding=12)
        c3.pack(fill="x", pady=4)
        ttk.Label(c3, text="3️⃣  Привяжите ваш Telegram-аккаунт в 1 клик:", style="CardHeader.TLabel").pack(anchor="w")
        ttk.Label(
            c3,
            text="Нажмите зелёную кнопку «⚡ Привязать в 1 клик» и отправьте вашему боту команду /start pair_... Готово!",
            style="CardText.TLabel"
        ).pack(anchor="w", pady=(2, 0))

        # Checkbox launch now
        cb_launch = ttk.Checkbutton(
            page,
            text="Запустить Telegram Most прямо сейчас",
            variable=self.launch_now_var,
            style="TCheckbutton"
        )
        cb_launch.pack(anchor="w", pady=(16, 0))

        # Bottom Buttons
        btn_bar = ttk.Frame(page)
        btn_bar.pack(side="bottom", fill="x", pady=(10, 0))

        finish_btn = ttk.Button(btn_bar, text="Завершить и открыть 🚀", style="Primary.TButton", command=self._finish_and_exit)
        finish_btn.pack(side="right")

    def _finish_and_exit(self):
        target_dir = Path(self.install_dir_var.get().strip())
        target_exe = target_dir / "TelegramMost.exe"

        if self.launch_now_var.get() and target_exe.exists():
            try:
                DETACHED_PROCESS = 0x00000008
                subprocess.Popen(
                    [str(target_exe), "--settings"],
                    cwd=str(target_dir),
                    creationflags=DETACHED_PROCESS,
                    close_fds=True
                )
            except Exception as e:
                print(f"Failed to launch: {e}")

        self.root.destroy()


def main():
    root = tk.Tk()
    app = SetupWizardApp(root)
    root.mainloop()


if __name__ == "__main__":
    main()
