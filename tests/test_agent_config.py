from unittest.mock import patch, MagicMock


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
