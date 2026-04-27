"""OpenAI-compatible router mounted at /v1/ in the main FastAPI app.

Open WebUI (and any other OpenAI-compatible client) connects here.
Two endpoints are required by the protocol:
  GET  /v1/models               — model discovery
  POST /v1/chat/completions     — chat, with optional SSE streaming

Design notes:
- Uses streaming_agent (no ToolStrategy) so tokens flow as plain text.
- Only the last user message is forwarded to the agent; LangGraph's
  InMemorySaver holds the conversation history keyed by thread_id.
- chat_id from Open WebUI body is used as thread_id, creating a stable
  1-to-1 mapping between Open WebUI sessions and LangGraph threads.
- tool_calls are never emitted in the stream — the agent resolves tools
  internally and returns final text only.
"""

import json
import time
import uuid
from typing import AsyncGenerator

from fastapi import APIRouter, Depends, Header, HTTPException
from fastapi.responses import StreamingResponse
from langchain_core.messages import AIMessageChunk, HumanMessage
from pydantic import BaseModel

from app.agent import streaming_agent
from app.config import settings
from app.schemas import UserContext

router = APIRouter()


# ---------------------------------------------------------------------------
# Auth
# ---------------------------------------------------------------------------

def _require_api_key(authorization: str | None = Header(default=None)) -> None:
    """Validate Bearer token when API_KEY is configured in settings.

    When api_key is empty (default) the endpoint is open — suitable for
    local development or trusted internal networks.
    """
    if not settings.api_key:
        return
    if authorization != f"Bearer {settings.api_key}":
        raise HTTPException(status_code=401, detail="Invalid or missing API key")


# ---------------------------------------------------------------------------
# Request / response models
# ---------------------------------------------------------------------------

class _Message(BaseModel):
    role: str
    content: str


class _ChatRequest(BaseModel):
    model: str = "weatherwiz"
    messages: list[_Message]
    stream: bool = True
    user: str | None = None
    # Non-standard field sent by Open WebUI — used as LangGraph thread_id.
    chat_id: str | None = None


# ---------------------------------------------------------------------------
# SSE helpers
# ---------------------------------------------------------------------------

def _sse_chunk(chunk_id: str, created: int, delta: dict, finish_reason: str | None = None) -> str:
    """Serialize one SSE data line in OpenAI streaming format."""
    payload = {
        "id": chunk_id,
        "object": "chat.completion.chunk",
        "created": created,
        "model": "weatherwiz",
        "choices": [{"index": 0, "delta": delta, "finish_reason": finish_reason}],
    }
    return f"data: {json.dumps(payload)}\n\n"


async def _stream(messages: list[_Message], config: dict, context: UserContext) -> AsyncGenerator[str, None]:
    """Yield SSE chunks from the agent's astream output."""
    chunk_id = f"chatcmpl-{uuid.uuid4().hex[:8]}"
    created = int(time.time())

    yield _sse_chunk(chunk_id, created, {"role": "assistant", "content": ""})

    try:
        async for chunk, _ in streaming_agent.astream(
            {"messages": [HumanMessage(content=messages[-1].content)]},
            config=config,
            context=context,
            stream_mode="messages",
        ):
            if isinstance(chunk, AIMessageChunk) and chunk.content and not chunk.tool_call_chunks:
                yield _sse_chunk(chunk_id, created, {"content": chunk.content})
    except Exception as exc:
        # Surface errors in-band so the client sees them rather than a silent drop.
        yield _sse_chunk(chunk_id, created, {"content": f"\n\n[Error: {exc}]"})

    yield _sse_chunk(chunk_id, created, {}, finish_reason="stop")
    yield "data: [DONE]\n\n"


# ---------------------------------------------------------------------------
# Routes
# ---------------------------------------------------------------------------

@router.get("/models", dependencies=[Depends(_require_api_key)])
def list_models() -> dict:
    """Return the list of available models in OpenAI format."""
    return {
        "object": "list",
        "data": [
            {
                "id": "weatherwiz",
                "object": "model",
                "created": 1700000000,
                "owned_by": "weatherwiz",
            }
        ],
    }


@router.post("/chat/completions", dependencies=[Depends(_require_api_key)], response_model=None)
async def chat_completions(req: _ChatRequest) -> StreamingResponse | dict:
    """Handle chat requests from Open WebUI or any OpenAI-compatible client."""
    if not req.messages:
        raise HTTPException(status_code=400, detail="messages must not be empty")

    thread_id = req.chat_id or str(uuid.uuid4())
    user_id = req.user or "anonymous"

    context = UserContext(user_id=user_id)
    config = {
        "configurable": {"thread_id": thread_id},
        "run_name": "weather-query",
        "metadata": {"user_id": user_id},
    }

    if req.stream:
        return StreamingResponse(
            _stream(req.messages, config, context),
            media_type="text/event-stream",
        )

    # Non-streaming: collect all tokens and return a single completion object.
    full_text = ""
    try:
        async for chunk, _ in streaming_agent.astream(
            {"messages": [HumanMessage(content=req.messages[-1].content)]},
            config=config,
            context=context,
            stream_mode="messages",
        ):
            if isinstance(chunk, AIMessageChunk) and chunk.content and not chunk.tool_call_chunks:
                full_text += chunk.content
    except Exception as exc:
        raise HTTPException(status_code=500, detail=str(exc))

    return {
        "id": f"chatcmpl-{uuid.uuid4().hex[:8]}",
        "object": "chat.completion",
        "created": int(time.time()),
        "model": "weatherwiz",
        "choices": [
            {
                "index": 0,
                "message": {"role": "assistant", "content": full_text},
                "finish_reason": "stop",
            }
        ],
        "usage": {"prompt_tokens": 0, "completion_tokens": 0, "total_tokens": 0},
    }
