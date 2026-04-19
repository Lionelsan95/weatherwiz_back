from unittest.mock import patch, MagicMock
from langchain_core.messages import AIMessage

from app.agent import extract_response, _STRUCTURED_OUTPUT_PROVIDERS
from app.schemas import WeatherResponse


# ── _build_model ──────────────────────────────────────────────────────────────

def test_build_model_anthropic_no_extra_kwargs():
    with patch("app.agent.init_chat_model") as mock_init:
        with patch("app.agent.settings") as mock_settings:
            mock_settings.model_provider = "anthropic"
            mock_settings.model_name = "claude-sonnet-4-6"
            mock_settings.ollama_base_url = "http://localhost:11434"

            from app.agent import _build_model
            _build_model()

            mock_init.assert_called_once_with(
                "claude-sonnet-4-6",
                model_provider="anthropic",
                temperature=0,
            )


def test_build_model_ollama_passes_base_url():
    with patch("app.agent.init_chat_model") as mock_init:
        with patch("app.agent.settings") as mock_settings:
            mock_settings.model_provider = "ollama"
            mock_settings.model_name = "llama3.2"
            mock_settings.ollama_base_url = "http://localhost:11434"

            from app.agent import _build_model
            _build_model()

            mock_init.assert_called_once_with(
                "llama3.2",
                model_provider="ollama",
                temperature=0,
                base_url="http://localhost:11434",
            )


def test_build_model_openai_no_extra_kwargs():
    with patch("app.agent.init_chat_model") as mock_init:
        with patch("app.agent.settings") as mock_settings:
            mock_settings.model_provider = "openai"
            mock_settings.model_name = "gpt-4o"
            mock_settings.ollama_base_url = "http://localhost:11434"

            from app.agent import _build_model
            _build_model()

            mock_init.assert_called_once_with(
                "gpt-4o",
                model_provider="openai",
                temperature=0,
            )


# ── ToolStrategy activation ───────────────────────────────────────────────────

def test_structured_output_providers_set():
    assert "anthropic" in _STRUCTURED_OUTPUT_PROVIDERS
    assert "openai" in _STRUCTURED_OUTPUT_PROVIDERS
    assert "ollama" not in _STRUCTURED_OUTPUT_PROVIDERS


# ── extract_response ──────────────────────────────────────────────────────────

def test_extract_response_uses_structured_when_present():
    structured = WeatherResponse(punny_response="Sun-believable!", weather_conditions="22°C")
    raw = {"structured_response": structured, "messages": []}

    result = extract_response(raw)

    assert result is structured


def test_extract_response_falls_back_to_last_message():
    msg = AIMessage(content="It's rainy in Paris, très magnifique!")
    raw = {"messages": [msg]}

    result = extract_response(raw)

    assert result.punny_response == "It's rainy in Paris, très magnifique!"
    assert result.weather_conditions is None


def test_extract_response_skips_empty_messages():
    empty_msg = AIMessage(content="")
    real_msg = AIMessage(content="Cloudy with a chance of puns.")
    raw = {"messages": [real_msg, empty_msg]}

    result = extract_response(raw)

    assert result.punny_response == "Cloudy with a chance of puns."


def test_extract_response_default_when_no_messages():
    raw = {"messages": []}

    result = extract_response(raw)

    assert "couldn't" in result.punny_response
