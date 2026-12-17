"""
Internationalization (i18n) package for Telegram Most for Windows (v1.5.0).
Supports Russian (ru), English (en), German (de), Ukrainian (uk), Chinese Simplified (zh), and Spanish (es) across:
- Desktop Settings GUI and Windows System Tray
- Telegram Bot Commands (/setMyCommands), Reply Keyboards, Inline Menus & Dialogs
- Media Library, PotPlayer & System Media Remotes, Auto-Updater & Watcher alerts
"""

import logging
import threading
from typing import Callable, Dict, Optional, Set

from .ru import STRINGS as _RU
from .en import STRINGS as _EN
from .de import STRINGS as _DE
from .uk import STRINGS as _UK
from .zh import STRINGS as _ZH
from .es import STRINGS as _ES

logger = logging.getLogger("TelegramMost.i18n")

DEFAULT_LANGUAGE = "ru"
LANGUAGE_CODES = ("ru", "en", "de", "uk", "zh", "es")

SUPPORTED_LANGUAGES: Dict[str, str] = {
    "ru": "🇷🇺 Русский",
    "en": "🇬🇧 English",
    "de": "🇩🇪 Deutsch",
    "uk": "🇺🇦 Українська",
    "zh": "🇨🇳 中文",
    "es": "🇪🇸 Español",
}

STT_LANGUAGE_MAP: Dict[str, str] = {
    "ru": "ru-RU",
    "en": "en-US",
    "de": "de-DE",
    "uk": "uk-UA",
    "zh": "zh-CN",
    "es": "es-ES",
}

TTS_VOICE_MAP: Dict[str, str] = {
    "ru": "ru-RU-DmitryNeural",
    "en": "en-US-GuyNeural",
    "de": "de-DE-ConradNeural",
    "uk": "uk-UA-OstapNeural",
    "zh": "zh-CN-YunxiNeural",
    "es": "es-ES-AlvaroNeural",
}

LOCALES: Dict[str, Dict[str, str]] = {
    "ru": _RU,
    "en": _EN,
    "de": _DE,
    "uk": _UK,
    "zh": _ZH,
    "es": _ES,
}

_lock = threading.RLock()
_current_language: str = DEFAULT_LANGUAGE
_listeners: Set[Callable[[str], None]] = set()


def normalize_language(lang: Optional[str]) -> str:
    """Normalizes a language code (e.g. 'en-US' -> 'en', 'ua' -> 'uk'); falls back to DEFAULT_LANGUAGE."""
    if not lang:
        return DEFAULT_LANGUAGE
    code = str(lang).strip().lower().replace("_", "-").split("-", 1)[0]
    if code == "ua":
        code = "uk"
    elif code == "cn":
        code = "zh"
    if code in LOCALES:
        return code
    return DEFAULT_LANGUAGE


def get_language() -> str:
    """Returns the currently active UI/Telegram language code."""
    with _lock:
        return _current_language


def set_language(lang: Optional[str]) -> str:
    """Sets active language globally and notifies registered listeners outside the lock."""
    global _current_language
    normalized = normalize_language(lang)
    with _lock:
        changed = normalized != _current_language
        _current_language = normalized
        listeners_snapshot = list(_listeners) if changed else []

    for cb in listeners_snapshot:
        try:
            cb(normalized)
        except Exception as exc:
            logger.debug(f"i18n language listener error: {exc}")
    return normalized


def register_language_listener(callback: Callable[[str], None]) -> None:
    """Registers a callback invoked when the active language changes."""
    if not callable(callback):
        return
    with _lock:
        _listeners.add(callback)


def unregister_language_listener(callback: Callable[[str], None]) -> None:
    """Unregisters a previously registered language-change listener."""
    with _lock:
        _listeners.discard(callback)


def t(key: str, lang: Optional[str] = None, **kwargs) -> str:
    """Translates a dotted key using the active or explicitly requested locale."""
    target_lang = normalize_language(lang) if lang is not None else get_language()
    locale_dict = LOCALES.get(target_lang, _RU)
    template = locale_dict.get(key)
    if template is None:
        template = _RU.get(key, key)
    if kwargs:
        try:
            return template.format(**kwargs)
        except (KeyError, ValueError, IndexError):
            return template
    return template


def all_translations(key: str) -> Set[str]:
    """Returns the set of translations of `key` across all supported languages."""
    return {locale[key] for locale in LOCALES.values() if key in locale}


def get_stt_language(lang: Optional[str] = None) -> str:
    """Returns BCP-47 speech recognition code for the given or active language."""
    code = normalize_language(lang) if lang is not None else get_language()
    return STT_LANGUAGE_MAP.get(code, "ru-RU")


def get_tts_voice(lang: Optional[str] = None) -> str:
    """Returns default Edge TTS voice identifier for the given or active language."""
    code = normalize_language(lang) if lang is not None else get_language()
    return TTS_VOICE_MAP.get(code, "ru-RU-DmitryNeural")
