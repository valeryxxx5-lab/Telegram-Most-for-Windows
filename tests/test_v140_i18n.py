"""
Comprehensive Zero-Mock / Integration Regression Suite for Telegram Most for Windows v1.4.0.
Covers full 4-language (ru, en, de, uk) i18n architecture:
- Locale completeness, key parity, placeholder parity
- Thread-safe i18n API, listeners, STT mapping
- ConfigManager persistence across reloads
- TrayController language menu & refresh
- TelegramBridgeCore commands (/lang, /start, /status), callbacks (lang:*, pot:*, med:*),
  fail-closed auth on language callbacks, and cross-language Reply Keyboard routing
"""

import json
import queue
import re
import tempfile
import threading
import unittest
from pathlib import Path
from unittest.mock import AsyncMock, MagicMock

from src.services.updater import __version__ as APP_VERSION

from src.i18n import (
    DEFAULT_LANGUAGE,
    LANGUAGE_CODES,
    LOCALES,
    SUPPORTED_LANGUAGES,
    all_translations,
    get_language,
    get_stt_language,
    get_tts_voice,
    normalize_language,
    register_language_listener,
    set_language,
    t,
    unregister_language_listener,
)
from src.config_manager import ConfigManager
from src.bridge_core import TelegramBridgeCore
from src.services.stt_provider import GoogleSTTProvider
from src.services.potplayer_controller import PotPlayerController
from src.services.system_media_controller import SystemMediaController
from src.services.media_library import MediaLibraryService
from src.services.updater import AutoUpdateService, UpdateInfo
from src.ui.tray_controller import TrayController


_FMT_PLACEHOLDER_RE = re.compile(r"\{([a-zA-Z0-9_]+)\}")


class TestI18nLocalesAndAPI(unittest.TestCase):
    def setUp(self):
        set_language(DEFAULT_LANGUAGE)

    def tearDown(self):
        set_language(DEFAULT_LANGUAGE)

    def test_all_four_locales_have_exact_key_and_placeholder_parity(self):
        self.assertEqual(set(LANGUAGE_CODES), {"ru", "en", "de", "uk", "zh", "es"})
        self.assertEqual(set(SUPPORTED_LANGUAGES.keys()), {"ru", "en", "de", "uk", "zh", "es"})
        self.assertEqual(set(LOCALES.keys()), {"ru", "en", "de", "uk", "zh", "es"})

        base_locale = LOCALES["ru"]
        base_keys = set(base_locale.keys())
        self.assertGreaterEqual(len(base_keys), 400)

        for code in ("en", "de", "uk", "zh", "es"):
            target = LOCALES[code]
            self.assertEqual(set(target.keys()), base_keys, f"Key mismatch in locale '{code}'")
            for k in base_keys:
                self.assertIsInstance(target[k], str)
                self.assertTrue(len(target[k].strip()) > 0, f"Empty value for key '{k}' in '{code}'")
                base_vars = set(_FMT_PLACEHOLDER_RE.findall(base_locale[k]))
                lang_vars = set(_FMT_PLACEHOLDER_RE.findall(target[k]))
                self.assertEqual(
                    lang_vars,
                    base_vars,
                    f"Placeholder mismatch for '{k}' in '{code}': {lang_vars} != {base_vars}",
                )

    def test_normalize_and_switch_language_and_listeners(self):
        self.assertEqual(normalize_language("RU"), "ru")
        self.assertEqual(normalize_language("en_US"), "en")
        self.assertEqual(normalize_language("de-DE"), "de")
        self.assertEqual(normalize_language("ua"), "uk")
        self.assertEqual(normalize_language("uk_UA"), "uk")
        self.assertEqual(normalize_language("zh"), "zh")
        self.assertEqual(normalize_language("zh_CN"), "zh")
        self.assertEqual(normalize_language("cn"), "zh")
        self.assertEqual(normalize_language("es"), "es")
        self.assertEqual(normalize_language("es-ES"), "es")
        self.assertEqual(normalize_language("fr"), "ru")
        self.assertEqual(normalize_language(None), "ru")

        events = []

        def listener(lang: str):
            events.append(lang)

        register_language_listener(listener)
        try:
            self.assertEqual(set_language("de"), "de")
            self.assertEqual(get_language(), "de")
            self.assertEqual(events, ["de"])

            # Same language does not spam listener
            self.assertEqual(set_language("de"), "de")
            self.assertEqual(events, ["de"])

            self.assertEqual(set_language("uk"), "uk")
            self.assertEqual(events, ["de", "uk"])
        finally:
            unregister_language_listener(listener)

        set_language("en")
        self.assertEqual(events, ["de", "uk"])

    def test_t_formatting_fallback_and_all_translations(self):
        set_language("en")
        self.assertEqual(t("nonexistent.key"), "nonexistent.key")
        self.assertEqual(t("tray.all_active"), "All bridges active")
        self.assertEqual(t("gui.window_title", version="1.4.0"), "Telegram Most v1.4.0 — Settings")

        kb_lang_all = all_translations("tg.kb_lang")
        self.assertEqual(kb_lang_all, {"🌐 Язык", "🌐 Language", "🌐 Sprache", "🌐 Мова", "🌐 语言", "🌐 Idioma"})

    def test_stt_and_tts_language_mappings(self):
        set_language("ru")
        self.assertEqual(get_stt_language(), "ru-RU")
        self.assertIsNone(GoogleSTTProvider().language)
        self.assertEqual(get_tts_voice(), "ru-RU-DmitryNeural")

        set_language("en")
        self.assertEqual(get_stt_language(), "en-US")
        self.assertEqual(get_tts_voice(), "en-US-GuyNeural")

        set_language("de")
        self.assertEqual(get_stt_language(), "de-DE")
        self.assertEqual(get_tts_voice(), "de-DE-ConradNeural")

        set_language("uk")
        self.assertEqual(get_stt_language(), "uk-UA")
        self.assertEqual(get_tts_voice(), "uk-UA-OstapNeural")

        set_language("zh")
        self.assertEqual(get_stt_language(), "zh-CN")
        self.assertEqual(get_tts_voice(), "zh-CN-YunxiNeural")

        set_language("es")
        self.assertEqual(get_stt_language(), "es-ES")
        self.assertEqual(get_tts_voice(), "es-ES-AlvaroNeural")


