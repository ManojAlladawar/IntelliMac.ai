from typing import Any, Dict, List, Optional, Type, TypeVar

from pydantic import BaseModel, ValidationError

from backend.app.core.llm import LLMClient, get_llm_client

T = TypeVar("T", bound=BaseModel)


class BaseAgent:
    """
    Shared plumbing for every SDLC agent.

    Each agent tries an LLM call first (when a provider is configured) and
    transparently falls back to a deterministic, template-based generator when
    no API key is present or the upstream call fails. This keeps the platform
    fully functional without any paid service.
    """

    SYSTEM_PROMPT: str = "You are a senior software engineering agent for an enterprise SDLC automation platform."

    def __init__(self) -> None:
        self.llm: LLMClient = get_llm_client()

    @property
    def llm_available(self) -> bool:
        return self.llm.available

    def _llm_json(self, user: str, max_tokens: int = 0, system: Optional[str] = None) -> Optional[dict]:
        if not self.llm.available:
            return None
        return self.llm.chat_json(system or self.SYSTEM_PROMPT, user, max_tokens=max_tokens)

    def _safe_parse(
        self, data: Any, model: Type[T], *, defaults: Optional[Dict[str, Any]] = None
    ) -> Optional[T]:
        """Coerce arbitrary LLM output into a validated pydantic model."""
        if not isinstance(data, dict):
            return None
        merged = {**(defaults or {}), **data}
        try:
            return model.model_validate(merged)
        except ValidationError:
            return None

    def _parse_list(
        self, data: Any, key: str, model: Type[T], alt_keys: Optional[tuple] = None
    ) -> Optional[List[T]]:
        """Parse a list of models from an LLM dict payload (e.g. data['clarifications']).

        ``alt_keys`` are fallback spellings (e.g. "clarificationQuestions") some
        models emit even when instructed otherwise.
        """
        if not isinstance(data, dict):
            return None
        items = data.get(key)
        if items is None and alt_keys:
            for k in alt_keys:
                if k in data:
                    items = data[k]
                    break
        if not isinstance(items, list):
            return None
        parsed: List[T] = []
        for item in items:
            if isinstance(item, dict):
                obj = self._safe_parse(item, model)
                if obj is not None:
                    parsed.append(obj)
        return parsed or None
