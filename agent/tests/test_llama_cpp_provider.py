"""llama.cpp is a first-class local OpenAI-compatible provider."""

from __future__ import annotations

from unittest.mock import patch

from src.providers.registry import (
    get_provider_capabilities,
    local_placeholder_api_key,
    provider_catalog,
    provider_requires_key,
)
from src.providers.selection import validate_model_selection
from src.providers.settings import get_llm_credentials
from src.setup_status import _model
from src.trading.connections import US_COMPATIBLE_CONNECTORS, readonly_profile_catalog


def test_llama_cpp_is_catalogued_as_local_openai_compatible() -> None:
    row = next(item for item in provider_catalog() if item["name"] == "llama-cpp")
    assert row["label"] == "llama.cpp (Local)"
    assert row["api_key_required"] is False
    assert row["api_key_env"] is None
    assert row["base_url_env"] == "LLAMA_CPP_BASE_URL"
    assert row["default_base_url"] == "http://127.0.0.1:8081/v1"
    assert row["default_model"] == "LFM3-1.7B"
    assert provider_requires_key("llama-cpp") is False
    assert local_placeholder_api_key("llama.cpp") == "llama-cpp"
    nvidia = next(item for item in provider_catalog() if item["name"] == "nvidia")
    openrouter = next(item for item in provider_catalog() if item["name"] == "openrouter")
    assert nvidia["label"] == "NVIDIA Build (NIM)"
    assert openrouter["label"] == "OpenRouter"


def test_llama_cpp_credentials_need_no_api_key_and_normalize_v1() -> None:
    with patch.dict("os.environ", {}, clear=True):
        creds = get_llm_credentials("llama-cpp", "LFM3-1.7B")
    assert creds["api_key"] == "llama-cpp"
    assert creds["base_url"] == "http://127.0.0.1:8081/v1"

    with patch.dict("os.environ", {"LLAMA_CPP_BASE_URL": "http://127.0.0.1:8081"}, clear=True):
        creds = get_llm_credentials("llama-cpp", "custom-gguf")
    assert creds["base_url"] == "http://127.0.0.1:8081/v1"
    caps = get_provider_capabilities("llamacpp")
    assert caps.name == "llama-cpp"


def test_llama_cpp_loopback_url_passes_readiness_and_selection(monkeypatch) -> None:
    settings = {
        "LANGCHAIN_PROVIDER": "llama-cpp",
        "LANGCHAIN_MODEL_NAME": "LFM3-1.7B",
        "LLAMA_CPP_BASE_URL": "http://127.0.0.1:8081/v1",
    }
    for key, value in settings.items():
        monkeypatch.setenv(key, value)
    monkeypatch.delenv("OPENAI_API_KEY", raising=False)
    from src.config.accessor import reset_env_config
    from src.providers import settings as provider_settings

    monkeypatch.setattr(provider_settings, "_ensure_dotenv", lambda: None)
    reset_env_config()

    state, reason = _model()
    assert (state, reason) == ("configured", "local_configuration")
    selection, config = validate_model_selection(
        {"provider": "llama-cpp", "model": "LFM3-1.7B"},
        settings=settings,
    )
    assert selection.provider == "llama-cpp"
    assert config.base_url == "http://127.0.0.1:8081/v1"
    assert config.api_key == "llama-cpp"


def test_us_compatible_connector_metadata_marks_us_brokers() -> None:
    assert US_COMPATIBLE_CONNECTORS == frozenset({"alpaca", "ibkr", "robinhood"})
    rows = [row for row in readonly_profile_catalog() if not row.get("invalid_plugin")]
    by_connector = {}
    for row in rows:
        by_connector.setdefault(row["connector"], set()).add(row["us_compatible"])
    for connector in ("alpaca", "ibkr", "robinhood"):
        assert by_connector[connector] == {True}
    assert by_connector["binance"] == {False}
    assert all(isinstance(row["us_compatible"], bool) for row in rows)