class TestConfigManagerAndServicesI18n(unittest.TestCase):
    def setUp(self):
        set_language(DEFAULT_LANGUAGE)
        self.temp_dir = tempfile.TemporaryDirectory()
        self.base_path = Path(self.temp_dir.name)

    def tearDown(self):
        set_language(DEFAULT_LANGUAGE)
        self.temp_dir.cleanup()

    def test_config_manager_persists_ui_language(self):
        cm = ConfigManager(custom_base_dir=str(self.base_path))
        self.assertEqual(cm.get_language(), "ru")

        saved_lang = cm.set_language("uk", auto_save=True)
        self.assertEqual(saved_lang, "uk")
        self.assertEqual(get_language(), "uk")

        settings_json = json.loads((self.base_path / "config" / "settings.json").read_text(encoding="utf-8"))
        self.assertEqual(settings_json.get("ui_language"), "uk")

        # Reload fresh ConfigManager from disk and verify i18n language synchronizes automatically
        set_language("ru")
        cm2 = ConfigManager(custom_base_dir=str(self.base_path))
        self.assertEqual(cm2.get_language(), "uk")
        self.assertEqual(get_language(), "uk")

    def test_services_translate_dynamically(self):
        pot = PotPlayerController()
        sys_med = SystemMediaController()
        ml = MediaLibraryService(directories=[], enabled=False)
        upd = AutoUpdateService(current_version="1.4.0")
        info = UpdateInfo(
            version="1.5.0",
            tag_name="v1.5.0",
            release_notes="- Multilanguage support",
            html_url="https://example.com/v1.5.0",
            zip_asset_name="rel.zip",
            zip_download_url="https://example.com/a.zip",
        )

        set_language("en")
        self.assertIn("Media Library Disabled", ml.build_directory_view()[0])
        self.assertEqual(sys_med.execute_action("unsupported")["message"], "Unknown command: unsupported")
        self.assertIn("Update Available", upd.format_telegram_notification(info)[0])

        set_language("de")
        self.assertIn("Mediathek deaktiviert", ml.build_directory_view()[0])
        self.assertEqual(pot.execute_action("bad_cmd")["message"], "Unbekannter Befehl: bad_cmd")
        self.assertIn("verfügbar", upd.format_telegram_notification(info)[0])

        set_language("uk")
        self.assertIn("Медіатеку вимкнено", ml.build_directory_view()[0])
        self.assertIn("Доступне оновлення", upd.format_telegram_notification(info)[0])

    def test_tray_controller_language_selection(self):
        selected = []
        done = threading.Event()
        tray = TrayController(
            on_open_settings=lambda: None,
            on_exit_app=lambda: None,
            on_change_language=lambda code: (selected.append(code), done.set()),
        )
        tray._action_change_language("de")
        self.assertTrue(done.wait(timeout=2.0))
        self.assertEqual(selected, ["de"])
        tray.refresh_menu()
        self.assertEqual(tray._cmd_queue.get(timeout=1.0), ("refresh", None))


