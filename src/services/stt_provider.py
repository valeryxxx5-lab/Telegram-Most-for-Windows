"""
Speech-to-Text (STT) Provider abstraction for Telegram Most v1.2.0.
Supports Google STT fallback, extensible to local Whisper / Faster-Whisper.
"""

import os
import logging
from abc import ABC, abstractmethod
from typing import Optional, Union
from pathlib import Path

from src.i18n import get_stt_language

logger = logging.getLogger("TelegramMost.STT")


class BaseSTTProvider(ABC):
    """Abstract interface for speech transcription providers."""

    @abstractmethod
    def transcribe(self, wav_path: Union[str, Path], language: str = "ru-RU") -> Optional[str]:
        """Transcribes a mono 16kHz WAV audio file to text."""
        pass


class GoogleSTTProvider(BaseSTTProvider):
    """Default cloud-based STT provider using SpeechRecognition / Google STT API."""

    def __init__(self, api_key: Optional[str] = None, language: Optional[str] = None):
        self.api_key = api_key
        self.language = language

    def transcribe(self, wav_path: Union[str, Path], language: Optional[str] = None) -> Optional[str]:
        target_lang = language or self.language or get_stt_language()
        path_str = str(wav_path)
        if not os.path.exists(path_str):
            logger.warning(f"Audio file does not exist: {path_str}")
            return None

        try:
            import speech_recognition as sr
            recognizer = sr.Recognizer()
            with sr.AudioFile(path_str) as source:
                audio_data = recognizer.record(source)
            text = recognizer.recognize_google(audio_data, key=self.api_key, language=target_lang)
            return text
        except ImportError:
            logger.warning("speech_recognition library not installed.")
            return "[Голосовое сообщение получено, модуль распознавания не установлен]"
        except Exception as e:
            logger.info(f"Google STT recognition error or empty audio: {e}")
            return None


class MockSTTProvider(BaseSTTProvider):
    """Mock STT provider for offline unit and integration tests."""

    def __init__(
        self,
        mock_transcript: str = "Тестовая расшифровка голосового сообщения",
        canned_text: Optional[str] = None,
    ):
        self.mock_transcript = canned_text if canned_text is not None else mock_transcript

    def transcribe(self, wav_path: Union[str, Path], language: str = "ru-RU") -> Optional[str]:
        return self.mock_transcript


def get_stt_provider(provider_type: str = "auto") -> BaseSTTProvider:
    """Factory method to instantiate the requested STT provider."""
    ptype = (provider_type or "auto").lower()
    if ptype == "mock":
        return MockSTTProvider()
    return GoogleSTTProvider()
