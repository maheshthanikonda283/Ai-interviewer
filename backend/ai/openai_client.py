"""OpenAI API client wrapper with explicit separation between real OpenAI mode and dev mock mode."""

import json
import logging
from typing import Any, Dict, List, Optional
from openai import OpenAI

from core.config import get_settings

logger = logging.getLogger(__name__)
settings = get_settings()


class AIClient:
    def __init__(self):
        self._client: Optional[OpenAI] = None
        if settings.effective_ai_mode == "openai":
            self._client = OpenAI(api_key=settings.OPENAI_API_KEY)

    @property
    def mode(self) -> str:
        return "openai" if self._client is not None else "mock"

    def chat_json(self, system_prompt: str, user_prompt: str, temperature: float = 0.4) -> Dict[str, Any]:
        """Call OpenAI Chat Completions with JSON object response format."""
        if not self._client:
            raise RuntimeError("OpenAI client is not configured (running in mock mode).")

        response = self._client.chat.completions.create(
            model=settings.OPENAI_MODEL,
            messages=[
                {"role": "system", "content": system_prompt},
                {"role": "user", "content": user_prompt},
            ],
            response_format={"type": "json_object"},
            temperature=temperature,
        )
        content = response.choices[0].message.content or "{}"
        return json.loads(content)

    def chat_text(self, system_prompt: str, user_prompt: str, temperature: float = 0.5) -> str:
        if not self._client:
            raise RuntimeError("OpenAI client is not configured (running in mock mode).")

        response = self._client.chat.completions.create(
            model=settings.OPENAI_MODEL,
            messages=[
                {"role": "system", "content": system_prompt},
                {"role": "user", "content": user_prompt},
            ],
            temperature=temperature,
        )
        return response.choices[0].message.content or ""

    def embed_texts(self, texts: List[str]) -> List[List[float]]:
        if not self._client:
            # Deterministic lightweight hash embedding for mock/dev mode
            vectors = []
            for text in texts:
                vec = [0.0] * 64
                for idx, ch in enumerate(text.lower()):
                    vec[(ord(ch) + idx) % 64] += 1.0
                norm = sum(v * v for v in vec) ** 0.5 or 1.0
                vectors.append([v / norm for v in vec])
            return vectors

        resp = self._client.embeddings.create(
            model=settings.OPENAI_EMBEDDING_MODEL,
            input=texts,
        )
        return [item.embedding for item in resp.data]

    def transcribe_audio(self, audio_bytes: bytes, filename: str = "audio.webm", language: Optional[str] = None) -> str:
        if not self._client:
            raise RuntimeError("Whisper transcription requires OpenAI API credentials.")

        lang_map = {
            "English": "en",
            "Hindi": "hi",
            "Telugu": "te",
            "Spanish": "es",
            "French": "fr",
            "German": "de",
        }
        kwargs: Dict[str, Any] = {
            "model": settings.OPENAI_STT_MODEL,
            "file": (filename, audio_bytes),
        }
        if language and language in lang_map:
            kwargs["language"] = lang_map[language]

        transcript = self._client.audio.transcriptions.create(**kwargs)
        return transcript.text

    def text_to_speech(self, text: str, voice: str = "alloy") -> bytes:
        if not self._client:
            raise RuntimeError("OpenAI TTS requires OpenAI API credentials.")

        response = self._client.audio.speech.create(
            model=settings.OPENAI_TTS_MODEL,
            voice=voice,
            input=text,
        )
        return response.content


ai_client = AIClient()
