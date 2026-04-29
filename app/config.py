import os
import logging
import logging.config
from pydantic_settings import BaseSettings

_KNOWN_PROVIDERS = {"anthropic", "openai", "azure_openai", "ollama"}


def configure_logging() -> None:
    logging.config.dictConfig({
        "version": 1,
        "disable_existing_loggers": False,
        "formatters": {
            "standard": {
                "format": "%(asctime)s %(levelname)-8s %(name)s — %(message)s",
                "datefmt": "%Y-%m-%dT%H:%M:%S",
            }
        },
        "handlers": {
            "console": {
                "class": "logging.StreamHandler",
                "formatter": "standard",
            }
        },
        "root": {"level": "INFO", "handlers": ["console"]},
    })


class Settings(BaseSettings):
    # LLM provider — "anthropic", "ollama", "openai", "azure_openai"
    model_provider: str = "anthropic"
    model_name: str = "claude-sonnet-4-6"

    # Provider-specific credentials (only set what your provider needs)
    anthropic_api_key: str = ""
    openai_api_key: str = ""

    # Ollama local server (only used when model_provider = "ollama")
    ollama_base_url: str = "http://localhost:11434"

    # API key for the OpenAI-compatible endpoint (leave blank to disable auth)
    api_key: str = ""

    # LangSmith tracing (optional — leave blank to disable)
    langchain_tracing_v2: bool = False
    langchain_api_key: str = ""
    langchain_project: str = "weatherwiz"

    model_config = {"env_file": ".env", "env_file_encoding": "utf-8"}

    def model_post_init(self, __context: object) -> None:
        if self.model_provider not in _KNOWN_PROVIDERS:
            raise ValueError(
                f"Unknown MODEL_PROVIDER={self.model_provider!r}. "
                f"Must be one of: {', '.join(sorted(_KNOWN_PROVIDERS))}"
            )
        # LangChain reads these directly from os.environ; bridge pydantic → env.
        if self.langchain_tracing_v2:
            os.environ["LANGCHAIN_TRACING_V2"] = "true"
        if self.langchain_api_key:
            os.environ["LANGCHAIN_API_KEY"] = self.langchain_api_key
        if self.langchain_project:
            os.environ["LANGCHAIN_PROJECT"] = self.langchain_project
        configure_logging()


settings = Settings()
