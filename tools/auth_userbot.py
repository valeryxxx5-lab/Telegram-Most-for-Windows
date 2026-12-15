import os
import json
import base64
import sys
from pathlib import Path

# Fix Windows console UTF-8 output
if sys.platform == 'win32':
    try:
        sys.stdout.reconfigure(encoding='utf-8')
        sys.stderr.reconfigure(encoding='utf-8')
    except Exception:
        pass
# Add project root to sys.path so src imports work
PROJECT_ROOT = Path(__file__).resolve().parent.parent
if str(PROJECT_ROOT) not in sys.path:
    sys.path.insert(0, str(PROJECT_ROOT))

try:
    from src.utils.dpapi_helper import unprotect_secret
except ImportError:
    def unprotect_secret(s: str) -> str:
        return s

def _decrypt_dpapi(encrypted_str: str) -> str:
    """Backward compatible wrapper for unprotect_secret."""
    return unprotect_secret(encrypted_str)

from pyrogram import Client

def main():
    print("==================================================")
    print("   Telegram Most for Windows - Userbot Auth")
    print("==================================================")
    
    appdata = os.environ.get('APPDATA', '')
    if not appdata:
        appdata = str(Path.home() / 'AppData' / 'Roaming')
        
    base_dir = Path(appdata) / 'TelegramMost'
    settings_path = base_dir / 'config' / 'settings.json'
    
    api_id = int(os.environ.get('TELEGRAM_API_ID', 0) or 0)
    api_hash = os.environ.get('TELEGRAM_API_HASH', '')
    session_path = str(base_dir / 'telegram_user_session.session')

    if settings_path.exists():
        try:
            with open(settings_path, 'r', encoding='utf-8') as f:
                settings = json.load(f)
                watcher_settings = settings.get('watcher', {})
                api_id = watcher_settings.get('api_id', api_id) or api_id
                api_hash_raw = watcher_settings.get('api_hash', api_hash)
                session_path = watcher_settings.get('session_path', session_path) or session_path
                
                if api_hash_raw:
                    api_hash = unprotect_secret(api_hash_raw)
        except Exception as e:
            print(f"Предупреждение при чтении настроек: {e}")

    if not api_id or not api_hash:
        print("Telegram API ID и API Hash не найдены в settings.json или переменных окружения.")
        if not api_id:
            try:
                raw_id = input("Введите Telegram API ID: ").strip()
                api_id = int(raw_id)
            except (ValueError, EOFError):
                print("Некорректный API ID.")
                return
        if not api_hash:
            try:
                api_hash = input("Введите Telegram API Hash: ").strip()
            except EOFError:
                pass
            if not api_hash:
                print("API Hash не может быть пустым.")
                return

    session_name = session_path
    if session_name.endswith('.session'):
        session_name = session_name[:-8]

    print(f"• API ID: {api_id}")
    print(f"• Файл сессии: {session_name}.session")
    print("--------------------------------------------------")
    print("Сейчас Telegram запросит номер телефона (в формате +375... или +7...)")
    print("и проверочный код из приложения Telegram.")
    print("--------------------------------------------------\n")
    
    Path(session_name).parent.mkdir(parents=True, exist_ok=True)

    session_file = Path(f"{session_name}.session")
    session_journal = Path(f"{session_name}.session-journal")

    client = Client(name=session_name, api_id=api_id, api_hash=api_hash, in_memory=False)

    try:
        try:
            client.start()
        except Exception as start_err:
            if "AUTH_KEY_UNREGISTERED" in str(start_err) or "AuthKeyUnregistered" in type(start_err).__name__:
                print("⚠️ Обнаружен устаревший ключ сессии. Очищаю старый файл сессии и запускаю чистый вход...")
                try:
                    client.stop()
                except Exception:
                    pass
                if session_file.exists():
                    session_file.unlink()
                if session_journal.exists():
                    session_journal.unlink()
                client = Client(name=session_name, api_id=api_id, api_hash=api_hash, in_memory=False)
                client.start()
            else:
                raise start_err

        me = client.get_me()
        print("\n==================================================")
        print("✅ АВТОРИЗАЦИЯ УСПЕШНО ЗАВЕРШЕНА!")
        print(f"Пользователь: {me.first_name} (@{me.username or 'без username'}), ID: {me.id}")
        print("Сессия сохранена и готова к использованию мостом.")
        print("==================================================")
        client.stop()
    except Exception as e:
        print(f"\n❌ Ошибка при авторизации: {e}")

if __name__ == '__main__':
    main()
