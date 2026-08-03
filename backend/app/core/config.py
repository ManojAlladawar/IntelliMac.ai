import os
from pathlib import Path
from functools import lru_cache

ROOT_DIR = Path(__file__).resolve().parents[3]
DATA_DIR = Path(os.getenv("INTELLIMAC_DATA_DIR", ROOT_DIR / "data"))
PROJECTS_DIR = DATA_DIR / "projects"


class Settings:
    """Runtime configuration, sourced from environment variables / .env file."""

    def __init__(self) -> None:
        self.openai_api_key: str = os.getenv("OPENAI_API_KEY", "").strip()
        self.groq_api_key: str = os.getenv("GROQ_API_KEY", "").strip()
        self.gemini_api_key: str = os.getenv("GEMINI_API_KEY", "").strip()

        self.llm_provider: str = os.getenv("LLM_PROVIDER", "").strip().lower()
        self.llm_model: str = os.getenv("LLM_MODEL", "").strip()
        self.llm_base_url: str = os.getenv("LLM_BASE_URL", "").strip()
        self.llm_temperature: float = float(os.getenv("LLM_TEMPERATURE", "0.4"))
        self.llm_max_tokens: int = int(os.getenv("LLM_MAX_TOKENS", "4096"))

        # If explicitly disabled, agents never attempt remote calls.
        self.llm_enabled: bool = os.getenv("LLM_ENABLED", "1").lower() not in {"0", "false", "no"}

        self.app_host: str = os.getenv("APP_HOST", "0.0.0.0")
        self.app_port: int = int(os.getenv("APP_PORT", "8000"))

    @property
    def provider(self) -> str | None:
        """Resolve which LLM provider is configured, if any."""
        if not self.llm_enabled:
            return None
        if self.llm_provider:
            return self.llm_provider
        if self.openai_api_key:
            return "openai"
        if self.groq_api_key:
            return "groq"
        if self.gemini_api_key:
            return "gemini"
        return None

    @property
    def available(self) -> bool:
        return self.provider is not None

    def provider_endpoint(self) -> tuple[str, str]:
        """Return (base_url, default_model) for the active provider."""
        p = self.provider or "openai"
        if p == "openai":
            return "https://api.openai.com/v1", "gpt-4o-mini"
        if p == "groq":
            return "https://api.groq.com/openai/v1", "llama-3.3-70b-versatile"
        if p == "gemini":
            return "https://generativelanguage.googleapis.com/v1beta/openai", "gemini-1.5-flash"
        return self.llm_base_url or "https://api.openai.com/v1", "gpt-4o-mini"

    def api_key(self) -> str:
        p = self.provider or "openai"
        if p == "groq":
            return self.groq_api_key
        if p == "gemini":
            return self.gemini_api_key
        return self.openai_api_key


@lru_cache(maxsize=1)
def get_settings() -> Settings:
    return Settings()


settings = get_settings()
