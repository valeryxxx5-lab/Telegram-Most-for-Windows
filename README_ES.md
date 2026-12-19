# 🌉 Telegram Most for Windows (v1.6.0)

[English](README_EN.md) | [Deutsch](README_DE.md) | [Українська](README_UK.md) | [Русский](README.md) | [中文](README_ZH.md) | [Español](README_ES.md)

[![Python Version](https://img.shields.io/badge/python-3.11%2B-blue.svg)](https://www.python.org/)
[![Platform](https://img.shields.io/badge/platform-Windows%2010%2F11-lightgrey.svg)](https://microsoft.com)
[![License: MIT](https://img.shields.io/badge/License-MIT-green.svg)](LICENSE)
![Tests](https://img.shields.io/badge/tests-379%20passed-brightgreen.svg)
![Languages](https://img.shields.io/badge/languages-RU%20%7C%20EN%20%7C%20DE%20%7C%20UK%20%7C%20ZH%20%7C%20ES-blueviolet.svg)
[![Security: Fail-Closed](https://img.shields.io/badge/security-DPAPI%20%2B%20Fail--Closed-blue.svg)](SECURITY.md)

> **Telegram Most for Windows** es una pasarela de sistema autónoma para Windows que unifica **Telegram Bot API**, un **Userbot MTProto** (supervisión de chats personales), una **API REST / MCP** local protegida para agentes de IA y scripts, control remoto para **PotPlayer** y videoteca local, además de un **sistema de actualización automática mediante GitHub Releases**.

---

## 🏛 Arquitectura del sistema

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

## 🚀 Funciones principales (v1.6.0)

### 🌐 0. Multilingüe completo (RU / EN / DE / UK / ZH / ES)
* **6 idiomas integrados por defecto:** localización completa de la interfaz para **🇷🇺 Русский (`ru`)**, **🇬🇧 English (`en`)**, **🇩🇪 Deutsch (`de`)**, **🇺🇦 Українська (`uk`)**, **🇨🇳 中文 (`zh`)** y **🇪🇸 Español (`es`)**.
* **Cambio instantáneo desde cualquier lugar:**
  * En la **ventana de Configuración de Windows** (selector desplegable `🌐 Idioma` en la barra inferior);
  * En la **bandeja del sistema de Windows** (submenú `🌐 Idioma` con actualización inmediata de todos los elementos);
  * En el **bot de Telegram** (comando `/lang`, botón `🌐 Idioma` en el teclado Reply o botón en `/status`).
* **Sincronización integral:** al cambiar de idioma se actualizan al instante los comandos del bot (`/setMyCommands`), los teclados Reply e Inline, los controles de PotPlayer y música, la videoteca, los avisos de actualización, las descripciones de la bandeja del sistema y el idioma de reconocimiento de voz STT (`ru-RU` / `en-US` / `de-DE` / `uk-UA` / `zh-CN` / `es-ES`), guardándose de forma persistente en `settings.json` (`ui_language`).

### 🤖 1. Arquitectura dual de Telegram (Bot API + Userbot MTProto)
* **Entrega confirmada de borradores:** los borradores de respuesta solo se eliminan tras la confirmación real de envío desde MTProto (tiempo de espera `12s` + protección `in_flight` contra doble clic). Si hay un fallo de red o límite de `TokenBucket`, el borrador se conserva junto con el motivo del error para reintentarlo en 1 clic.
* **Doble protección contra autoenvío (Anti-Self-Targeting):** comprobación en `BridgeCore` y segunda validación tras resolver el destinatario en `UserbotWatcher`, bloqueando de forma segura el envío de mensajes o reacciones a «Mensajes guardados» o a la propia cuenta (`me`, `@me`, `self`, `@self`, ID del propietario).
* **Recuperación sin pérdidas tras suspensión o cortes (Catch-Up):**
  * Guardado atómico de `sync.json` (`mkstemp` + `fsync` + 5 reintentos de `os.replace` frente a bloqueos de Windows).
  * Sin pérdida de mensajes tras suspender el equipo: ante `DifferenceTooLong` o estado obsoleto (`PERSISTENT_TIMESTAMP_INVALID`), el estado se restablece con `GetState()` y los mensajes perdidos se descargan automáticamente del historial de los chats supervisados con protección contra `FloodWait`.
* **MessageBatcher y reacciones nativas:** agrupa ráfagas rápidas de mensajes entrantes (ventana de 25 s con extensión si el contacto sigue escribiendo), normaliza emojis de reacción (`❤️` / `❤`) y adapta la pausa del indicador `typing` según la longitud del texto.

### 🛡 2. Autonomía e integración con agentes de IA
* **Funcionamiento 24/7 en la bandeja del sistema:** se ejecuta en segundo plano en Windows sin necesidad de mantener abierta una terminal o un IDE.
* **Pasarela universal Outbox, REST y MCP:** scripts externos y agentes de IA (Antigravity, Cursor, Claude Code) pueden enviar mensajes y archivos multimedia, transmitir tokens en tiempo real y solicitar confirmaciones mediante archivos `.json` en `outbox`, la API REST local o el proxy MCP stdio (`src/mcp/stdio_server.py`).
* **Soporte Multi-Bridge:** ejecución simultánea e independiente de varios puentes y bots en un mismo proceso.
* **Aprobación humana (Human-in-the-Loop, HITL):** botones inline de confirmación en Telegram antes de ejecutar acciones sensibles en el equipo.

### 🎬 3. Control remoto de PotPlayer y multimedia de Windows
* **Control táctil para PotPlayer:** reproducir/pausar, avance/retroceso ±30 s, volumen, silencio y pantalla completa directamente desde el chat de Telegram.
* **Controlador multimedia del sistema:** control de reproducción en segundo plano y volumen maestro en Windows (Spotify, YouTube, Yandex Music, etc.).
* **Explorador de videoteca:** navegación paginada por carpetas locales de películas y series con reproducción en 1 clic.

### 🔄 4. Actualizaciones automáticas mediante GitHub Releases
* **Comprobación en segundo plano:** `AutoUpdateService` consulta `/releases/latest` en GitHub cada 24 horas con soporte ETag (`304 Not Modified`) para no consumir cuota de API.
* **Verificación obligatoria SHA-256:** el archivo descargado se verifica frente a `SHA256_CHECKSUMS.txt`; cualquier archivo dañado o alterado se elimina de inmediato.
* **Actualización segura con reversión (`tools/apply_update.vbs`):** crea una copia de respaldo (`backup_vX.Y.Z`), reemplaza limpiamente los archivos del programa sin tocar la configuración, tokens ni sesiones en `%APPDATA%\TelegramMost` y reinicia el puente en la bandeja del sistema.

### 🔒 5. Seguridad por diseño
* **Cifrado Windows DPAPI:** tokens de bots y credenciales guardados en disco de forma cifrada mediante Windows Data Protection API (`CryptProtectData`).
* **API Loopback Fail-Closed:** la pasarela REST local escucha exclusivamente en `127.0.0.1`, protege frente a DNS Rebinding y CSRF desde navegadores, y exige un token Bearer criptográfico.
* **Aislamiento de prompts:** los mensajes entrantes de usuarios y chats externos se entregan al agente de IA dentro de delimitadores XML saneados (`<USER_TELEGRAM_MESSAGE>` / `<UNTRUSTED_EXTERNAL_MESSAGE>`).

---

## 📦 Inicio rápido

### Opción 1. Instalador estándar de Windows (recomendado)
1. Descargue **`Telegram_Most_v1.6.0_Setup.exe`** desde la página [Releases](https://github.com/valeryxxx5-lab/Telegram-Most-for-Windows/releases/latest).
2. Ejecute el asistente: elija el idioma (`RU / EN / DE / UK / ZH / ES`), el modo de instalación (**Solo para mí** sin privilegios de administrador o **Para todos los usuarios**), la carpeta de destino, accesos directos y el modo de inicio automático (por defecto se recomienda el inicio diferido 5 minutos después de iniciar sesión).
3. El propio instalador incluye una guía de preparación y consejos para el primer arranque.

### Opción 2. Versión portátil (ZIP sin instalación)
1. Descargue **`Telegram_Most_v1.6.0_Portable_Release.zip`** desde [Releases](https://github.com/valeryxxx5-lab/Telegram-Most-for-Windows/releases/latest) *(el actualizador automático integrado utiliza este mismo archivo)*.
2. Descomprima el archivo en cualquier carpeta (por ejemplo, `D:\Programs\TelegramMost`).
3. Ejecute **`start_now.vbs`** (o `TelegramMost.exe --minimized`) para iniciar la aplicación en la bandeja del sistema.
4. *(Opcional)* Para el inicio automático con Windows, cree un acceso directo a **`delayed_autostart.vbs`** en la carpeta Inicio (`Win + R` → `shell:startup`).

### Opción 3. Ejecución desde el código fuente
```bat
git clone https://github.com/valeryxxx5-lab/Telegram-Most-for-Windows.git
cd Telegram-Most-for-Windows

python -m venv venv
venv\Scripts\activate

pip install -r requirements.txt

copy .env.example .env
:: Configure los parámetros en .env o utilice la ventana gráfica de ajustes:
python src/app_main.py --settings
```

---

## ⚙️ Configuración inicial (en 1 minuto)

Abra la ventana de ajustes haciendo clic en el icono de la bandeja del sistema (o ejecute con `--settings`):

1. **Bot Token** — cree un bot con [@BotFather](https://t.me/BotFather) en Telegram, pegue el token en el campo `Telegram Bot Token` y pulse **Guardar y aplicar**.
2. **Allowed User ID (Vinculación en 1 clic)** — pulse **🔗 Vincular en 1 clic** junto al campo de ID y envíe el comando copiado `/start pair_...` a su bot en Telegram para asociar su cuenta automáticamente *(o obtenga su ID numérico mediante [@userinfobot](https://t.me/userinfobot) e introdúzcalo manualmente)*. Todos los demás usuarios quedan bloqueados de forma estricta.
3. **Conectar agente de IA / MCP (Opcional)** — seleccione su sesión activa de Antigravity con **⚡ Último chat** o copie la configuración JSON lista para MCP en la pestaña **🌐 Pasarela REST / MCP** para Cursor o Claude Code.
4. **Mensajes de voz (Opcional)** — la transcripción requiere `FFmpeg` (`winget install Gyan.FFmpeg` o descarga verificada con `python tools/download_ffmpeg.py`).
5. **Supervisión de chats personales MTProto (Opcional)** — para habilitar `UserbotWatcher` y reacciones rápidas, obtenga `API_ID` y `API_HASH` en [my.telegram.org](https://my.telegram.org) y ejecute una vez `python tools/auth_userbot.py`.

Todos los archivos de configuración, tokens cifrados, sesiones y registros del usuario se guardan en `%APPDATA%\TelegramMost`, separados de la carpeta del programa.

---

## 🧪 Pruebas

La batería de pruebas automatizadas verifica la lógica del puente, la seguridad de la pasarela REST local, el proxy MCP stdio, la integridad del actualizador automático, el cifrado DPAPI y los casos límite de `UserbotWatcher`:

```bat
pip install -r requirements-dev.txt
pytest tests/ -q -rs
```

*(Si su sistema utiliza un proxy HTTP local, defina `NO_PROXY=127.0.0.1,localhost` para ejecutar las pruebas de loopback.)*

Ejecución actual **v1.6.0**: **`379 passed, 2 skipped`** (0 errores).

---

## 📄 Licencia y seguridad

* Licencia: [MIT](LICENSE)
* Política de seguridad y modelo de amenazas: [SECURITY.md](SECURITY.md)
