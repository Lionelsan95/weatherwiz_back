from langchain.agents import create_agent
from langchain.chat_models import init_chat_model
from langchain.agents.structured_output import ToolStrategy
from langgraph.checkpoint.memory import InMemorySaver

from app.config import settings
from app.schemas import UserContext, AgentResponse
from app.prompts import SYSTEM_PROMPT
from app.tools import ALL_TOOLS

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


def build_agent(use_structured_output: bool = True):
    """Build and return a WeatherWiz agent instance.

    use_structured_output=True  — used by the API (invoke, structured AgentResponse).
    use_structured_output=False — used by the Chainlit UI (astream, plain text tokens).
    ToolStrategy emits the answer as a tool-call payload, which breaks token streaming,
    so streaming entrypoints must opt out.
    """
    model = _build_model()
    checkpointer = InMemorySaver()
    response_fmt = (
        ToolStrategy(AgentResponse)
        if use_structured_output and settings.model_provider in _STRUCTURED_OUTPUT_PROVIDERS
        else None
    )
    return create_agent(
        model=model,
        system_prompt=SYSTEM_PROMPT,
        tools=ALL_TOOLS,
        context_schema=UserContext,
        response_format=response_fmt,
        checkpointer=checkpointer,
    )


def extract_response(raw: dict) -> AgentResponse:
    """Extract an AgentResponse from the agent's raw output dict.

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
    return AgentResponse(response=last_text)


# Structured-output agent — used by REST /chat (invoke, returns AgentResponse).
agent = build_agent()

# Streaming agent — used by Chainlit and OpenAI-compatible endpoints (astream,
# plain text tokens). ToolStrategy is disabled so the model emits raw tokens
# instead of tool-call payloads, which cannot be streamed.
streaming_agent = build_agent(use_structured_output=False)
