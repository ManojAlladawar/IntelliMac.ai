from unittest.mock import patch, MagicMock

from backend.app.core import config
from backend.app.core import llm as llm_module


def test_groq_client_builds_correct_request(monkeypatch):
    cfg = config.settings
    monkeypatch.setattr(cfg, "llm_enabled", True)
    monkeypatch.setattr(cfg, "llm_provider", "groq")
    monkeypatch.setattr(cfg, "groq_api_key", "gsk_test123")
    monkeypatch.setattr(cfg, "openai_api_key", "")
    monkeypatch.setattr(cfg, "gemini_api_key", "")
    monkeypatch.setattr(cfg, "llm_model", "")
    monkeypatch.setattr(cfg, "llm_base_url", "")
    monkeypatch.setattr(cfg, "llm_max_tokens", 4096)
    monkeypatch.setattr(cfg, "llm_temperature", 0.4)

    llm_module.get_llm_client.cache_clear()
    client = llm_module.get_llm_client()
    assert client.available
    assert client._base_url == "https://api.groq.com/openai/v1"
    assert client._model == "llama-3.3-70b-versatile"

    mock_resp = MagicMock()
    mock_resp.raise_for_status = MagicMock()
    mock_resp.json = lambda: {"choices": [{"message": {"content": "{\"ok\": true}"}}]}

    with patch("httpx.Client") as client_cls:
        inst = client_cls.return_value.__enter__.return_value
        inst.post.return_value = mock_resp
        out = client.chat_json("system prompt", "hello")

    assert out == {"ok": True}
    args, kwargs = inst.post.call_args
    assert args[0] == "https://api.groq.com/openai/v1/chat/completions"
    assert kwargs["headers"]["Authorization"] == "Bearer gsk_test123"
    assert kwargs["json"]["model"] == "llama-3.3-70b-versatile"
    assert kwargs["json"]["response_format"] == {"type": "json_object"}


def test_llm_client_unavailable_without_key(monkeypatch):
    cfg = config.settings
    monkeypatch.setattr(cfg, "llm_enabled", False)
    llm_module.get_llm_client.cache_clear()
    client = llm_module.get_llm_client()
    assert not client.available
    assert client.chat_json("s", "u") is None
    assert client.chat("s", "u") is None
