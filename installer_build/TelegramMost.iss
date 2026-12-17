; Inno Setup 6 Script for Telegram Most for Windows
; Builds a standard multilingual Windows installer with per-user / admin privilege selection,
; destination directory picker, built-in setup hints, 3-way autostart choice, and clean uninstaller.

#ifndef AppVersion
  #define AppVersion "1.5.0"
#endif

#ifndef SourceDir
  #define SourceDir "..\dist\TelegramMost"
#endif

[Setup]
AppId={{8E9A74C1-3F5D-4B8E-9C12-4F6E2A1B8D40}
AppName=Telegram Most for Windows
AppVersion={#AppVersion}
AppVerName=Telegram Most for Windows v{#AppVersion}
VersionInfoVersion={#AppVersion}.0
VersionInfoProductVersion={#AppVersion}
VersionInfoDescription=Telegram Most for Windows Setup
AppPublisher=Telegram Most Project
AppPublisherURL=https://github.com/valeryxxx5-lab/Telegram-Most-for-Windows
AppSupportURL=https://github.com/valeryxxx5-lab/Telegram-Most-for-Windows/issues
AppUpdatesURL=https://github.com/valeryxxx5-lab/Telegram-Most-for-Windows/releases
PrivilegesRequired=lowest
PrivilegesRequiredOverridesAllowed=dialog
DefaultDirName={autopf}\Telegram Most for Windows
DefaultGroupName=Telegram Most for Windows
DisableDirPage=no
DisableProgramGroupPage=auto
AllowNoIcons=yes
WizardStyle=modern
ShowLanguageDialog=yes
UsePreviousLanguage=no
LanguageDetectionMethod=none
SetupIconFile=app.ico
UninstallDisplayIcon={app}\TelegramMost.exe
OutputDir=dist
OutputBaseFilename=Telegram_Most_v{#AppVersion}_Setup
Compression=lzma2/max
SolidCompression=yes
ArchitecturesAllowed=x64compatible
ArchitecturesInstallIn64BitMode=x64compatible
CloseApplications=yes
RestartApplications=no

[Languages]
Name: "english"; MessagesFile: "compiler:Default.isl"; LicenseFile: "guides\license_en.txt"; InfoBeforeFile: "guides\info_before_en.txt"; InfoAfterFile: "guides\info_after_en.txt"
Name: "russian"; MessagesFile: "compiler:Languages\Russian.isl"; LicenseFile: "guides\license_ru.txt"; InfoBeforeFile: "guides\info_before_ru.txt"; InfoAfterFile: "guides\info_after_ru.txt"
Name: "german"; MessagesFile: "compiler:Languages\German.isl"; LicenseFile: "guides\license_de.txt"; InfoBeforeFile: "guides\info_before_de.txt"; InfoAfterFile: "guides\info_after_de.txt"
Name: "ukrainian"; MessagesFile: "compiler:Languages\Ukrainian.isl"; LicenseFile: "guides\license_uk.txt"; InfoBeforeFile: "guides\info_before_uk.txt"; InfoAfterFile: "guides\info_after_uk.txt"
Name: "spanish"; MessagesFile: "compiler:Languages\Spanish.isl"; LicenseFile: "guides\license_es.txt"; InfoBeforeFile: "guides\info_before_es.txt"; InfoAfterFile: "guides\info_after_es.txt"
Name: "chinese"; MessagesFile: "languages\ChineseSimplified.isl"; LicenseFile: "guides\license_zh.txt"; InfoBeforeFile: "guides\info_before_zh.txt"; InfoAfterFile: "guides\info_after_zh.txt"

[CustomMessages]
russian.TaskDesktop=Создать ярлык на рабочем столе
russian.AutostartGroup=Автозапуск с Windows:
russian.TaskAutostartDelayed=Отложенный автозапуск (через 5 мин после входа, рекомендуется)
russian.TaskAutostartImmediate=Обычный автозапуск сразу при входе в Windows
russian.TaskAutostartNone=Без автозапуска (запускать вручную)
russian.LaunchApp=Запустить Telegram Most сейчас (в системном трее)
russian.SettingsShortcut=Настройки Telegram Most
russian.UninstallShortcut=Удалить Telegram Most
russian.AppRunningInstallPrompt=Программа Telegram Most for Windows сейчас запущена в системном трее.%n%nЗакрыть программу автоматически и продолжить установку?
russian.AppRunningUninstallPrompt=Программа Telegram Most for Windows сейчас запущена в системном трее.%n%nЗакрыть программу автоматически и продолжить удаление?
russian.RemoveUserDataPrompt=Удалить также сохранённые настройки, токены и сессии Telegram (%APPDATA%\TelegramMost)?%n%nНажмите «Нет», чтобы сохранить ваши данные для будущих установок.

english.TaskDesktop=Create a desktop shortcut
english.AutostartGroup=Windows Startup:
english.TaskAutostartDelayed=Delayed autostart (5 min after login, recommended)
english.TaskAutostartImmediate=Immediate autostart at Windows login
english.TaskAutostartNone=Do not start automatically (manual launch)
english.LaunchApp=Launch Telegram Most now (system tray)
english.SettingsShortcut=Telegram Most Settings
english.UninstallShortcut=Uninstall Telegram Most
english.AppRunningInstallPrompt=Telegram Most for Windows is currently running in the system tray.%n%nClose the application automatically and continue installation?
english.AppRunningUninstallPrompt=Telegram Most for Windows is currently running in the system tray.%n%nClose the application automatically and continue uninstalling?
english.RemoveUserDataPrompt=Also remove saved settings, encrypted tokens, and Telegram sessions (%APPDATA%\TelegramMost)?%n%nClick No to keep your configuration for future installations.

german.TaskDesktop=Desktop-Symbol erstellen
german.AutostartGroup=Windows-Autostart:
german.TaskAutostartDelayed=Verzögerter Autostart (5 Min. nach Anmeldung, empfohlen)
german.TaskAutostartImmediate=Sofortiger Autostart bei der Windows-Anmeldung
german.TaskAutostartNone=Kein Autostart (manuell starten)
german.LaunchApp=Telegram Most jetzt starten (System Tray)
german.SettingsShortcut=Telegram Most Einstellungen
german.UninstallShortcut=Telegram Most deinstallieren
german.AppRunningInstallPrompt=Telegram Most for Windows läuft derzeit im System Tray.%n%nAnwendung automatisch schließen und Installation fortsetzen?
german.AppRunningUninstallPrompt=Telegram Most for Windows läuft derzeit im System Tray.%n%nAnwendung automatisch schließen und Deinstallation fortsetzen?
german.RemoveUserDataPrompt=Gespeicherte Einstellungen, Token und Telegram-Sitzungen (%APPDATA%\TelegramMost) ebenfalls entfernen?%n%nKlicken Sie auf Nein, um Ihre Daten für zukünftige Installationen zu behalten.

ukrainian.TaskDesktop=Створити ярлик на робочому столі
ukrainian.AutostartGroup=Автозапуск із Windows:
ukrainian.TaskAutostartDelayed=Відкладений автозапуск (через 5 хв після входу, рекомендовано)
ukrainian.TaskAutostartImmediate=Звичайний автозапуск одразу під час входу у Windows
ukrainian.TaskAutostartNone=Без автозапуску (запускати вручну)
ukrainian.LaunchApp=Запустити Telegram Most зараз (у системному треї)
ukrainian.SettingsShortcut=Налаштування Telegram Most
ukrainian.UninstallShortcut=Видалити Telegram Most
ukrainian.AppRunningInstallPrompt=Програма Telegram Most for Windows зараз запущена в системному треї.%n%nЗакрити програму автоматично та продовжити встановлення?
ukrainian.AppRunningUninstallPrompt=Програма Telegram Most for Windows зараз запущена в системному треї.%n%nЗакрити програму автоматично та продовжити видалення?
ukrainian.RemoveUserDataPrompt=Видалити також збережені налаштування, токени та сесії Telegram (%APPDATA%\TelegramMost)?%n%nНатисніть «Ні», щоб зберегти ваші дані для майбутніх встановлень.

spanish.TaskDesktop=Crear un acceso directo en el escritorio
spanish.AutostartGroup=Inicio automático con Windows:
spanish.TaskAutostartDelayed=Inicio automático diferido (5 min tras iniciar sesión, recomendado)
spanish.TaskAutostartImmediate=Inicio automático estándar al iniciar Windows
spanish.TaskAutostartNone=Sin inicio automático (iniciar manualmente)
spanish.LaunchApp=Iniciar Telegram Most ahora (en la bandeja del sistema)
spanish.SettingsShortcut=Configuración de Telegram Most
spanish.UninstallShortcut=Desinstalar Telegram Most
spanish.AppRunningInstallPrompt=Telegram Most for Windows se está ejecutando actualmente en la bandeja del sistema.%n%n¿Desea cerrar el programa automáticamente y continuar con la instalación?
spanish.AppRunningUninstallPrompt=Telegram Most for Windows se está ejecutando actualmente en la bandeja del sistema.%n%n¿Desea cerrar el programa automáticamente y continuar con la desinstalación?
spanish.RemoveUserDataPrompt=¿Desea eliminar también la configuración guardada, tokens y sesiones de Telegram (%APPDATA%\TelegramMost)?%n%nHaga clic en «No» para conservar sus datos para futuras instalaciones.

chinese.TaskDesktop=创建桌面快捷方式
chinese.AutostartGroup=随 Windows 自动启动：
chinese.TaskAutostartDelayed=延迟自动启动（登录后 5 分钟，推荐）
chinese.TaskAutostartImmediate=常规自动启动（登录 Windows 时立即启动）
chinese.TaskAutostartNone=不自动启动（手动启动）
chinese.LaunchApp=立即启动 Telegram Most（最小化到系统托盘）
chinese.SettingsShortcut=Telegram Most 设置
chinese.UninstallShortcut=卸载 Telegram Most
chinese.AppRunningInstallPrompt=Telegram Most for Windows 当前正在系统托盘中运行。%n%n是否自动关闭该程序并继续安装？
chinese.AppRunningUninstallPrompt=Telegram Most for Windows 当前正在系统托盘中运行。%n%n是否自动关闭该程序并继续卸载？
chinese.RemoveUserDataPrompt=是否同时删除已保存的设置、令牌和 Telegram 会话文件（%APPDATA%\TelegramMost）？%n%n单击“否”以保留您的个人数据供今后安装使用。

[Tasks]
Name: "desktopicon"; Description: "{cm:TaskDesktop}"; GroupDescription: "{cm:AdditionalIcons}"
Name: "autostart_delayed"; Description: "{cm:TaskAutostartDelayed}"; GroupDescription: "{cm:AutostartGroup}"; Flags: exclusive
Name: "autostart_immediate"; Description: "{cm:TaskAutostartImmediate}"; GroupDescription: "{cm:AutostartGroup}"; Flags: exclusive unchecked
Name: "autostart_none"; Description: "{cm:TaskAutostartNone}"; GroupDescription: "{cm:AutostartGroup}"; Flags: exclusive unchecked

[Files]
Source: "{#SourceDir}\*"; DestDir: "{app}"; Flags: ignoreversion recursesubdirs createallsubdirs

[Icons]
Name: "{group}\Telegram Most"; Filename: "{app}\TelegramMost.exe"; Parameters: "--minimized"; WorkingDir: "{app}"; IconFilename: "{app}\TelegramMost.exe"
Name: "{group}\{cm:SettingsShortcut}"; Filename: "{app}\TelegramMost.exe"; Parameters: "--settings"; WorkingDir: "{app}"; IconFilename: "{app}\TelegramMost.exe"
Name: "{group}\{cm:UninstallShortcut}"; Filename: "{uninstallexe}"
Name: "{autodesktop}\Telegram Most"; Filename: "{app}\TelegramMost.exe"; Parameters: "--minimized"; WorkingDir: "{app}"; IconFilename: "{app}\TelegramMost.exe"; Tasks: desktopicon

[Registry]
Root: HKA; Subkey: "Software\Microsoft\Windows\CurrentVersion\Run"; ValueType: string; ValueName: "TelegramMost"; ValueData: "wscript.exe ""{app}\delayed_autostart.vbs"""; Flags: uninsdeletevalue; Tasks: autostart_delayed
Root: HKA; Subkey: "Software\Microsoft\Windows\CurrentVersion\Run"; ValueType: string; ValueName: "TelegramMost"; ValueData: """{app}\TelegramMost.exe"" --minimized"; Flags: uninsdeletevalue; Tasks: autostart_immediate
Root: HKA; Subkey: "Software\Microsoft\Windows\CurrentVersion\Run"; ValueType: none; ValueName: "TelegramMost"; Flags: deletevalue; Tasks: autostart_none

[Run]
Filename: "{app}\TelegramMost.exe"; Parameters: "--minimized"; Description: "{cm:LaunchApp}"; Flags: nowait postinstall skipifsilent

[Code]
function FormatPromptMsg(const MsgKey: string): string;
begin
  Result := CustomMessage(MsgKey);
  StringChangeEx(Result, '%n', #13#10, True);
end;

function IsTelegramMostRunning(): Boolean;
var
  ResultCode: Integer;
begin
  Result := False;
  if Exec(
    ExpandConstant('{cmd}'),
    '/C tasklist /FI "IMAGENAME eq TelegramMost.exe" /NH | find /I "TelegramMost.exe"',
    '',
    SW_HIDE,
    ewWaitUntilTerminated,
    ResultCode
  ) then
  begin
    Result := (ResultCode = 0);
  end;
end;

procedure CloseTelegramMost();
var
  ResultCode: Integer;
begin
  Exec(
    ExpandConstant('{sys}\taskkill.exe'),
    '/IM TelegramMost.exe /F /T',
    '',
    SW_HIDE,
    ewWaitUntilTerminated,
    ResultCode
  );
  Sleep(600);
end;

function PrepareToInstall(var NeedsRestart: Boolean): String;
begin
  Result := '';
  if IsTelegramMostRunning() then
  begin
    if WizardSilent() then
    begin
      CloseTelegramMost();
    end
    else
    begin
      if MsgBox(FormatPromptMsg('AppRunningInstallPrompt'), mbConfirmation, MB_YESNO or MB_DEFBUTTON1) = IDYES then
      begin
        CloseTelegramMost();
      end
      else
      begin
        Result := FormatPromptMsg('AppRunningInstallPrompt');
      end;
    end;
  end;
end;

function InitializeUninstall(): Boolean;
begin
  Result := True;
  if IsTelegramMostRunning() then
  begin
    if UninstallSilent() then
    begin
      CloseTelegramMost();
    end
    else
    begin
      if MsgBox(FormatPromptMsg('AppRunningUninstallPrompt'), mbConfirmation, MB_YESNO or MB_DEFBUTTON1) = IDYES then
      begin
        CloseTelegramMost();
      end
      else
      begin
        Result := False;
      end;
    end;
  end;
end;

procedure CurUninstallStepChanged(CurUninstallStep: TUninstallStep);
var
  DataDir: string;
begin
  if CurUninstallStep = usPostUninstall then
  begin
    DataDir := ExpandConstant('{userappdata}\TelegramMost');
    if (not UninstallSilent()) and DirExists(DataDir) then
    begin
      if MsgBox(FormatPromptMsg('RemoveUserDataPrompt'), mbConfirmation, MB_YESNO or MB_DEFBUTTON2) = IDYES then
      begin
        DelTree(DataDir, True, True, True);
      end;
    end;
  end;
end;
