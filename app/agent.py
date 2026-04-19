from langchain.agents import create_agent
from langchain.chat_models import init_chat_model
from langchain.agents.structured_output import ToolStrategy
from langgraph.checkpoint.memory import InMemorySaver

from app.config import settings
from app.schemas import UserContext, WeatherResponse
from app.prompts import SYSTEM_PROMPT
from app.tools import get_weather_for_location, get_user_location

# Providers whose models reliably implement the ToolStrategy trick
# (structured output via artificial tool-call). Ollama local models
# often loop or hit token limits when this is enabled.
_STRUCTURED_OUTPUT_PROVIDERS = {"anthropic", "openai", "azure_openai"}


def _build_model():
    extra = {}
    if settings.model_provider == "ollama":
        extra["base_url"] = settings.ollama_base_url
    return init_chat_model(
        settings.model_name,
        model_provider=settings.model_provider,
        temperature=0,
        **extra,
    )


def build_agent():
    model = _build_model()
    checkpointer = InMemorySaver()
    response_fmt = (
        ToolStrategy(WeatherResponse)
        if settings.model_provider in _STRUCTURED_OUTPUT_PROVIDERS
        else None
    )
    return create_agent(
        model=model,
        system_prompt=SYSTEM_PROMPT,
        tools=[get_user_location, get_weather_for_location],
        context_schema=UserContext,
        response_format=response_fmt,
        checkpointer=checkpointer,
    )


def extract_response(raw: dict) -> WeatherResponse:
    """Extract a WeatherResponse from the agent's raw output dict.

    When ToolStrategy is active (Anthropic, OpenAI) the result lands in
    raw['structured_response']. For other providers (Ollama, …) the agent
    returns plain text in the last AIMessage — we wrap that instead.
    """
    structured = raw.get("structured_response")
    if structured is not None:
        return structured

    messages = raw.get("messages", [])
    last_text = next(
        (m.content for m in reversed(messages) if getattr(m, "content", None)),
        "Sorry, I couldn't get a response.",
    )
    return WeatherResponse(punny_response=last_text)


agent = build_agent()
