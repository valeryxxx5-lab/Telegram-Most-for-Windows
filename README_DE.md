# 🌉 Telegram Most for Windows (v1.6.0)

[English](README_EN.md) | [Deutsch](README_DE.md) | [Українська](README_UK.md) | [Русский](README.md) | [中文](README_ZH.md) | [Español](README_ES.md)

[![Python Version](https://img.shields.io/badge/python-3.11%2B-blue.svg)](https://www.python.org/)
[![Platform](https://img.shields.io/badge/platform-Windows%2010%2F11-lightgrey.svg)](https://microsoft.com)
[![License: MIT](https://img.shields.io/badge/License-MIT-green.svg)](LICENSE)
![Tests](https://img.shields.io/badge/tests-379%20passed-brightgreen.svg)
![Languages](https://img.shields.io/badge/languages-RU%20%7C%20EN%20%7C%20DE%20%7C%20UK%20%7C%20ZH%20%7C%20ES-blueviolet.svg)
[![Security: Fail-Closed](https://img.shields.io/badge/security-DPAPI%20%2B%20Fail--Closed-blue.svg)](SECURITY.md)

> **Telegram Most for Windows** ist ein autonomes System-Gateway für Windows, das die **Telegram Bot API**, einen **MTProto-Userbot** (Überwachung persönlicher Chats), eine geschützte lokale **REST- / MCP-API** für KI-Agenten und Skripte, eine Fernbedienung für **PotPlayer** und die lokale Medienbibliothek sowie einen integrierten **Auto-Updater über GitHub Releases** vereint.

---

## 🏛 Systemarchitektur

```text
 ┌─────────────────────────────────────────────────────────────────────────┐
 │                             TELEGRAM CLOUD                              │
 │   ┌────────────────────────┐             ┌──────────────────────────┐   │
 │   │ Telegram Bot API       │             │ MTProto Personal Chat    │   │
 │   │ (Bot Long Polling)     │             │ (User Account Updates)   │   │
 │   └───────▲────────────────┴─────────────┴─────────▲────────────────┘   │
 └───────────┼────────────────┬───────────────────────┼────────────────────┘
             │ Long Polling   │ Push / Media          │ Reactions / Updates
             │                ▼                       ▼
 ┌───────────┴────────────────┴───────────────────────┴────────────────────┐
 │                       TELEGRAM MOST FOR WINDOWS                         │
 │                                                                         │
 │  ┌───────────────────────────────┐   ┌───────────────────────────────┐  │
 │  │ Telegram Bridge Core          │   │ UserbotWatcher (MTProto)      │  │
 │  │ • Outbox Watcher (JSON files) │   │ • GetDifference + History Sync│  │
 │  │ • Inbound Queue Router        │   │ • MessageBatcher (25s burst)  │  │
 │  │ • Confirmed Draft Delivery    │   │ • Native Reactions (👍/❤️)    │  │
 │  │ • HITL Approval Buttons       │   │ • Anti-Self-Target Guard      │  │
 │  └───────────────┬───────────────┘   └───────────────┬───────────────┘  │
 │                  │                                   │                  │
 │  ┌───────────────▼───────────────────────────────────▼───────────────┐  │
 │  │ Local Gateway Server (127.0.0.1:41782) & Auto-Updater             │  │
 │  │ • Bearer Token & Windows DPAPI Encrypted Storage                  │  │
 │  │ • PotPlayer Remote, System Media & Local Video Library Explorer   │  │
 │  │ • GitHub Releases Auto-Updater (SHA-256 + Rollback Backup)        │  │
 │  └───────────────────────────────┬───────────────────────────────────┘  │
 └──────────────────────────────────┼──────────────────────────────────────┘
                                    │ Loopback REST / MCP stdio / Outbox
 ┌──────────────────────────────────▼──────────────────────────────────────┐
 │ LOCAL AGENTS, IDE & SCRIPTS (Antigravity / Cursor / Claude Code / CLI)  │
 └─────────────────────────────────────────────────────────────────────────┘
```

---

## 🚀 Hauptfunktionen (v1.6.0)

### 🌐 0. Vollständige Mehrsprachigkeit (RU / EN / DE / UK / ZH / ES)
* **6 Sprachen ab Werk:** Vollständige Lokalisierung für **🇷🇺 Russisch (`ru`)**, **🇬🇧 Englisch (`en`)**, **🇩🇪 Deutsch (`de`)**, **🇺🇦 Ukrainisch (`uk`)**, **🇨🇳 Chinesisch (`zh`)** und **🇪🇸 Spanisch (`es`)**.
* **Sofortiges Umschalten von jedem Einstiegspunkt aus:**
  * **Windows-Einstellungsfenster** (Auswahlfeld `🌐 Sprache` in der unteren Leiste);
  * **Windows-System-Tray** (Untermenü `🌐 Sprache` mit direkter Aktualisierung aller Einträge);
  * **Telegram-Bot** (Befehl `/lang`, Reply-Tastatur-Taste `🌐 Sprache` oder die Schaltfläche innerhalb von `/status`).
* **Synchronisierung aller Bereiche:** Ein Sprachwechsel aktualisiert sofort die Bot-Befehle (`/setMyCommands`), Reply- und Inline-Tastaturen, PotPlayer-/Musik-Fernbedienungen, die Medienbibliothek, Update-Hinweise, Tray-Tooltips sowie die Standardsprache der Spracherkennung STT (`ru-RU` / `en-US` / `de-DE` / `uk-UA` / `zh-CN` / `es-ES`) und wird als `ui_language` in `settings.json` gespeichert.

### 🤖 1. Zweistufige Telegram-Architektur (Bot API + MTProto-Userbot)
* **Bestätigte Entwurfszustellung:** Antwortentwürfe werden erst nach echter MTProto-Zustellbestätigung gelöscht (`12s`-Timeout + `in_flight`-Doppelklickschutz). Bei Netzwerkfehlern oder einem `TokenBucket`-Limit bleibt der Entwurf samt Fehlerursache für einen erneuten 1-Klick-Versuch erhalten.
* **Zweistufiger Schutz vor Selbstversand (Anti-Self-Targeting):** Die Empfängerprüfung in `BridgeCore` und nach der Auflösung in `UserbotWatcher` blockiert zuverlässig Nachrichten oder Reaktionen an „Gespeichertes“ bzw. das eigene Konto (`me`, `@me`, `self`, `@self`, Besitzer-IDs).
* **Lückenlose Wiederherstellung nach Standby und Verbindungsabbrüchen (Catch-Up):**
  * Atomares Speichern von `sync.json` (`mkstemp` + `fsync` + 5-facher `os.replace`-Retry gegen Windows-Dateisperren).
  * Keine verlorenen Nachrichten nach dem Ruhezustand: Bei `DifferenceTooLong` oder veralteten Zeitstempeln (`PERSISTENT_TIMESTAMP_INVALID`) wird der Zustand per `GetState()` zurückgesetzt und verpasste Nachrichten werden mit `FloodWait`-Schutz automatisch aus dem Chatverlauf nachgeladen.
* **MessageBatcher & native Reaktionen:** Bündelt schnell aufeinanderfolgende Nachrichten (25-Sekunden-Fenster mit Verlängerung beim Tippen), normalisiert Reaktions-Emojis (`❤️` / `❤`) und passt die Tippverzögerung (`typing`) dynamisch an die Antwortlänge an.

### 🛡 2. Eigenständiger Betrieb & KI-Agenten-Integration
* **24/7-Betrieb im System-Tray:** Läuft zuverlässig im Hintergrund von Windows, ohne dass ein Terminal oder eine IDE geöffnet bleiben muss.
* **Universelles Outbox-, REST- & MCP-Gateway:** Externe Skripte und KI-Agenten (Antigravity, Cursor, Claude Code) können Nachrichten und Medien senden, Tokens streamen und Bestätigungen anfordern — über JSON-Dateien im Ordner `outbox`, über die lokale REST-API oder über den MCP-stdio-Proxy (`src/mcp/stdio_server.py`).
* **Multi-Bridge-Unterstützung:** Gleichzeitiger, isolierter Betrieb mehrerer Telegram-Bridges und Bots in einem Prozess.
* **Human-in-the-Loop (HITL):** Inline-Bestätigungsschaltflächen in Telegram vor sensiblen Aktionen auf dem PC.

### 🎬 3. PotPlayer-Fernbedienung & Windows-Multimedia
* **PotPlayer-Inline-Fernbedienung:** Wiedergabe/Pause, ±30 Sek. Spulen, Lautstärke, Stummschaltung und Vollbild direkt im Telegram-Chat.
* **System-Mediencontroller:** Steuerung von Hintergrundwiedergabe und Systemlautstärke in Windows (Spotify, YouTube, Yandex Music usw.).
* **Lokaler Medienbibliothek-Explorer:** Durchsuchen lokaler Film- und Serienordner mit Seitennavigation und 1-Klick-Start im Player.

### 🔄 4. Automatische Updates über GitHub Releases
* **Hintergrundprüfung auf Releases:** `AutoUpdateService` prüft alle 24 Stunden GitHub `/releases/latest` mit ETag-Unterstützung (`304 Not Modified`), um API-Kontingente zu schonen.
* **Verpflichtende SHA-256-Prüfung:** Heruntergeladene Archive werden gegen `SHA256_CHECKSUMS.txt` verifiziert; beschädigte oder manipulierte Dateien werden sofort gelöscht.
* **Sicheres Update mit Rollback (`tools/apply_update.vbs`):** Erstellt ein Backup (`backup_vX.Y.Z`), aktualisiert die Programmdateien sauber, lässt alle Benutzerdaten in `%APPDATA%\TelegramMost` unangetastet und startet die Anwendung automatisch neu in den System-Tray.

### 🔒 5. Security by Design
* **Windows-DPAPI-Verschlüsselung:** Bot-Tokens und Zugangsdaten werden verschlüsselt über `CryptProtectData` auf der Festplatte gespeichert.
* **Fail-Closed Loopback-Bindung:** Das lokale REST-Gateway lauscht ausschließlich auf `127.0.0.1`, blockiert DNS-Rebinding sowie Browser-CSRF und verlangt ein kryptografisch starkes Bearer-Token.
* **Prompt-Isolation:** Eingehende Nachrichten werden in bereinigten `<USER_TELEGRAM_MESSAGE>`- und `<UNTRUSTED_EXTERNAL_MESSAGE>`-Trennzeichen an den KI-Agenten übergeben.

---

## 📦 Schnellstart

### Option 1: Standard-Windows-Installationsprogramm (empfohlen)
1. Laden Sie **`Telegram_Most_v1.6.0_Setup.exe`** von der Seite [Releases](https://github.com/valeryxxx5-lab/Telegram-Most-for-Windows/releases/latest) herunter.
2. Starten Sie den Assistenten: Wählen Sie die Einrichtungssprache (`RU / EN / DE / UK / ZH / ES`), den Installationsmodus (**Nur für aktuellen Benutzer** ohne Admin-Rechte oder **Für alle Benutzer**), den Zielordner, Verknüpfungen sowie die Autostart-Option (standardmäßig wird der verzögerte Start 5 Minuten nach der Anmeldung empfohlen).
3. Im Assistenten selbst sind eine Vorbereitungscheckliste vor der Installation sowie Tipps für den ersten Start integriert.

### Option 2: Portable ZIP-Version (ohne Installation)
1. Laden Sie **`Telegram_Most_v1.6.0_Portable_Release.zip`** von [Releases](https://github.com/valeryxxx5-lab/Telegram-Most-for-Windows/releases/latest) herunter *(dasselbe Archiv nutzt auch der integrierte Auto-Updater)*.
2. Entpacken Sie das Archiv in einen beliebigen Ordner (z. B. `D:\Programs\TelegramMost`).
3. Starten Sie **`start_now.vbs`** (oder `TelegramMost.exe --minimized`), um die Anwendung lautlos im System-Tray zu öffnen.
4. *(Optional)* Für einen verzögerten Start nach der Windows-Anmeldung legen Sie eine Verknüpfung zu **`delayed_autostart.vbs`** im Autostart-Ordner (`Win + R` → `shell:startup`) ab.

### Option 3: Start aus dem Quellcode
```bat
git clone https://github.com/valeryxxx5-lab/Telegram-Most-for-Windows.git
cd Telegram-Most-for-Windows

python -m venv venv
venv\Scripts\activate

pip install -r requirements.txt

copy .env.example .env
:: Konfigurieren Sie die Zugangsdaten in .env oder über das grafische Einstellungsfenster:
python src/app_main.py --settings
```

---

## ⚙️ Ersteinrichtung (in 1 Minute)

Öffnen Sie das Einstellungsfenster über das Tray-Symbol (oder starten Sie mit `--settings`):

1. **Bot Token** — Erstellen Sie einen Bot bei [@BotFather](https://t.me/BotFather) in Telegram, fügen Sie das Token in das Feld `Telegram Bot Token` ein und klicken Sie auf **Speichern & Anwenden**.
2. **Allowed User ID (1-Klick-Kopplung)** — Klicken Sie neben dem ID-Feld auf **🔗 1-Klick-Kopplung** und senden Sie den kopierten Befehl `/start pair_...` an Ihren Bot in Telegram, um Ihre ID automatisch zu verknüpfen *(alternativ können Sie Ihre numerische ID über [@userinfobot](https://t.me/userinfobot) abrufen und manuell eintragen)*. Alle anderen IDs werden strikt im Fail-Closed-Verfahren blockiert.
3. **KI-Sitzung / MCP verbinden (Optional)** — Wählen Sie Ihre aktive Antigravity-Sitzung per Klick auf **⚡ Letzter Chat** oder kopieren Sie die fertige MCP-JSON-Konfiguration auf dem Tab **🌐 REST / MCP Gateway** für Cursor oder Claude Code.
4. **Sprachnachrichten (Optional)** — Für die Spracherkennung wird `FFmpeg` benötigt (systemweite Installation per `winget install Gyan.FFmpeg` oder geprüfter Direkt-Download per `python tools/download_ffmpeg.py`).
5. **MTProto-Überwachung persönlicher Chats (Optional)** — Für `UserbotWatcher` und native Reaktionen erstellen Sie `API_ID` und `API_HASH` unter [my.telegram.org](https://my.telegram.org) und führen einmalig `python tools/auth_userbot.py` zur Anmeldung aus.

Alle Benutzerkonfigurationen, verschlüsselten Tokens, Sitzungsdateien und Protokolle befinden sich getrennt vom Programmordner unter `%APPDATA%\TelegramMost`.

---

## 🧪 Tests

Die Testsuite deckt die Bridge-Logik, die Sicherheit des lokalen REST-Gateways, den MCP-stdio-Proxy, die Integrität des Auto-Updaters, DPAPI-Verschlüsselung sowie Randfälle in `UserbotWatcher` ab:

```bat
pip install -r requirements-dev.txt
pytest tests/ -q -rs
```

*(Falls auf dem System ein lokaler HTTP-Proxy aktiv ist, setzen Sie `NO_PROXY=127.0.0.1,localhost` für lokale Loopback-Tests.)*

Aktuelles Testergebnis für **v1.6.0**: **`379 passed, 2 skipped`** (0 Fehler).

---

## 📄 Lizenz & Sicherheit

* Lizenz: [MIT](LICENSE)
* Sicherheitsrichtlinie & Bedrohungsmodell: [SECURITY.md](SECURITY.md)
