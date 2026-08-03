import json
import re
from functools import lru_cache
from typing import Any, Optional

import httpx

from backend.app.core.config import settings


class LLMClient:
    """
    Minimal OpenAI-compatible chat completions client.

    Supports OpenAI, Groq and Google Gemini (OpenAI-compatible endpoint) using a
    single code path. Returns ``None`` when no provider is configured or the
    upstream call fails, so agents can transparently fall back to their
    deterministic generators.
    """

    TIMEOUT = httpx.Timeout(60.0, connect=15.0)

    def __init__(self) -> None:
        self._settings = settings
        self._base_url: Optional[str] = None
        self._model: Optional[str] = None
        self._api_key: Optional[str] = None
        if self._settings.available:
            base, default_model = self._settings.provider_endpoint()
            self._base_url = self._settings.llm_base_url or base
            self._model = self._settings.llm_model or default_model
            self._api_key = self._settings.api_key()

    @property
    def available(self) -> bool:
        return bool(self._base_url and self._api_key)

    def _payload(self, messages: list[dict], json_mode: bool, max_tokens: int) -> dict:
        payload: dict[str, Any] = {
            "model": self._model,
            "messages": messages,
            "temperature": self._settings.llm_temperature,
            "max_tokens": max_tokens,
        }
        if json_mode:
            payload["response_format"] = {"type": "json_object"}
        return payload

    def _chat(self, messages: list[dict], json_mode: bool = False, max_tokens: int = 0) -> Optional[str]:
        if not self.available:
            return None
        if max_tokens <= 0:
            max_tokens = self._settings.llm_max_tokens

        url = f"{self._base_url.rstrip('/')}/chat/completions"
        headers = {"Authorization": f"Bearer {self._api_key}", "Content-Type": "application/json"}
        payload = self._payload(messages, json_mode, max_tokens)

        try:
            with httpx.Client(timeout=self.TIMEOUT) as client:
                resp = client.post(url, headers=headers, json=payload)
                resp.raise_for_status()
                data = resp.json()
            return data["choices"][0]["message"]["content"]
        except Exception:
            return None

    def chat(self, system: str, user: str, max_tokens: int = 0) -> Optional[str]:
        return self._chat(
            [{"role": "system", "content": system}, {"role": "user", "content": user}],
            json_mode=False,
            max_tokens=max_tokens,
        )

    def chat_json(self, system: str, user: str, max_tokens: int = 0) -> Optional[dict]:
        """Ask the model for a JSON object; returns None on any failure."""
        raw = self._chat(
            [{"role": "system", "content": system}, {"role": "user", "content": user}],
            json_mode=True,
            max_tokens=max_tokens,
        )
        if not raw:
            return None
        # Defensively strip markdown fences that some models add anyway.
        text = raw.strip()
        text = re.sub(r"^```(?:json)?\s*", "", text).rstrip("`").strip()
        try:
            parsed = json.loads(text)
            return parsed if isinstance(parsed, dict) else None
        except json.JSONDecodeError:
            return None


@lru_cache(maxsize=1)
def get_llm_client() -> LLMClient:
    return LLMClient()


llm_client = get_llm_client()
