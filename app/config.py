from pydantic_settings import BaseSettings


class Settings(BaseSettings):
    # LLM provider — "anthropic", "ollama", "openai", etc.
    model_provider: str = "anthropic"
    model_name: str = "claude-sonnet-4-6"

    # Provider-specific credentials (only set what your provider needs)
    anthropic_api_key: str = ""
    openai_api_key: str = ""

    # Ollama local server (only used when model_provider = "ollama")
    ollama_base_url: str = "http://localhost:11434"

    model_config = {"env_file": ".env", "env_file_encoding": "utf-8"}


settings = Settings()
