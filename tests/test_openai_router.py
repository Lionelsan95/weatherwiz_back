"""Tests for the OpenAI-compatible /v1/ router.

All agent calls are mocked — no real LLM or HTTP traffic.
The streaming tests collect SSE lines and validate the format.
"""

import json
from unittest.mock import AsyncMock, MagicMock, patch

import pytest
from fastapi.testclient import TestClient
from langchain_core.messages import AIMessageChunk

from entrypoints.api import app

client = TestClient(app)


# ---------------------------------------------------------------------------
# Helpers
# ---------------------------------------------------------------------------

def _make_stream(*tokens: str):
    """Return an async generator that yields AIMessageChunks for the given tokens."""
    async def _gen():
        for token in tokens:
            chunk = AIMessageChunk(content=token)
            yield chunk, {}
    return _gen()


def _parse_sse(raw: str) -> list[dict]:
    """Extract the JSON payload from every `data:` line (skips [DONE])."""
    result = []
    for line in raw.splitlines():
        line = line.strip()
        if line.startswith("data:") and not line.endswith("[DONE]"):
            result.append(json.loads(line[len("data:"):].strip()))
    return result


# ---------------------------------------------------------------------------
# GET /v1/models
# ---------------------------------------------------------------------------

def test_list_models_returns_weatherwiz():
    resp = client.get("/v1/models")

    assert resp.status_code == 200
    body = resp.json()
    assert body["object"] == "list"
    ids = [m["id"] for m in body["data"]]
    assert "weatherwiz" in ids


def test_list_models_model_shape():
    resp = client.get("/v1/models")
    model = resp.json()["data"][0]

    assert model["object"] == "model"
    assert "created" in model
    assert "owned_by" in model


# ---------------------------------------------------------------------------
# POST /v1/chat/completions — non-streaming
# ---------------------------------------------------------------------------

def test_chat_completions_non_streaming_returns_openai_shape():
    with patch("entrypoints.openai_router.streaming_agent") as mock_agent:
        mock_agent.astream = MagicMock(return_value=_make_stream("Sunny", " today!"))

        resp = client.post(
            "/v1/chat/completions",
            json={"messages": [{"role": "user", "content": "Weather?"}], "stream": False},
        )

    assert resp.status_code == 200
    body = resp.json()
    assert body["object"] == "chat.completion"
    assert body["choices"][0]["message"]["role"] == "assistant"
    assert "Sunny" in body["choices"][0]["message"]["content"]
    assert body["choices"][0]["finish_reason"] == "stop"
    assert "id" in body
    assert "created" in body


def test_chat_completions_non_streaming_concatenates_tokens():
    with patch("entrypoints.openai_router.streaming_agent") as mock_agent:
        mock_agent.astream = MagicMock(return_value=_make_stream("Hello", " world"))

        resp = client.post(
            "/v1/chat/completions",
            json={"messages": [{"role": "user", "content": "Hi"}], "stream": False},
        )

    assert resp.json()["choices"][0]["message"]["content"] == "Hello world"


def test_chat_completions_uses_chat_id_as_thread():
    """chat_id from the request body must be forwarded as LangGraph thread_id."""
    captured_config = {}

    async def _fake_astream(input_, config, context, stream_mode):
        captured_config.update(config)
        yield AIMessageChunk(content="ok"), {}

    with patch("entrypoints.openai_router.streaming_agent") as mock_agent:
        mock_agent.astream = _fake_astream
        client.post(
            "/v1/chat/completions",
            json={
                "messages": [{"role": "user", "content": "Hi"}],
                "stream": False,
                "chat_id": "my-session-42",
            },
        )

    assert captured_config.get("configurable", {}).get("thread_id") == "my-session-42"


def test_chat_completions_generates_thread_id_when_chat_id_absent():
    captured_config = {}

    async def _fake_astream(input_, config, context, stream_mode):
        captured_config.update(config)
        yield AIMessageChunk(content="ok"), {}

    with patch("entrypoints.openai_router.streaming_agent") as mock_agent:
        mock_agent.astream = _fake_astream
        client.post(
            "/v1/chat/completions",
            json={"messages": [{"role": "user", "content": "Hi"}], "stream": False},
        )

    thread_id = captured_config.get("configurable", {}).get("thread_id", "")
    assert len(thread_id) == 36  # UUID4


def test_chat_completions_empty_messages_returns_400():
    resp = client.post(
        "/v1/chat/completions",
        json={"messages": [], "stream": False},
    )
    assert resp.status_code == 400


# ---------------------------------------------------------------------------
# POST /v1/chat/completions — streaming (SSE)
# ---------------------------------------------------------------------------

def test_chat_completions_streaming_returns_sse_content_type():
    with patch("entrypoints.openai_router.streaming_agent") as mock_agent:
        mock_agent.astream = MagicMock(return_value=_make_stream("Hi"))

        resp = client.post(
            "/v1/chat/completions",
            json={"messages": [{"role": "user", "content": "Hello"}], "stream": True},
        )

    assert "text/event-stream" in resp.headers["content-type"]


def test_chat_completions_streaming_chunks_have_correct_shape():
    with patch("entrypoints.openai_router.streaming_agent") as mock_agent:
        mock_agent.astream = MagicMock(return_value=_make_stream("Sun", "ny"))

        resp = client.post(
            "/v1/chat/completions",
            json={"messages": [{"role": "user", "content": "Weather?"}], "stream": True},
        )

    chunks = _parse_sse(resp.text)
    assert len(chunks) >= 3  # opening + at least one token + closing

    # Opening chunk carries the role
    assert chunks[0]["choices"][0]["delta"].get("role") == "assistant"

    # Middle chunks carry content
    content_chunks = [c for c in chunks if c["choices"][0]["delta"].get("content")]
    assert any("Sun" in c["choices"][0]["delta"]["content"] for c in content_chunks)

    # Final chunk signals stop
    assert chunks[-1]["choices"][0]["finish_reason"] == "stop"
    assert chunks[-1]["object"] == "chat.completion.chunk"


def test_chat_completions_streaming_ends_with_done():
    with patch("entrypoints.openai_router.streaming_agent") as mock_agent:
        mock_agent.astream = MagicMock(return_value=_make_stream("ok"))

        resp = client.post(
            "/v1/chat/completions",
            json={"messages": [{"role": "user", "content": "Go"}], "stream": True},
        )

    assert "data: [DONE]" in resp.text


# ---------------------------------------------------------------------------
# Auth
# ---------------------------------------------------------------------------

def test_auth_open_when_no_api_key_set():
    """No api_key configured → all requests pass through."""
    with patch("entrypoints.openai_router.settings") as mock_settings:
        mock_settings.api_key = ""
        resp = client.get("/v1/models")
    assert resp.status_code == 200


def test_auth_rejects_missing_bearer_when_key_configured():
    with patch("entrypoints.openai_router.settings") as mock_settings:
        mock_settings.api_key = "secret"
        resp = client.get("/v1/models")
    assert resp.status_code == 401


def test_auth_accepts_correct_bearer():
    with patch("entrypoints.openai_router.settings") as mock_settings:
        mock_settings.api_key = "secret"
        resp = client.get("/v1/models", headers={"Authorization": "Bearer secret"})
    assert resp.status_code == 200
