from __future__ import annotations

from typing import Protocol

import httpx

from app.core.config import Settings
from app.core.exceptions import ServiceUnavailableError


class AIProvider(Protocol):
    """Common interface for LLM providers (Gemini, Ollama)."""

    async def generate(self, prompt: str) -> str:
        """Generate text from a prompt."""
        ...


class GeminiProvider:
    """Google Gemini REST API provider."""

    def __init__(self, api_key: str, model: str = "gemini-2.5-flash") -> None:
        self._api_key = api_key
        self._model = model

    async def generate(self, prompt: str) -> str:
        url = (
            f"https://generativelanguage.googleapis.com/v1beta/models/"
            f"{self._model}:generateContent?key={self._api_key}"
        )
        payload = {"contents": [{"parts": [{"text": prompt}]}]}
        try:
            async with httpx.AsyncClient(timeout=30.0) as client:
                resp = await client.post(url, json=payload)
                resp.raise_for_status()
                data = resp.json()
            return str(data["candidates"][0]["content"]["parts"][0]["text"])
        except Exception as exc:
            raise ServiceUnavailableError(
                f"Gemini provider failed: {exc}",
                code="AI_PROVIDER_UNAVAILABLE",
            ) from exc


class OllamaProvider:
    """Local Ollama HTTP API provider."""

    def __init__(self, base_url: str, model: str = "llama3.2") -> None:
        self._base_url = base_url.rstrip("/")
        self._model = model

    async def generate(self, prompt: str) -> str:
        url = f"{self._base_url}/api/generate"
        payload = {"model": self._model, "prompt": prompt, "stream": False}
        try:
            async with httpx.AsyncClient(timeout=60.0) as client:
                resp = await client.post(url, json=payload)
                resp.raise_for_status()
                data = resp.json()
            return str(data["response"])
        except Exception as exc:
            raise ServiceUnavailableError(
                f"Ollama provider failed: {exc}",
                code="AI_PROVIDER_UNAVAILABLE",
            ) from exc


def build_ai_provider(settings: Settings) -> AIProvider:
    """Instantiate the configured AIProvider or raise 503 if unavailable."""
    provider = settings.ai_provider.lower()
    if provider == "gemini" and settings.gemini_api_key:
        return GeminiProvider(settings.gemini_api_key, settings.ai_model)
    if provider == "ollama":
        return OllamaProvider(settings.ollama_base_url, settings.ai_model)
    raise ServiceUnavailableError(
        "No AI provider is configured. Set AI_PROVIDER=gemini or ollama.",
        code="AI_PROVIDER_UNAVAILABLE",
    )