class TestBridgeCoreI18nAsync(unittest.IsolatedAsyncioTestCase):
    async def asyncSetUp(self):
        set_language(DEFAULT_LANGUAGE)
        self.temp_dir = tempfile.TemporaryDirectory()
        self.base_path = Path(self.temp_dir.name)
        self.cfg = ConfigManager(custom_base_dir=str(self.base_path))
        self.cfg.set("allowed_user_id", 111111111, auto_save=True)
        bridge_cfg = {
            "id": "jarvis",
            "name": "Jarvis",
            "bot_token": "123456789:TESTTOKEN_ABC",
            "outbox_dir": str(self.base_path / "outbox"),
        }
        self.gui_queue = queue.Queue()
        self.bridge = TelegramBridgeCore(
            config_manager=self.cfg,
            bridge_config=bridge_cfg,
            gui_queue=self.gui_queue,
        )
        self.bridge.send_telegram_message = AsyncMock(return_value=101)
        self.bridge.edit_telegram_message = AsyncMock(return_value=True)
        self.bridge.edit_message_reply_markup = AsyncMock(return_value=True)
        self.bridge.answer_callback_query = AsyncMock(return_value=True)
        self.bridge.send_chat_action = AsyncMock(return_value=True)
        self.bridge.forward_to_agent = AsyncMock(return_value=True)

        fake_client = MagicMock()
        fake_client.is_closed = False
        fake_resp = MagicMock(status_code=200)
        fake_client.post = AsyncMock(return_value=fake_resp)
        self.bridge._http_client = fake_client

    async def asyncTearDown(self):
        set_language(DEFAULT_LANGUAGE)
        self.temp_dir.cleanup()

    def _msg_update(self, text: str, user_id: int = 111111111, chat_id: int = 111111111):
        return {
            "update_id": 1,
            "message": {
                "message_id": 50,
                "from": {"id": user_id},
                "chat": {"id": chat_id, "type": "private"},
                "text": text,
            },
        }

    def _cb_update(self, data: str, user_id: int = 111111111, chat_id: int = 111111111):
        return {
            "update_id": 2,
            "callback_query": {
                "id": "cb_1",
                "from": {"id": user_id},
                "message": {"message_id": 55, "chat": {"id": chat_id}},
                "data": data,
            },
        }

    async def test_lang_command_and_callback_switch_to_en_de_uk_ru(self):
        # 1. /lang opens 4-language inline menu
        await self.bridge.process_update(self._msg_update("/lang"))
        self.bridge.send_telegram_message.assert_awaited_once()
        text_sent = self.bridge.send_telegram_message.call_args.args[1]
        markup = self.bridge.send_telegram_message.call_args.kwargs["reply_markup"]
        self.assertIn("Выбор языка", text_sent)
        flat_cb = [btn["callback_data"] for row in markup["inline_keyboard"] for btn in row]
        self.assertEqual(flat_cb, ["lang:ru", "lang:en", "lang:de", "lang:uk", "lang:zh", "lang:es", "hm_close"])

        # 2. Unauthorized callback must be blocked at both process_update (Silent Drop) and handle_callback_query (Fail-Closed)
        unauth_update = self._cb_update("lang:en", user_id=999999999, chat_id=999999999)
        await self.bridge.process_update(unauth_update)
        self.assertEqual(get_language(), "ru")
        self.bridge.answer_callback_query.assert_not_awaited()

        await self.bridge.handle_callback_query(unauth_update["callback_query"])
        self.assertEqual(get_language(), "ru")
        self.bridge.answer_callback_query.assert_awaited_with("cb_1", "Действие запрещено: неавторизованный чат")

        # 3. Authorized switch to English
        self.bridge.send_telegram_message.reset_mock()
        self.bridge.answer_callback_query.reset_mock()
        self.bridge._http_client.post.reset_mock()

        await self.bridge.process_update(self._cb_update("lang:en"))
        self.assertEqual(get_language(), "en")
        self.assertEqual(self.cfg.get_language(), "en")

        # setMyCommands & setChatMenuButton posted with English descriptions + /lang
        self.assertEqual(self.bridge._http_client.post.await_count, 2)
        cmd_call = next(
            c for c in self.bridge._http_client.post.call_args_list
            if "setMyCommands" in c.args[0]
        )
        cmd_payload = cmd_call.kwargs["json"]["commands"]
        cmd_names = [c["command"] for c in cmd_payload]
        self.assertIn("lang", cmd_names)
        status_cmd = next(c for c in cmd_payload if c["command"] == "status")
        self.assertIn("Diagnostics", status_cmd["description"])

        # Reply Keyboard refreshed in English
        confirm_kwargs = self.bridge.send_telegram_message.call_args.kwargs
        kb_rows = confirm_kwargs["reply_markup"]["keyboard"]
        self.assertEqual(kb_rows[0][1]["text"], "📊 Status")
        self.assertEqual(kb_rows[1][0]["text"], "🎬 PotPlayer Remote")
        self.assertEqual(kb_rows[1][1]["text"], "📁 Media Library")
        self.assertEqual(kb_rows[2][0]["text"], "🌐 Language")

        # 4. Cross-language Reply Keyboard buttons must route cleanly in active & even mismatched texts
        for btn_text in ("🌐 Language", "🌐 Sprache", "🌐 Мова", "🌐 Язык", "🌐 语言", "🌐 Idioma"):
            self.bridge.send_telegram_message.reset_mock()
            await self.bridge.process_update(self._msg_update(btn_text))
            self.bridge.forward_to_agent.assert_not_awaited()
            self.bridge.send_telegram_message.assert_awaited_once()

        # 5. Switch to German via callback, check /status and /start
        await self.bridge.process_update(self._cb_update("lang:de"))
        self.assertEqual(get_language(), "de")
        self.bridge.send_telegram_message.reset_mock()
        await self.bridge.process_update(self._msg_update("/status"))
        de_status = self.bridge.send_telegram_message.call_args.args[1]
        self.assertIn(f"Telegram Most Diagnose v{APP_VERSION}", de_status)

        # 6. Switch to Ukrainian via callback, check /start & dialog reply button routing
        await self.bridge.process_update(self._cb_update("lang:uk"))
        self.assertEqual(get_language(), "uk")
        self.bridge.send_telegram_message.reset_mock()
        await self.bridge.process_update(self._msg_update("/start"))
        uk_welcome = self.bridge.send_telegram_message.call_args.args[1]
        self.assertIn("Користувач:", uk_welcome)

        self.bridge.send_telegram_message.reset_mock()
        await self.bridge.process_update(self._msg_update("💬 Діалог: Test ▾"))
        self.bridge.forward_to_agent.assert_not_awaited()
        chat_header = self.bridge.send_telegram_message.call_args.args[1]
        self.assertIn("оберіть активний чат:", chat_header.lower())
        self.assertIn("Antigravity", chat_header)

        # 7. Switch to Simplified Chinese via callback, check /status & /start
        await self.bridge.process_update(self._cb_update("lang:zh"))
        self.assertEqual(get_language(), "zh")
        self.bridge.send_telegram_message.reset_mock()
        await self.bridge.process_update(self._msg_update("/status"))
        zh_status = self.bridge.send_telegram_message.call_args.args[1]
        self.assertIn(f"Telegram Most 诊断信息 v{APP_VERSION}", zh_status)

        self.bridge.send_telegram_message.reset_mock()
        await self.bridge.process_update(self._msg_update("/start"))
        zh_welcome = self.bridge.send_telegram_message.call_args.args[1]
        self.assertIn("已授权", zh_welcome)

        # 8. Switch to Spanish via callback, check /status & /start
        await self.bridge.process_update(self._cb_update("lang:es"))
        self.assertEqual(get_language(), "es")
        self.bridge.send_telegram_message.reset_mock()
        await self.bridge.process_update(self._msg_update("/status"))
        es_status = self.bridge.send_telegram_message.call_args.args[1]
        self.assertIn(f"Diagnóstico de Telegram Most v{APP_VERSION}", es_status)

        self.bridge.send_telegram_message.reset_mock()
        await self.bridge.process_update(self._msg_update("/start"))
        es_welcome = self.bridge.send_telegram_message.call_args.args[1]
        self.assertIn("autorizado", es_welcome)


if __name__ == "__main__":
    unittest.main()
